{ pkgs, ... }:

{
  name = "hanix-etcd-membership";
  nodes = {
    member1 = { ... }: {
      imports = [ ../nix/modules/etcd.nix ];
      networking.firewall.allowedTCPPorts = [ 2379 2380 ];
      services.hanix.etcd = {
        enable = true; name = "member1";
        initialCluster = "member1=http://member1:2380,member2=http://member2:2380,member3=http://member3:2380";
        initialState = "new"; clientUrl = "http://member1:2379"; peerUrl = "http://member1:2380";
      };
    };
    member2 = { ... }: {
      imports = [ ../nix/modules/etcd.nix ];
      networking.firewall.allowedTCPPorts = [ 2379 2380 ];
      services.hanix.etcd = {
        enable = true; name = "member2";
        initialCluster = "member1=http://member1:2380,member2=http://member2:2380,member3=http://member3:2380";
        initialState = "new"; clientUrl = "http://member2:2379"; peerUrl = "http://member2:2380";
      };
    };
    member3 = { ... }: {
      imports = [ ../nix/modules/etcd.nix ];
      networking.firewall.allowedTCPPorts = [ 2379 2380 ];
      services.hanix.etcd = {
        enable = true; name = "member3";
        initialCluster = "member1=http://member1:2380,member2=http://member2:2380,member3=http://member3:2380";
        initialState = "new"; clientUrl = "http://member3:2379"; peerUrl = "http://member3:2380";
      };
    };
  };
  testScript = ''
    start_all()
    for machine in [member1, member2, member3]:
        try:
            machine.wait_for_unit("hanix-etcd.service", timeout=30)
        except Exception:
            print(machine.succeed("systemctl status hanix-etcd.service --no-pager || true; journalctl -u hanix-etcd.service --no-pager || true"))
            raise
    member1.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://member1:2379,http://member2:2379,http://member3:2379 endpoint health")
    member3.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://member1:2379 put /hanix/v1/quorum healthy")
    member2.shutdown()
    member1.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://member1:2379,http://member3:2379 get /hanix/v1/quorum")
    member3.shutdown()
    member1.fail("${pkgs.etcd}/bin/etcdctl --command-timeout=3s --endpoints=http://member1:2379 put /hanix/v1/no-quorum blocked")
    member2.start()
    member3.start()
    member2.wait_for_unit("hanix-etcd.service", timeout=30)
    member3.wait_for_unit("hanix-etcd.service", timeout=30)
    member2.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://member2:2379 get /hanix/v1/quorum")
    member1.block()
    member1.fail("${pkgs.etcd}/bin/etcdctl --command-timeout=3s --endpoints=http://member1:2379 put /hanix/v1/partition blocked")
    member1.unblock()
    member1.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://member1:2379 put /hanix/v1/idempotent one && ${pkgs.etcd}/bin/etcdctl --endpoints=http://member1:2379 put /hanix/v1/idempotent one")
  '';
}
