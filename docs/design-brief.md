# Design brief

## Outcome and boundary

Demonstrate Redis token CRUD and Bearer authentication using Konnect custom plugin
streaming on Kong Gateway 3.16.0.4. The user authorized implementation and local live
verification on 2026-12-02 and confirmed this repository is the entire environment.
Issues [#1](https://github.com/picketfence-labs/kong-plugin-custom-auth/issues/1) and
[#3](https://github.com/picketfence-labs/kong-plugin-custom-auth/issues/3) are the contract.
No production or general-purpose OSS guarantee is intended.

## Ownership and file map

| Role/resource | Source / sole writer |
| --- | --- |
| Human entry | README.md → docs/INSTRUCTIONS.md → docs/TESTING.md |
| Agent entry and requirements | AGENTS.md → this brief → instructions/tests/log |
| Lua code and schema | plugins/; repository author |
| Gateway definitions/instances/Service/Route | deck/2-with-auth-plugin.yaml → decK; scripts/demo.py refreshes only its generated Lua block |
| Konnect control plane | infra/terraform/ → official kong/konnect provider; existing CP imported |
| DP/Redis/echo runtime | docker-compose.yml → Compose project kong-custom-auth-streaming |
| CP/DP mTLS input | existing certs/tls.crt and tls.key, securely supplied by owner; not Terraform or decK |
| Build/test output, snapshots and tool binary | .local/, ignored; never a source of configuration |

The existing CP is `custom-auth`. TF manages its platform metadata only; decK
owns `custom_plugins` (schema/handler) and `plugins` (instances/config). Do not upload
a parallel schema through UI or define Gateway entities in Terraform.

## Standard and exceptions

Standard: demo-repo/v0.1. Source policy: Labs Vault RULES “デモとArchifyの必須参照”,
02-Areas/デモ環境リポジトリ標準.md, Demo Intake, common layout, recipe and reuse resources
(2026-12-02 reading). This portable brief carries the necessary conditions without
requiring Vault access. Recipe: Terraform + decK + local Compose DP.

Preserve the existing plugins/ Lua layout and the user's existing deck/ entry.
deck/2-with-auth-plugin.yaml is the deployment file; its entity settings are edited
directly, while its bounded custom_plugins block is generated from Lua. No parallel
config/gateway.json source remains. Dockerfile and deck/1-without-auth-plugin.yaml
are non-default legacy references. Terraform belongs in
infra/terraform/. No UI, custom business API, labkit, or architecture diagram is
needed. The echo image is a deterministic upstream fixture. No scaffold is added for
unused frontend/BFF roles.

## Runtime and secrets

The standard Gateway image has no local custom-auth code and KONG_PLUGINS=bundled.
Enable custom_plugin_streaming_enabled and untrusted_lua=lax for Redis I/O. This
dedicated demo DP has one Nginx worker. Loopback ports 18000/18443/18100 avoid the
unrelated local AI Gateway. Redis has no host port.

Compose reads .env at repository root and passes only named inputs to containers.
KONNECT_TOKEN stays in host environment for TF/decK. REDIS_PASSWORD is supplied to
Redis and DP at runtime; Gateway config contains an env Vault reference. Browser
code receives no secret. Do not print docker compose config or inspect all env.

## Acceptance and rollback

Validate the exact artifact, preview decK changes, then sync the dedicated CP.
Verify CRUD, invalid/missing credentials, header spoof prevention, Redis outage,
code update without DP restart, baseline rollback, and restart recovery. CP acceptance
alone is insufficient. Preserve original snapshots privately before mutation.
Terraform import/plan must show no CP change, and decK must converge independently.
Leave the checked baseline available for the user, with stop/reset instructions.

No new cloud resources, authentication changes, public hosting, merge, or unrelated
container changes are part of this implementation. Human reviews the PR and accepts
the outcome. Local proof does not establish multi-node, multi-worker, or production
compatibility.
