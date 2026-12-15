{ pkgs, ... }:

{
  environment.systemPackages = [ pkgs.hello ];
  networking.firewall.allowedTCPPorts = [ 8080 ];
}
