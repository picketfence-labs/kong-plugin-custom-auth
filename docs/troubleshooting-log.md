# Troubleshooting log

- 2026-12-02: Initial investigation found local decK 1.53.1 below the streaming
  tutorial's 1.70.1 prerequisite. Use a checksum-verified repo-local 1.70.1 binary;
  leave the global installation unchanged.
- 2026-12-02: Existing custom-auth CP and repo endpoint match. Reuse/import it;
  no new cloud control plane is required. Existing local AI Gateway containers are
  outside scope; use separate Compose resources and loopback ports.

- 2026-12-02: First sync failed because schema-only registrations already used both
  plugin names. No streamed definitions were created. The schema list API returned
  an `items` collection, unlike core entities' `data`; the initial summary missed
  those registrations. Preserve the raw private snapshot and migrate during a
  maintenance window: stop demo DP, remove the two old instances, remove the old
  schema-only registrations, then sync the streamed definitions and instances.
  Restore the saved schema/instances if the new definitions cannot be loaded.
- 2026-12-02: Imported provider state represents absent labels as null. Omit the
  optional labels field to avoid a pointless empty-map CP update; do not hide drift
  with ignore_changes.

- 2026-12-02: Streamed definitions registered and reached the standard-image DP.
  The first HTTP test failed with `attempt to call global setmetatable (a nil
  value)` in token list handling. Replace the metatable-backed empty list with an
  explicit JSON `[]` response and Content-Type, retaining ordinary array tables
  for nonempty lists. Keep untrusted_lua=lax; do not enable unrestricted Lua.

- 2026-12-02: A verification turn was interrupted during a CP code update.
  Read back the CP and container/process state before retrying. The verifier now
  establishes a marker-free baseline before measuring a code transition and writes
  a running/failed receipt immediately, so an old pass cannot represent a new run.

- 2026-12-02: User requested the existing deck/2-with-auth-plugin.yaml as the
  streaming deployment file. It now embeds both definitions as YAML literal blocks;
  render refreshes only the marked Lua section and preserves entity edits. The old
  config/gateway.json input is removed. Verification reads YAML via decK's parser.
