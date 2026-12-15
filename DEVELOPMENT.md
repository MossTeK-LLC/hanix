# HaNix development checks

Run all checks from a clean checkout with:

```sh
nix develop
PYTHONPATH=src pytest -q
ruff check .
mypy src
nix flake check --no-build
```

The flake pins nixpkgs and supplies Python, pytest, Ruff, and mypy so host
tooling is not part of the result. Pytest verifies behavior, Ruff enforces
format-compatible Python linting and docstring rules, and mypy checks the
typed package boundary. `nix flake check` evaluates the package, import check,
and test derivation.

Quality failures are intentional failures: for example, introducing an
unused import makes `ruff check .` non-zero, while an incompatible annotation
makes `mypy src` non-zero. No CI workflow is added until repository hosting
settings are established.

## Disposable enrollment procedure

Fresh-install validation uses `nix build .#checks.x86_64-linux.installerDirect
--accept-flake-config --no-link`; it creates only test-driver disks, installs
the exact system closure, verifies GRUB, reboots the installed target, and
checks administrator SSH before cleanup. Existing-host validation uses
`nix build .#checks.x86_64-linux.existing --accept-flake-config --no-link`;
the fixture creates a disposable ZFS data dataset, preserves a marker, and
rolls back the system profile without formatting the disk.

If a test fails, the NixOS test driver cleans its state directory; inspect the
failure log before rerunning. Physical disks, credentials, fleet checkouts and
production nodes are never targets of these checks. Enrollment authorization,
host-key verification, and recovery credentials are supplied at runtime under
`/run`, not stored in the Nix store.

## Deployment-first gate

The deployment foundation is usable before etcd or application scheduling
exists. The standalone flow resolves an external full revision, stages its
closure and GC root, requires explicit approval before exact activation, and
retains the prior generation for rollback. Invalid or mutable revisions fail
before staging; a broken build records a failed operation without replacing
the current generation.

The disposable `deploy` NixOS test boots the deployment-only platform and
applies two distinct system specialisations followed by the first one again,
verifying update and rollback through native `switch-to-configuration test`.
Installation and existing-host preservation are covered by `installerDirect`
and `existing`; no scheduler, etcd service, application registry, or portal is
required for this gate. Reproduce it with:

```sh
nix build .#checks.x86_64-linux.installerDirect --accept-flake-config
nix build .#checks.x86_64-linux.existing --accept-flake-config
nix build .#checks.x86_64-linux.deploy --accept-flake-config
```
