# Verification

`python3 scripts/verify.py` tests the running Gateway on loopback port 18000. It
uses synthetic records and prints checks and statuses without bearer tokens.
`--lifecycle` additionally updates the streamed authenticator code, checks a marker
in upstream headers without a container restart, rolls back the baseline, restarts
the DP, and stops/restarts this demo's Redis to check the outage path.

Results are written to ignored `.local/verification.json`. Review the sanitized
result summary and exact versions here before calling the demo verified. Never
commit raw snapshots, state, expanded environment, or credentials.

## Required cases

- Empty list is a JSON array; create/get/list/update/delete a synthetic token.
- Missing/malformed/unknown bearer gives 401; invalid JSON/body/method gives the
  documented 400/405; a deleted token gives 401.
- Valid bearer forwards username/name/department/scope and hides Authorization.
  Client-supplied identity headers are overwritten or cleared.
- Redis outage returns 502, then recovery succeeds.
- A handler revision reaches the DP with the same container ID/StartedAt; rollback
  removes the revision marker. DP restart restores baseline behavior.
- Same-state decK diff and Terraform plan show no remaining intended changes.

Only the configured single worker and local DP are covered. Multi-node rollout,
load, production security, another operating system, and arbitrary Lua dependencies
are not covered. See `troubleshooting-log.md` for failures and fixes.

## Results

The current deployment file is `deck/2-with-auth-plugin.yaml`. Verification reads
that YAML using the pinned decK parser and restores the same YAML after lifecycle
changes. Only temporary revision artifacts used by the test remain JSON.

### YAML deployment path

2026-12-02: **26/26 live checks passed again** after switching the deployment input
to the existing decK YAML. See [the YAML-path result](verification/2026-12-02-yaml.json)
for the exact run/time and deployment SHA-256. The YAML parsed to the same effective
state as the previous deployment; inline schema/handler strings exactly matched
their Lua sources. Repeated render was byte-identical. Offline and online validation
passed, with a zero-change decK diff before the live run.

### Initial streaming implementation

2026-12-02: **26/26 live checks passed** in run
`6d455726-89bd-424b-afe3-d243a45538aa` (14:02:49〜14:03:38 JST).
See [the sanitized result](verification/2026-12-02.json). Standard-image handler
absence was checked inside the DP. The same container ID and StartedAt were observed
before/after the actual code revision and its rollback; StartedAt changed only for
the intentional restart. Both Redis-outage checks returned 502 and then recovered.

Konnect accepted the original schemas and bundled requires under lax. The token
handler needed the documented empty-array fix for unavailable setmetatable. Initial
schema-name conflicts and failed/interrupted attempts are recorded in the log; this
result is one completed run, not a sum of partial successes.

Terraform import and post-test plan showed no CP changes. The final same-state decK
diff is checked separately. The baseline is restored and demo containers remain
running for review. Human code review/merge and business acceptance remain pending.
