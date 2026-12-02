# Custom-auth streaming demo

Read `docs/design-brief.md`, then `docs/INSTRUCTIONS.md` and `docs/TESTING.md`.
This repository uses demo-repo/v0.1. Keep the role-to-path/writer map in the brief
aligned with actual files. Do not introduce a second writer for the same resource.

- Lua source: `plugins/<name>/kong/plugins/<name>/`. Render with
  `python3 scripts/demo.py render` to refresh only the bounded `custom_plugins`
  block in `deck/2-with-auth-plugin.yaml`. Edit Service/Route/instance settings in
  that YAML directly; do not hand-edit its generated Lua block.
- Terraform owns the Konnect CP only, in `infra/terraform/`. Import the existing CP;
  do not recreate it. decK owns streamed definitions and all Gateway entities.
- `python3 scripts/demo.py deck validate` and `diff` precede `sync`. Inspect the
  target, creates/updates/deletes, and secrets before online operations.
- Local verification uses only Compose project `kong-custom-auth-streaming`.
  Other gateways/containers are outside scope. Do not dump container environments.
- `.env`, cert private keys, Terraform state/plans, `.local/` and raw snapshots are
  never committed. Pass credentials by environment, never command-line values.
- Work on a feature branch. PRs reference Issues #1/#3. Human review/merge and
  acceptance remain required; do not merge or publish automatically.
- Record failures and workarounds in `docs/troubleshooting-log.md`. Link evidence
  from `docs/TESTING.md`; document exact versions and unverified limits.
