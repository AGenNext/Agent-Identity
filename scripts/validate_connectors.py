#!/usr/bin/env python3
"""Validate connector manifests against connectors/manifest.schema.json.

Stdlib only. Enforces the schema's required fields and enums (read from the schema
file, which stays the source of truth), and cross-checks that every `mapping`
target is a real Agent Identity model term. Also checks that every sample payload
under connectors/samples/ names an event its connector actually declares. Runs in CI.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONNECTORS = ROOT / "connectors"
SCHEMA = CONNECTORS / "manifest.schema.json"
SAMPLES = CONNECTORS / "samples"
VOCAB = ROOT / "vocabulary" / "agent-lifecycle.vocabulary.json"

errors: list[str] = []


def model_targets() -> set[str]:
    """The set of model terms a connector mapping may point at."""
    core = {"agent_identity", "owners", "entitlements", "schema_attribute", "access_review"}
    vocab = json.loads(VOCAB.read_text())
    kg = vocab.get("knowledgeGraph", {})
    core |= {n["term"] for n in kg.get("nodes", [])}
    return core


def main() -> int:
    if not SCHEMA.exists():
        print("❌ Missing connectors/manifest.schema.json")
        return 1
    schema = json.loads(SCHEMA.read_text())
    props = schema["properties"]
    required = schema["required"]
    categories = set(props["category"]["enum"])
    auth_types = set(props["auth"]["properties"]["type"]["enum"])
    capabilities = set(props["capabilities"]["items"]["enum"])
    actions = set(props["events"]["items"]["properties"]["action"]["enum"])
    targets = model_targets()

    manifests = sorted(CONNECTORS.glob("*.connector.json"))
    if not manifests:
        print("❌ No connector manifests found.")
        return 1

    declared: dict[str, set[tuple[str, str]]] = {}
    for path in manifests:
        name = path.name
        try:
            m = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            errors.append(f"{name}: invalid JSON ({exc})")
            continue
        for key in required:
            if key not in m:
                errors.append(f"{name}: missing required field '{key}'")
        if m.get("category") not in categories:
            errors.append(f"{name}: category '{m.get('category')}' not in {sorted(categories)}")
        auth = m.get("auth", {})
        if auth.get("type") not in auth_types:
            errors.append(f"{name}: auth.type '{auth.get('type')}' not allowed")
        for cap in m.get("capabilities", []):
            if cap not in capabilities:
                errors.append(f"{name}: capability '{cap}' not allowed")
        for ev in m.get("events", []):
            if ev.get("action") not in actions:
                errors.append(f"{name}: event action '{ev.get('action')}' not allowed")
        if m.get("id") in declared:
            errors.append(f"{name}: duplicate connector id '{m.get('id')}'")
        declared[m.get("id")] = {(ev.get("on"), ev.get("action")) for ev in m.get("events", [])}
        mapping = m.get("mapping", {})
        if not mapping:
            errors.append(f"{name}: mapping must not be empty")
        for src, target in mapping.items():
            if target not in targets:
                errors.append(f"{name}: mapping '{src}' -> '{target}' is not a known model term {sorted(targets)}")

    samples = sorted(SAMPLES.glob("*.json")) if SAMPLES.exists() else []
    for path in samples:
        name = f"samples/{path.name}"
        try:
            s = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            errors.append(f"{name}: invalid JSON ({exc})")
            continue
        for key in ("connector", "on", "action", "payload"):
            if key not in s:
                errors.append(f"{name}: missing required field '{key}'")
        if not isinstance(s.get("payload", {}), dict) or not s.get("payload", True):
            errors.append(f"{name}: payload must be a non-empty object")
        connector = s.get("connector")
        if connector not in declared:
            errors.append(f"{name}: unknown connector '{connector}'")
        elif (s.get("on"), s.get("action")) not in declared[connector]:
            errors.append(f"{name}: event '{s.get('on')}' -> '{s.get('action')}' is not declared by connector '{connector}'")

    if errors:
        print("❌ Connector validation failed:\n" + "\n".join(f"- {e}" for e in errors))
        return 1
    print(f"✅ {len(manifests)} connector manifests valid and mapped to the model; "
          f"{len(samples)} sample payloads match declared events.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
