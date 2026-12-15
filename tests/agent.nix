{ pkgs, ... }:

{
  name = "hanix-agent-supervision";
  nodes.machine = { ... }: {
    imports = [ ../nix/modules/agent.nix ];
    services.hanix.agent = {
      enable = true;
      command = [ "${pkgs.coreutils}/bin/sleep" "infinity" ];
    };
  };
  testScript = ''
    machine.wait_for_unit("hanix-agent.service")
    machine.succeed("systemctl is-active hanix-agent.service")
    machine.succeed("systemctl restart hanix-agent.service")
    machine.wait_for_unit("hanix-agent.service")
    machine.succeed("systemctl is-active hanix-agent.service")
  '';
}
