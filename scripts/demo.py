#!/usr/bin/env python3
"""Render streamed definitions and call decK with secrets only in its environment."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ("custom-auth-token", "custom-auth-authenticator")
STATE = ROOT / ".local/kong.json"


def settings():
    values = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    values.update(os.environ)
    return values


def deck_env():
    env = os.environ.copy()
    values = settings()
    token = values.get("KONNECT_TOKEN")
    if not token:
        raise SystemExit("Export KONNECT_TOKEN through your existing secret mechanism")
    env["DECK_KONNECT_TOKEN"] = token
    env["DECK_KONNECT_ADDR"] = values.get("KONNECT_SERVER_URL", "https://us.api.konghq.com")
    env["DECK_KONNECT_CONTROL_PLANE_NAME"] = values.get("KONNECT_CP_NAME", "custom-auth")
    return env


def render(output=STATE):
    data = json.loads((ROOT / "config/gateway.json").read_text())
    definitions, manifest = [], {}
    for name in PLUGINS:
        directory = ROOT / "plugins" / name / "kong/plugins" / name
        definition = {"name": name}
        for field, filename in (("schema", "schema.lua"), ("handler", "handler.lua")):
            source = directory / filename
            definition[field] = source.read_text()
            manifest[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
        definitions.append(definition)
    data["custom_plugins"] = definitions
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    output.chmod(0o600)
    manifest_path = output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Rendered {len(definitions)} definitions: {output.relative_to(ROOT)}")
    return data


def deck(command, state=STATE, extra=()):
    binary = ROOT / ".local/bin/deck"
    if not binary.exists():
        raise SystemExit("Install the checksum-verified decK version from docs/INSTRUCTIONS.md")
    args = [str(binary), "--analytics=false", "gateway", command]
    if command in ("diff", "sync", "apply", "dump"):
        args.append("--include-plugin-definitions")
    if command != "dump":
        args.append(str(state))
    args.extend(extra)
    env = deck_env()
    result = subprocess.run(args, env=env, cwd=ROOT, capture_output=True, text=True)
    output = result.stdout + result.stderr
    for key in ("DECK_KONNECT_TOKEN",):
        if env.get(key):
            output = output.replace(env[key], "[redacted]")
    output = re.sub(r'("[^"\n]*(?:password|secret|token)"\s*:\s*")([^"\n]+)(")', r'\1[redacted]\3', output)
    output = re.sub(r'^([+\-]?\s*"(?:handler|schema)"\s*:).*$', r'\1 "[Lua source; review repository diff]"', output, flags=re.M)
    # decK renders Lua strings over many lines. Keep action/summary output while
    # reviewers inspect actual Lua changes in the repository diff.
    visible, in_definition = [], False
    for line in output.splitlines():
        if line.startswith(("creating ", "updating ", "deleting ", "Summary:", "Error:")):
            in_definition = line.startswith("updating custom-plugin ")
            visible.append(line)
            if in_definition:
                visible.append("  [Lua definition changed; review repository source diff]")
        elif not in_definition:
            visible.append(line)
    print("\n".join(visible), flush=True)
    if result.returncode:
        raise subprocess.CalledProcessError(result.returncode, args)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("render")
    p = sub.add_parser("deck")
    p.add_argument("operation", choices=("validate", "diff", "sync", "apply", "dump"))
    p.add_argument("--state", type=Path, default=STATE)
    p.add_argument("extra", nargs="*")
    args = parser.parse_args()
    if args.command == "render":
        render()
    else:
        deck(args.operation, args.state, args.extra)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
