# HaNix operating runbook

These procedures are for disposable or maintainer-approved environments. Do
not wipe a disk, remove a ZFS pool, or activate a production generation
without an explicit host-specific approval and a verified recovery path.

## Node and group changes

Add a node declaration and reusable profile to the private fleet, validate the
hardware facts, evaluate the target system, and prebuild it before enrollment.
Place the node in `masters` or `slaves` through its declarative role and use
named custom groups for workload eligibility. Removing a node requires first
draining assignments, proving release or fencing, and confirming quorum.

## Deploy and rollback

Resolve an immutable remote revision, build the target closure, inspect the
result, and activate only the approved generation. If activation fails, retain
the current generation and use the recorded previous generation for rollback;
never replace a working generation with an unbuilt or mutable source. Verify
the active generation and managed unit state after either operation.

## Failure and safe migration

Record the failure and allow bounded retries/cooldown. A healthy owner is
retained during uncertainty. Controlled migration requires a generation-bound
release proof; an unavailable owner requires independently verified fencing.
Without either proof, keep the replacement blocked and investigate the old
writer rather than starting a second instance.

## Etcd and storage recovery

Maintain quorum before changing membership. Restore an etcd member from its
declared data path only after checking peer identity and cluster health. For an
NFS outage, stop dependent applications and verify the mount before restart;
never write to an empty local fallback directory. Restore ZFS snapshots or
send/receive backups to an independently verified destination, validate the
dataset and application data, then perform a controlled release and recovery.

## External Git recovery

Use the canonical externally recoverable revision and complete flake lock
inputs documented in `RECOVERY.md`. Runtime failover must not require Git; if
the source cannot be resolved or built, preserve the active generation and
notify the maintainer.

Keep recovery credentials outside Git, the Nix store, logs, and cluster state.
