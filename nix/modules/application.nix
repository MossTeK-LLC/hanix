{ config, lib, ... }:

let
  inherit (lib) mkOption types;
  appType = types.submodule ({ ... }: {
    options = {
      enable = lib.mkEnableOption "this HaNix application instance";
      appType = mkOption { type = types.enum [ "singleton" "global" "native" ]; default = "singleton"; };
      placement = {
        groups = mkOption { type = types.listOf types.str; default = [ ]; };
        nodes = mkOption { type = types.listOf types.str; default = [ ]; };
      };
      capabilities = {
        sso = mkOption { type = types.bool; default = false; };
        storage = mkOption { type = types.bool; default = false; };
      };
      units = mkOption { type = types.listOf types.str; default = [ ]; };
      mainUnit = mkOption { type = types.nullOr types.str; default = null; };
      port = mkOption { type = types.nullOr types.port; default = null; };
      web = {
        enable = mkOption { type = types.bool; default = false; };
        domain = mkOption { type = types.nullOr types.str; default = null; };
        serveVip = mkOption { type = types.bool; default = false; };
      };
      sso = {
        enable = mkOption { type = types.bool; default = false; };
        provider = mkOption { type = types.nullOr types.str; default = null; };
      };
      resources = {
        cpuShares = mkOption { type = types.ints.positive; default = 100; };
        memoryBytes = mkOption { type = types.nullOr types.ints.positive; default = null; };
      };
      storage = mkOption { type = types.listOf types.str; default = [ ]; };
      storageRequired = mkOption { type = types.bool; default = false; };
      dependencies = mkOption { type = types.listOf types.str; default = [ ]; };
      readiness = mkOption { type = types.enum [ "systemd" "tcp" "http" ]; default = "systemd"; };
      startupTimeout = mkOption { type = types.ints.positive; default = 30; };
      shutdownTimeout = mkOption { type = types.ints.positive; default = 30; };
    };
  });
in
{
  options.services.hanix.apps = mkOption {
    type = types.attrsOf appType;
    default = { };
    description = "Typed HaNix application instances.";
  };
  config.assertions = lib.concatLists (lib.mapAttrsToList (name: app: [
    { assertion = !app.web.enable || app.port != null; message = "app ${name} web mode requires a valid port"; }
    { assertion = !app.sso.enable || app.sso.provider != null; message = "app ${name} SSO requires an explicit provider"; }
    { assertion = !app.sso.enable || app.capabilities.sso; message = "app ${name} does not support SSO"; }
    { assertion = !app.storageRequired || (app.capabilities.storage && app.storage != [ ]); message = "app ${name} requires supported storage"; }
    { assertion = !(app.placement.groups != [ ] && app.placement.nodes != [ ]); message = "app ${name} placement cannot mix groups and nodes"; }
    { assertion = !app.web.serveVip || app.web.enable; message = "app ${name} VIP publication requires web.enable"; }
    { assertion = !app.enable || app.appType != "singleton" || app.mainUnit != null; message = "app ${name} singleton requires a main unit"; }
  ]) config.services.hanix.apps);
}
