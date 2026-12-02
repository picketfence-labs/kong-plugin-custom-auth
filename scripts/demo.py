#!/usr/bin/env python3
"""Refresh inline Lua in the decK YAML and invoke decK with environment credentials."""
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
STATE = ROOT / "deck/2-with-auth-plugin.yaml"
BEGIN = "# BEGIN GENERATED CUSTOM PLUGINS"
END = "# END GENERATED CUSTOM PLUGINS"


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


def load_state(path=STATE):
    """Use decK's YAML/JSON reader rather than adding a second YAML dependency."""
    binary = ROOT / ".local/bin/deck"
    if not binary.exists():
        raise SystemExit("Install the pinned decK version from docs/INSTRUCTIONS.md")
    result = subprocess.run(
        [str(binary), "--analytics=false", "file", "merge", "--format", "json", str(path)],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def render():
    """Replace only the generated custom_plugins block; preserve entity settings."""
    content = STATE.read_text()
    if content.count(BEGIN) != 1 or content.count(END) != 1:
        raise SystemExit("Expected one bounded custom_plugins block in the decK YAML")
    prefix, remainder = content.split(BEGIN, 1)
    _, suffix = remainder.split(END, 1)
    block, manifest = ["custom_plugins:"], {}
    for name in PLUGINS:
        directory = ROOT / "plugins" / name / "kong/plugins" / name
        block.append(f"  - name: {name}")
        for field, filename in (("schema", "schema.lua"), ("handler", "handler.lua")):
            source = directory / filename
            text = source.read_text()
            style = "|+" if text.endswith("\n\n") else ("|" if text.endswith("\n") else "|-")
            block.append(f"    {field}: {style}")
            block.extend("      " + line if line else "" for line in text.splitlines())
            manifest[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
    STATE.write_text(prefix + BEGIN + "\n" + "\n".join(block) + "\n" + END + suffix)
    manifest_path = ROOT / ".local/kong.manifest.json"
    manifest_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    manifest_path.chmod(0o600)
    print(f"Refreshed {len(PLUGINS)} definitions: {STATE.relative_to(ROOT)}")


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
