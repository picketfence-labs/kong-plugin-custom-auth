# Build, operate, and stop

Run commands from the repository root. Use the existing Konnect CP; do not create
another CP with the same name.

## Inputs and tools

- Kong Gateway Enterprise 3.16.0.4, decK 1.70.1, Terraform >=1.5 and official
  kong/konnect 3.30.0. Python 3 standard library only for rendering and verification.
- Export the existing KONNECT_TOKEN securely. No token values in CLI arguments.
- .env: KONNECT_CP_ENDPOINT/KONNECT_TP_ENDPOINT are hostname-only; KONG_IMAGE pins
  Gateway; REDIS_PASSWORD is required. Optional KONNECT_CP_NAME and
  KONNECT_SERVER_URL select the same CP for decK. Default local ports are
  18000/18443/18100. Process environment overrides .env.
- Existing certs/tls.crt and tls.key connect this DP to the CP. Do not regenerate
  credentials as part of ordinary setup.

Install decK locally from the official v1.70.1 GitHub release, verify its SHA-256
against that release's checksums.txt, then extract just `deck` to `.local/bin/deck`.
Do not overwrite the global decK. Pin the release artifact for the host OS/CPU.

## Adopt the platform

```sh
terraform -chdir=infra/terraform init
```

```sh
terraform -chdir=infra/terraform import konnect_gateway_control_plane.demo CONTROL_PLANE_ID
```

Use the existing CP ID once, then check state and plan. The module protects the CP
from destruction and contains no Gateway entity resources.

```sh
terraform -chdir=infra/terraform plan
```

Confirm the outputs match .env, the selected region, and CP name. Never commit the
state. For a separate environment, explicitly select that CP and its state/inputs.

## Stream the plugins

The deployment file is `deck/2-with-auth-plugin.yaml`. It contains `custom_plugins`
with literal-block schema/handler Lua, and the Service/Route/instance configuration.
Edit entity settings in this YAML. After editing Lua files under `plugins/`, refresh
only the generated `custom_plugins` region:

```sh
python3 scripts/demo.py render
```

```sh
python3 scripts/demo.py deck validate
```

```sh
python3 scripts/demo.py deck diff
```

The dedicated CP's complete Gateway state is owned by this demo. Inspect all
deletes and the target before applying; do not run this full sync on a shared CP.

```sh
python3 scripts/demo.py deck sync
```

```sh
docker compose up -d
```

```sh
python3 scripts/verify.py
```

Use `--lifecycle` only when authorized to update plugin code in the CP and restart
this demo's DP/Redis. It restores the baseline definition in a finally block.

```sh
python3 scripts/verify.py --lifecycle
```

Re-run the same decK diff and Terraform plan. Successful sync alone is not proof.
The YAML embeds code/schema and Vault references, not secret values. The wrapper
passes this exact YAML to decK; no generated JSON is required for deployment.
You can also use the pinned decK directly, with the existing token only in env:

```sh
DECK_KONNECT_TOKEN="$KONNECT_TOKEN" .local/bin/deck --analytics=false gateway diff deck/2-with-auth-plugin.yaml --include-plugin-definitions
```

Use the same file and flag for `gateway sync` only after reviewing the preview.

## Stop, restart, and reset

```sh
docker compose stop
```

```sh
docker compose up -d
```

`docker compose down` removes this project's containers/network and retains Redis
volume data. `down -v` also deletes the demo token data; use it only for an intended
reset. Do not prune Docker globally. Stop does not delete the Konnect CP or entities.

For a remote cleanup, remove Plugin instances first, then streamed definitions;
only then disable streaming on a DP. Preserve shared resources. The adopted CP is
retained; its Terraform prevent_destroy guard is intentional. Restore matching
schema/handler/config together from a reviewed baseline if a migration fails.

The token-management route is a demonstration API, exposed on local loopback. Add
appropriate authorization before considering remote or production exposure.
