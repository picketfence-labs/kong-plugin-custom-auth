#!/usr/bin/env python3
"""Live acceptance checks. --lifecycle mutates only this demo's CP and containers."""
import argparse
from datetime import datetime, timezone
import uuid
import copy
import json
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

from demo import ROOT, STATE, deck, settings

checks = []
observed = {}
base = "http://127.0.0.1:" + settings().get("KONG_PROXY_PORT", "18000")


def request(method, path, body=None, token=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=h, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    raw = response.read()
    return response.status, json.loads(raw) if raw else None


def check(name, condition):
    checks.append({"check": name, "passed": bool(condition)})
    print(("PASS " if condition else "FAIL ") + name, flush=True)
    if not condition:
        raise AssertionError(name)


def wait_for(predicate, timeout=60):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            if predicate():
                return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise TimeoutError("Expected demo state did not converge")


def compose(*args):
    return subprocess.check_output(["docker", "compose", *args], cwd=ROOT, text=True).strip()


def container_identity():
    cid = compose("ps", "-q", "kong")
    return subprocess.check_output(
        ["docker", "inspect", "--format", "{{.Id}} {{.State.StartedAt}}", cid], text=True
    ).strip()


def echo_headers(token):
    status, body = request("GET", "/echo", token=token, headers={
        "X-Consumer-Username": "forged", "X-Consumer-Scope": "forged"
    })
    if status != 200:
        return status, {}
    return status, {k.lower(): v for k, v in body["headers"].items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lifecycle", action="store_true")
    args = parser.parse_args()
    token = None
    completed = False
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc).isoformat()
    output = ROOT / ".local/verification.json"
    output.write_text(json.dumps({"run_id": run_id, "started_at": started_at, "status": "running", "passed": False}))
    output.chmod(0o600)
    baseline = json.loads(STATE.read_text())
    revised = ROOT / ".local/kong-revision.json"
    record = {"user_name": "stream_demo", "name": "Demo User", "department": "demo", "scope": "inquiry order"}
    try:
        actual_version = compose("exec", "-T", "kong", "kong", "version")
        observed["gateway_version"] = actual_version
        check("runtime is Gateway Enterprise 3.16.0.4", actual_version == "Kong Enterprise 3.16.0.4")
        compose("exec", "-T", "kong", "sh", "-c", "test ! -e /usr/local/share/lua/5.1/kong/plugins/custom-auth-token/handler.lua && test ! -e /usr/local/share/lua/5.1/kong/plugins/custom-auth-authenticator/handler.lua")
        check("standard image has no local custom-auth handler files", True)
        wait_for(lambda: request("GET", "/echo")[0] == 401)
        status, body = request("GET", "/token")
        check("token list is a JSON array", status == 200 and isinstance(body, list))
        check("missing bearer is 401", request("GET", "/echo")[0] == 401)
        check("malformed bearer is 401", request("GET", "/echo", headers={"Authorization": "Basic invalid"})[0] == 401)
        check("unknown token is 401", request("GET", "/echo", token="synthetic-unknown")[0] == 401)
        check("invalid JSON is 400", request("POST", "/token", "{")[0] == 400)
        check("invalid record is 400", request("POST", "/token", {})[0] == 400)
        check("unsupported method is 405", request("PATCH", "/token", {})[0] == 405)
        status, body = request("POST", "/token", record)
        check("create token is 201", status == 201 and isinstance(body.get("token"), str))
        token = body["token"]
        status, body = request("GET", "/token/" + token)
        check("read token", status == 200 and body["user_name"] == record["user_name"])
        status, body = request("GET", "/token")
        check("created token appears in list", status == 200 and any(x["token"] == token for x in body))
        record["scope"] = "inquiry order cancel"
        check("update token", request("PUT", "/token/" + token, record)[0] == 200)
        status, headers = echo_headers(token)
        check("valid token is 200", status == 200)
        check("identity and scope overwrite forged headers", all(headers.get("x-consumer-" + key) == record[field] for key, field in [("username", "user_name"), ("name", "name"), ("department", "department"), ("scope", "scope")]))
        check("upstream Authorization is removed", "authorization" not in headers)
        if args.lifecycle:
            # A prior interrupted run may have left the revision in the CP.
            # Establish the baseline before measuring a real code transition.
            deck("sync", STATE)
            wait_for(lambda: (lambda response: response[0] == 200 and "x-streamed-revision" not in response[1])(echo_headers(token)))
            check("baseline has no revision marker", True)
            identity = container_identity()
            observed["dp_before_revision"] = identity
            changed = copy.deepcopy(baseline)
            definition = next(d for d in changed["custom_plugins"] if d["name"] == "custom-auth-authenticator")
            entry = "function CustomAuthAuthenticator:access(conf)\n"
            assert definition["handler"].count(entry) == 1
            definition["handler"] = definition["handler"].replace(entry, entry + '  kong.service.request.set_header("X-Streamed-Revision", "live-code-v2")\n')
            revised.write_text(json.dumps(changed, indent=2))
            revised.chmod(0o600)
            deck("sync", revised)
            wait_for(lambda: echo_headers(token)[1].get("x-streamed-revision") == "live-code-v2")
            observed["dp_after_revision"] = container_identity()
            check("code revision arrives without DP restart", observed["dp_after_revision"] == identity)
            deck("sync", STATE)
            wait_for(lambda: (lambda response: response[0] == 200 and "x-streamed-revision" not in response[1])(echo_headers(token)))
            observed["dp_after_rollback"] = container_identity()
            check("baseline rollback without DP restart", observed["dp_after_rollback"] == identity)
            compose("restart", "kong")
            wait_for(lambda: echo_headers(token)[0] == 200)
            observed["dp_after_restart"] = container_identity()
            check("DP restart restores streamed code", "x-streamed-revision" not in echo_headers(token)[1])
            compose("stop", "redis")
            try:
                check("authenticator Redis outage is 502", request("GET", "/echo", token=token)[0] == 502)
                check("token Redis outage is 502", request("GET", "/token")[0] == 502)
            finally:
                compose("start", "redis")
                wait_for(lambda: echo_headers(token)[0] == 200)
            check("Redis recovers with stored token", echo_headers(token)[0] == 200)
        check("delete token is 204", request("DELETE", "/token/" + token)[0] == 204)
        check("deleted record is 404", request("GET", "/token/" + token)[0] == 404)
        check("deleted token is 401", request("GET", "/echo", token=token)[0] == 401)
        token = None
        completed = True
    finally:
        cleanup_error = None
        try:
            if args.lifecycle and revised.exists():
                deck("sync", STATE)
            if token:
                request("DELETE", "/token/" + token)
        except Exception as error:
            cleanup_error = error
            completed = False
            checks.append({"check": "baseline cleanup", "passed": False})
        finally:
            result = {"run_id": run_id, "started_at": started_at,
                      "finished_at": datetime.now(timezone.utc).isoformat(),
                      "status": "passed" if completed else "failed",
                      "observed": observed, "lifecycle": args.lifecycle, "checks": checks,
                      "passed": completed and all(x["passed"] for x in checks), "scope": "one local DP, one worker"}
            output.write_text(json.dumps(result, indent=2) + "\n")
            output.chmod(0o600)
        if cleanup_error:
            raise cleanup_error


if __name__ == "__main__":
    main()
