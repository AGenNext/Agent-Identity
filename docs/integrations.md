# Integrations

Integrations are the adoption engine for Agent Identity (issue #4). Every integration is a
**declarative connector manifest** that maps an external system onto the grounded model, plus
an **MCP server** so agents can drive identity directly.

## Connector manifests

A connector is a JSON file under [`connectors/`](../connectors/) conforming to
[`connectors/manifest.schema.json`](../connectors/manifest.schema.json). It declares the
provider, category, auth, capabilities, event→flow mappings, and a `mapping` from provider
concepts to model terms. `scripts/validate_connectors.py` validates every manifest in CI
(including that each `mapping` target is a real model term).

| Connector | Category | Maps |
| --- | --- | --- |
| [`okta`](../connectors/okta.connector.json) | idp | users→`agent_identity`, schema→`schema_attribute`, lifecycle events→flows |
| [`sailpoint`](../connectors/sailpoint.connector.json) | iga | sources/accounts/entitlements/access-profiles/roles, certifications→`access_review` |
| [`cyberark`](../connectors/cyberark.connector.json) | pam | safes→`safe`, accounts→`account` |
| [`scim-agentic`](../connectors/scim.connector.json) | scim | `AgenticIdentity`→`agent_identity`, SCIM lifecycle→flows |
| [`entra-id`](../connectors/entra-id.connector.json) | idp | service principals→`agent_identity`, app role assignments→`entitlement`, access reviews→`access_review`, directory audit events→flows |
| [`auth0`](../connectors/auth0.connector.json) | idp | clients→`agent_identity`, client grants→`entitlement`, APIs→`source`, tenant log events→flows |
| [`keycloak`](../connectors/keycloak.connector.json) | idp | clients→`agent_identity`, client roles→`entitlement`, realm roles→`role`, admin events→flows |
| [`vault`](../connectors/vault.connector.json) | pam | entities→`agent_identity`, policies→`access_profile`, KV mounts→`safe`, audit entries→flows |
| [`google-workspace`](../connectors/google-workspace.connector.json) | idp | users→`agent_identity`, custom schemas→`schema_attribute`, groups→`role`, admin audit events→flows |
| [`github-enterprise`](../connectors/github-enterprise.connector.json) | saas | app installations→`agent_identity`, permissions→`entitlement`, organizations→`source`, installation webhooks→flows |
| [`salesforce`](../connectors/salesforce.connector.json) | saas | users→`account`, permission sets→`access_profile`, permission set groups→`role` |
| [`slack`](../connectors/slack.connector.json) | saas | apps→`agent_identity`, scopes→`entitlement`, workspaces→`source`, audit log actions→flows |
| [`servicenow`](../connectors/servicenow.connector.json) | saas | `sys_user`→`account`, `sys_user_role`→`role` |
| [`litellm`](../connectors/litellm.connector.json) | runtime | virtual keys→`account`, proxy→`source`, spend logs for usage |
| [`openai`](../connectors/openai.connector.json) | runtime | service accounts→`agent_identity`, projects→`source`, audit log events→flows, usage API |
| [`anthropic`](../connectors/anthropic.connector.json) | runtime | API keys→`account`, workspaces→`source`, usage report API |

**Categories:** `idp`, `iga`, `pam`, `saas`, `runtime`, `finance`, `mcp`, `scim`.
**Capabilities:** provision, deprovision, verify, revoke, lifecycle_events, entitlements,
access_review, attributes, secrets, sessions, payments, usage.

### Sample payloads

[`connectors/samples/`](../connectors/samples/) holds one example provider event for each newer connector that declares `events`
(`<connector>.<event>.json`). Each file wraps the provider's payload with the `connector` id,
the event name (`on`) and the flow it should trigger (`action`); the validator fails if that
pair is not declared in the connector's `events`. Use them as fixtures when building a
webhook or log-stream adapter. The payloads are illustrative, with placeholder ids and hosts —
check field names against the provider's current docs before relying on them.

### Add a connector

1. Copy an existing `*.connector.json` and edit `id`, `provider`, `category`, `auth`,
   `capabilities`, `endpoints`, `events`, and `mapping`.
2. Make sure every `mapping` value is a real model term (the validator enforces this).
3. Add a sample event under `connectors/samples/` for at least one declared event.
4. `python scripts/validate_connectors.py`.

## MCP server

[`mcp/`](../mcp/) is an MCP server scaffold exposing the flows as tools
(`resolve_agent`, `verify_agent`, `provision_agent`, `activate_agent`, `revoke_agent`,
`list_entitlements`) over SurrealDB. See [`mcp/README.md`](../mcp/README.md).

## Deeper integration guides

- [Okta](./okta-integration.md) · [Okta catalog](./okta-integration-catalog.md)
- [Unboxd Platform / SPIFFE](./unboxd-platform-integration.md)
- [Crossplane control plane](./crossplane-control-plane.md)
