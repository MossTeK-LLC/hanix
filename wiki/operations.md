# Operations and recovery

## Deployment

Use an immutable full commit, build before activation, and record the operation
ID and generation. A failed build or activation must leave the known working
generation available for rollback.

## Application failure

The agent reports systemd state and readiness. The controller records bounded
failure and cooldown, proves release or fencing, selects an eligible node,
starts the unit, and waits for readiness before publishing its endpoint. Never
manually start a second singleton writer.

## Unknown ownership

An expired heartbeat or disconnected node is not proof that its process
stopped. Keep takeover blocked until an authenticated release or independent
fencing result exists.

## Storage and etcd

Stop or block applications whose required mount is unavailable. Verify the
filesystem type, expected source and marker before restart; never use an empty
local directory as shared storage. Preserve etcd quorum and member identity;
do not edit coordination state by hand as a durable fix.

## Git recovery

Use the externally recoverable fleet and registry revisions documented in
`RECOVERY.md`. Runtime failover must continue without Git. If a source or
transitive input is unavailable, preserve the active generation and repair the
source path first.

Record target node, revision, generation, operation ID, unit state, readiness,
storage observation and release/fencing proof. Redact credentials and keys.
