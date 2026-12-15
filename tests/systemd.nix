{ pkgs, ... }:

let
  python = pkgs.python312.withPackages (ps: [ ps.dbus-next ]);
  check = pkgs.writeText "hanix-systemd-check.py" ''
    import asyncio
    from dbus_next.aio import MessageBus
    from dbus_next.constants import BusType
    from hanix.systemd import DbusSystemdBackend, SystemdAdapter

    async def check():
        backend = DbusSystemdBackend(MessageBus(bus_type=BusType.SYSTEM))
        await backend.connect()
        adapter = SystemdAdapter({"hanix-dbus-fixture.service"}, backend)
        state = await adapter.state("hanix-dbus-fixture.service")
        assert state.active == "active"
        await adapter.stop("hanix-dbus-fixture.service")
        await adapter.start("hanix-dbus-fixture.service")
        state = await adapter.state("hanix-dbus-fixture.service")
        assert state.active == "active"

    asyncio.run(check())
  '';
in
{
  name = "hanix-systemd-dbus";
  nodes.machine = { ... }: {
    environment.systemPackages = [ python ];
    environment.variables.PYTHONPATH = "${../src}";
    systemd.services.hanix-dbus-fixture = {
      description = "HaNix D-Bus fixture";
      wantedBy = [ "multi-user.target" ];
      serviceConfig = {
        ExecStart = "${pkgs.coreutils}/bin/sleep 300";
        Restart = "no";
      };
    };
  };
  testScript = ''
    machine.wait_for_unit("hanix-dbus-fixture.service")
    machine.succeed("${python}/bin/python ${check}")
    machine.succeed("systemctl stop hanix-dbus-fixture.service")
    machine.succeed("systemctl start hanix-dbus-fixture.service")
    machine.wait_for_unit("hanix-dbus-fixture.service")
  '';
}
