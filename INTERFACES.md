# HaNix interface sketch

This document records the initial public concepts for the core package. They
are versioned proposals until the implementation tasks validate them; the
portal is not a dependency.

## CLI

The `hanix` command emits human-readable summaries by default and supports a
machine-readable JSON mode. Commands return zero only when the requested
operation completed or produced a valid plan; invalid input, unavailable
dependencies, authorization failures, and uncertain remote outcomes return a
non-zero status without claiming activation.

| Command | Input and output | Privilege and failure behavior |
| --- | --- | --- |
| `fleet init` | Destination and pinned inputs; creates a fleet template | Administrator filesystem access; refuses non-empty destinations |
| `node plan` | Node descriptor and hardware profile; prints evaluated changes | Read-only; evaluation errors identify the invalid descriptor |
| `node enroll` | Target, profile, and explicit authorization; writes a node declaration | Root/installer boundary; never embeds private credentials |
| `deploy plan` | Immutable fleet revision and target; prints staged closure and generation | Read-only remote evaluation/build; network and build errors are explicit |
| `deploy apply` | Previously planned immutable artifact and target | Administrator/root boundary; activates only the exact staged generation |
| `status` | Optional node/application filters; prints observed state | Read-only; stale or unknown state is reported as unknown |

## Daemon roles

The node agent is supervised by systemd, reports local facts and systemd state,
and applies only authorized assignments. A controller is elected separately
from etcd's Raft leader, reads desired and observed state, and writes bounded,
auditable assignments. Neither daemon requires the portal or application
database to start.

## Application record

An application record is a versioned typed declaration containing an instance
identifier, lifecycle and eligibility policy, required systemd units, ports and
readiness checks, resource requirements, dependencies, storage/provider needs,
ingress/VIP policy, and supported SSO capabilities. Unsupported capabilities
are explicit; secrets are references to an out-of-band mechanism and never
values in the record.

## Error model

Errors are categorized as `invalid_input`, `unauthorized`, `unavailable`,
`conflict`, `build_failed`, `activation_failed`, or `uncertain`. Every error
has an operation identifier and safe context suitable for logs; secrets are
redacted. `uncertain` is terminal for the current operation until authoritative
state is inspected, so a timeout never implies that a deployment or ownership
change did not happen.

Stable surface: command names, exit semantics, record categories, and the
separation between agent and controller. Private surface: Python module names,
serialized etcd keys, internal event formats, and controller election details.

## Storage provider boundary

Core consumes provider status and ownership verification through a typed
boundary. Local and ephemeral volumes work without a storage application; shared
and external volumes remain blocked until their declared provider is available
and ownership safety is verified. ZFS and NFS implementation details belong to
provider applications, not the scheduler core.
