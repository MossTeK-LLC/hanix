{ pkgs, hanixPackage }:

let
  scenario = pkgs.writeText "hanix-ha-scenario.py" ''
    from hanix.fencing import FenceProof
    from hanix.orchestrator import HaCoordinator, OrchestratorNode

    coordinator = HaCoordinator("reference")
    nodes = (
        OrchestratorNode("node-a", "session-a"),
        OrchestratorNode("node-b", "session-b"),
        OrchestratorNode("node-c", "session-c"),
    )
    first = coordinator.assign(nodes)
    assert first.state == "assigned" and first.node_id == "node-a"
    assert coordinator.assign(nodes).state == "retained"
    assert coordinator.failover().state == "blocked"
    assert coordinator.failover(
        fence=FenceProof("node-a", "session-a", True)
    ).state == "released"
    second = coordinator.assign(nodes[1:])
    assert second.state == "assigned" and second.node_id == "node-b"
  '';
in
{
  name = "hanix-active-passive-ha";
  nodes = {
    controller = { ... }: {
      environment.systemPackages = [ hanixPackage ];
      systemd.services.hanix-fixture = {
        wantedBy = [ "multi-user.target" ];
        serviceConfig.ExecStart = "${pkgs.coreutils}/bin/sleep 600";
      };
    };
    node-a = { ... }: {
      systemd.services.hanix-fixture = {
        wantedBy = [ "multi-user.target" ];
        serviceConfig.ExecStart = "${pkgs.coreutils}/bin/sleep 600";
      };
    };
    node-b = { ... }: {
      systemd.services.hanix-fixture = {
        wantedBy = [ "multi-user.target" ];
        serviceConfig.ExecStart = "${pkgs.coreutils}/bin/sleep 600";
      };
    };
  };
  testScript = ''
    start_all()
    for machine in [controller, node_a, node_b]:
        machine.wait_for_unit("hanix-fixture.service", timeout=30)
    controller.succeed("PYTHONPATH=${hanixPackage}/lib/python3.12/site-packages ${pkgs.python3}/bin/python ${scenario}")
    node_a.shutdown()
    node_a.start()
    node_a.wait_for_unit("hanix-fixture.service", timeout=30)
    controller.succeed("PYTHONPATH=${hanixPackage}/lib/python3.12/site-packages ${pkgs.python3}/bin/python ${scenario}")
  '';
}
