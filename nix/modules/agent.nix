{ config, lib, pkgs, ... }:

let
  settings = config.services.hanix.agent;
in
{
  options.services.hanix.agent = {
    enable = lib.mkEnableOption "the HaNix node agent";
    command = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      description = "Absolute executable and arguments for the agent process.";
    };
    user = lib.mkOption {
      type = lib.types.str;
      default = "hanix-agent";
      description = "Unprivileged agent account.";
    };
    group = lib.mkOption {
      type = lib.types.str;
      default = "hanix-agent";
      description = "Unprivileged agent group.";
    };
  };

  config = lib.mkIf settings.enable {
    users.groups.${settings.group} = { };
    users.users.${settings.user} = {
      isSystemUser = true;
      group = settings.group;
    };
    systemd.services.hanix-agent = {
      description = "HaNix node agent";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      serviceConfig = {
        ExecStart = lib.concatStringsSep " " (map lib.escapeShellArg settings.command);
        User = settings.user;
        Group = settings.group;
        Restart = "on-failure";
        RestartSec = "5s";
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = true;
        ReadWritePaths = [ "/run/hanix" ];
        RuntimeDirectory = "hanix";
      };
    };
  };
}
