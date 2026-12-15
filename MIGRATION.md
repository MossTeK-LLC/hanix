# HaNix migration plan

Migration is not authorized by this document. Before touching a host, inventory
the three active ThinkCentres, main-node, the offline fourth ThinkCentre, disks,
ZFS pools, application data, network identity, backups, SSH recovery keys and
the external GitHub source. Verify a restorable backup and console/recovery
access for the exact host, then migrate one host at a time while quorum and an
eligible workload owner remain healthy. Preserve main-node's desktop install.

For every host, record the intended target, backup evidence, recovery path,
rollback generation and maintainer approval. Stop before disk replacement or
clean installation if any item is missing; no destructive command is supplied
here.

## Host authorization worksheet

| Target | Intended role | Facts to confirm before approval | Backup/recovery proof | Rollback |
|---|---|---|---|---|
| Lenovo ThinkCentre 1 | master, etcd member | disk IDs, RAM, IP, hostname, existing pools | restorable system/app backup and console access | boot previous installation or approved generation |
| Lenovo ThinkCentre 2 | master, etcd member | disk IDs, RAM, IP, hostname, existing pools | restorable system/app backup and console access | boot previous installation or approved generation |
| Lenovo ThinkCentre 3 | master, etcd member | disk IDs, RAM, IP, hostname, existing pools | restorable system/app backup and console access | boot previous installation or approved generation |
| Lenovo ThinkCentre 4 | excluded until repaired | hardware repair and stable device identity | independent recovery access | leave untouched |
| Main desktop | slave/heavy-workload group | desktop data, disk IDs, RAM, IP and existing NixOS generation | desktop backup and recovery key test | retain current desktop generation |

The worksheet is intentionally incomplete until those facts and restore tests
are supplied; unknown values must not be guessed. Approval is per host and per
destructive action, with quorum, workload ownership, and recovery access
confirmed immediately before work.
