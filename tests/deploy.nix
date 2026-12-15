{ pkgs, ... }:

{
  name = "hanix-two-revision-deployment";
  nodes.machine = { ... }: {
    networking.hostName = pkgs.lib.mkForce "machine";
    specialisation.revisionA.configuration = {
      environment.etc."hanix-revision".text = "revision-a";
    };
    specialisation.revisionB.configuration = {
      environment.etc."hanix-revision".text = "revision-b";
    };
  };
  testScript = { nodes, ... }:
    let
      specialisations = "${nodes.machine.system.build.toplevel}/specialisation";
    in ''
    machine.wait_for_unit("multi-user.target")
    machine.succeed("${specialisations}/revisionA/bin/switch-to-configuration test")
    machine.succeed("grep -qx revision-a /etc/hanix-revision")
    machine.succeed("${specialisations}/revisionB/bin/switch-to-configuration test")
    machine.succeed("grep -qx revision-b /etc/hanix-revision")
    machine.succeed("${specialisations}/revisionA/bin/switch-to-configuration test")
    machine.succeed("grep -qx revision-a /etc/hanix-revision")
  '';
}
