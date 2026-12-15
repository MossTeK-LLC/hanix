{ config, lib, pkgs, ... }:

let
  settings = config.services.hanix.etcd;
in
{
  options.services.hanix.etcd = {
    enable = lib.mkEnableOption "the HaNix etcd member";
    name = lib.mkOption {
      type = lib.types.str;
      description = "Stable etcd member name.";
    };
    initialCluster = lib.mkOption {
      type = lib.types.str;
      description = "Explicit initial cluster membership string.";
    };
    initialState = lib.mkOption {
      type = lib.types.enum [ "new" "existing" ];
      default = "existing";
      description = "Whether this member joins a new or existing cluster.";
    };
    clientUrl = lib.mkOption {
      type = lib.types.str;
      description = "Advertised client URL.";
    };
    peerUrl = lib.mkOption {
      type = lib.types.str;
      description = "Advertised peer URL.";
    };
    listenClientUrl = lib.mkOption {
      type = lib.types.str;
      default = "http://0.0.0.0:2379";
      description = "Local client listener URL.";
    };
    listenPeerUrl = lib.mkOption {
      type = lib.types.str;
      default = "http://0.0.0.0:2380";
      description = "Local peer listener URL.";
    };
    dataDir = lib.mkOption {
      type = lib.types.path;
      default = "/var/lib/hanix/etcd";
      description = "Persistent etcd data directory.";
    };
    clientTls = lib.mkOption {
      default = null;
      type = lib.types.nullOr (lib.types.submodule {
        options = {
          ca = lib.mkOption { type = lib.types.path; };
          certificate = lib.mkOption { type = lib.types.path; };
          key = lib.mkOption { type = lib.types.path; };
        };
      });
      description = "Required client mTLS files when configured.";
    };
    peerTls = lib.mkOption {
      default = null;
      type = lib.types.nullOr (lib.types.submodule {
        options = {
          ca = lib.mkOption { type = lib.types.path; };
          certificate = lib.mkOption { type = lib.types.path; };
          key = lib.mkOption { type = lib.types.path; };
        };
      });
      description = "Required peer mTLS files when configured.";
    };
  };

  config = lib.mkIf settings.enable {
    assertions = [
      {
        assertion = settings.initialCluster != "";
        message = "HaNix etcd requires an explicit initial cluster.";
      }
      {
        assertion = (settings.clientTls == null) == (settings.peerTls == null);
        message = "HaNix etcd client and peer TLS must be enabled together.";
      }
      {
        assertion = settings.initialState == "existing" || settings.name != "";
        message = "New HaNix etcd members require a stable name.";
      }
    ];
    systemd.services.hanix-etcd = {
      description = "HaNix etcd coordination member";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      serviceConfig = {
        ExecStart = [ (lib.concatStringsSep " " ([
          "${pkgs.etcd}/bin/etcd"
          "--name ${settings.name}"
          "--data-dir ${settings.dataDir}"
          "--initial-cluster ${settings.initialCluster}"
          "--initial-cluster-state ${settings.initialState}"
          "--advertise-client-urls ${settings.clientUrl}"
          "--listen-client-urls ${settings.listenClientUrl}"
          "--initial-advertise-peer-urls ${settings.peerUrl}"
          "--listen-peer-urls ${settings.listenPeerUrl}"
        ] ++ lib.optionals (settings.clientTls != null) [
          "--client-cert-auth"
          "--trusted-ca-file ${settings.clientTls.ca}"
          "--cert-file ${settings.clientTls.certificate}"
          "--key-file ${settings.clientTls.key}"
          "--peer-client-cert-auth"
          "--peer-trusted-ca-file ${settings.peerTls.ca}"
          "--peer-cert-file ${settings.peerTls.certificate}"
          "--peer-key-file ${settings.peerTls.key}"
        ])) ];
        DynamicUser = true;
        StateDirectory = "hanix/etcd";
        Restart = "on-failure";
        RestartSec = "5s";
      };
    };
  };
}
