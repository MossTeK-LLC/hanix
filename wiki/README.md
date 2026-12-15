# HaNix wiki

This wiki is the operator and application-author guide for HaNix. It describes
the contracts implemented by the core and the boundaries between core, fleet,
registry and providers.

## Start here

1. [Set up a private fleet](setup.md).
2. Read the [application standard](app-standard.md).
3. Follow the [registry authoring workflow](../../hanix-registry/wiki/app-authoring.md).
4. Use [operations and recovery](operations.md) for routine changes and failures.

## System model

```text
private fleet revision → immutable NixOS configuration → systemd units
         │                         │                         │
         └──────── desired state ──┴──── observed state ─────┘
                                      │
                                      ▼
                                    etcd
                                      │
                                      ▼
                              controller assignments
```

Git is authoritative for durable desired state. Etcd holds short-lived
coordination and observed runtime state. The agent reports facts and applies
authorized local assignments; the elected controller owns assignments. The
portal is optional and is not on the recovery path.

The wiki does not prescribe a physical IP plan, secret store, fencing device,
Authentik deployment or production topology. Those are site decisions and
belong in the private fleet after inventory and approval.
