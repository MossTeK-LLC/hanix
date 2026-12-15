# HaNix application standard

An application is a versioned Nix flake plus a native NixOS module and
registry metadata. The module declares installation and service lifecycle;
HaNix owns placement, ownership, readiness observation and failover.

## Contract checklist

| Area | Required declaration | Rule |
| --- | --- | --- |
| Identity | `schemaVersion`, `appId`, `instanceId`, `contractVersion` | Stable and unique identifiers |
| Version | `upstreamVersion`, immutable `flakeRevision` | Identify the exact source |
| Lifecycle | `singleton`, `global`, or `native` | Singleton writers require a main unit |
| Eligibility | groups or nodes | Do not mix group and node placement |
| Units | `units`, `mainUnit` | Use systemd; no custom supervisor |
| Readiness | `systemd`, `tcp`, or `http` plus timeout | Running is not automatically ready |
| Network | port, private bind, optional domain/VIP | Ingress publishes verified endpoints |
| SSO | capability plus `none`, `oidc`, `saml`, or `proxy` | Unsupported modes fail validation |
| Resources | CPU shares and optional memory | Keep defaults modest |
| Storage | provider/dataset requirements | Verify required mounts before startup |
| Dependencies | provider/application identifiers | Failure blocks safely |

## Core declaration

The core application options are under `services.hanix.apps`:

```nix
{
  services.hanix.apps.example = {
    enable = true;
    appType = "singleton";
    placement.groups = [ "workload" ];
    units = [ "example.service" ];
    mainUnit = "example.service";
    port = 8080;
    web = { enable = true; domain = "example.example.org"; serveVip = true; };
    capabilities = { sso = false; storage = false; };
    readiness = "tcp";
    startupTimeout = 30;
    shutdownTimeout = 30;
  };
}
```

The registry-owned module defines the package, systemd unit and service
settings separately. A singleton must not independently start on boot unless
it is explicitly declared as `native`.

## Provider and secret rules

PostgreSQL, NFS, Caddy, Keepalived and Authentik are independently deployable
provider applications, not mandatory core dependencies. Providers expose a
readiness boundary and fail closed when unavailable. Credentials are runtime
secret references, never metadata, fixtures, logs or generated manifests.

## Endpoint and readiness rules

Publish an endpoint only after assignment, unit readiness and valid liveness.
Publications carry an instance and generation. Consumers ignore stale
generations and withdraw a route when the current generation is revoked.

## Required tests

An app should provide a disposable NixOS test for module evaluation, startup,
readiness, its private endpoint, unsupported configuration, provider failure,
and persistent-data backup/restore where applicable:

```sh
nix flake check --accept-flake-config
```
