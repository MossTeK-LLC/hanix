{ lib, ... }:

{
  imports = [ ./modules/hanix.nix ./policies/admin.nix ];
  system.stateVersion = "24.11";
  networking.hostName = lib.mkDefault "sample";
  fileSystems."/" = { device = "tmpfs"; fsType = "tmpfs"; };
}
