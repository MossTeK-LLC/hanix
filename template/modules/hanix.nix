{ config, lib, ... }:

let
  inherit (lib) mkEnableOption mkOption types;
  timeoutOptions = {
    startup = mkOption { type = types.ints.positive; default = 30; };
    shutdown = mkOption { type = types.ints.positive; default = 30; };
  };
in
{
  options.services.hanix = {
    enable = mkEnableOption "the HaNix node integration";
    role = mkOption {
      type = types.nullOr (types.enum [ "master" "slave" ]);
      default = null;
      description = "Role derived from the fleet node descriptor.";
    };
    identity = mkOption { type = types.str; default = ""; };
    fleetRef = mkOption { type = types.str; default = ""; };
    agent.enable = mkOption { type = types.bool; default = true; };
    controller.enable = mkOption { type = types.bool; default = false; };
    etcd.endpoints = mkOption { type = types.listOf types.str; default = [ ]; };
    auth.secretPath = mkOption { type = types.nullOr types.path; default = null; };
    timeouts = mkOption { type = types.submodule { options = timeoutOptions; }; default = { }; };
    resources = {
      cpuShares = mkOption { type = types.ints.positive; default = 100; };
      memoryLimit = mkOption { type = types.nullOr types.str; default = null; };
    };
  };

  config = {
    assertions = [
      {
        assertion = config.services.hanix.role != null || !config.services.hanix.enable;
        message = "services.hanix.role must come from the node descriptor when enabled";
      }
      {
        assertion = !(config.services.hanix.role == "slave" && config.services.hanix.controller.enable);
        message = "a slave node cannot enable the HaNix controller";
      }
    ];
  };
}
