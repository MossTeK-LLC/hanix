{ pkgs, ... }:

let
  cluster = "master1=http://master1:2380,master2=http://master2:2380,master3=http://master3:2380";
  master = name: { ... }: {
    imports = [ ../nix/modules/etcd.nix ];
    environment.etc."hanix/remote-source".text = "github:example/hanix-fleet?rev=fixture-1";
    networking.firewall.allowedTCPPorts = [ 2379 2380 ];
    services.hanix.etcd = { enable = true; inherit name; initialCluster = cluster; initialState = "new"; clientUrl = "http://${name}:2379"; peerUrl = "http://${name}:2380"; };
  };
in {
  name = "hanix-complete-test-fleet";
  nodes = {
    master1 = master "master1";
    master2 = master "master2";
    master3 = master "master3";
    slave1 = { ... }: { environment.etc."hanix/remote-source".text = "github:example/hanix-fleet?rev=fixture-1"; services.httpd.enable = true; networking.firewall.allowedTCPPorts = [ 80 ]; services.httpd.virtualHosts."_" = { documentRoot = pkgs.writeTextDir "index.html" "slave1-ready"; }; };
    slave2 = { ... }: { environment.etc."hanix/remote-source".text = "github:example/hanix-fleet?rev=fixture-1"; services.httpd.enable = true; networking.firewall.allowedTCPPorts = [ 80 ]; services.httpd.virtualHosts."_" = { documentRoot = pkgs.writeTextDir "index.html" "slave2-ready"; }; };
  };
  testScript = ''
    start_all()
    for machine in [master1, master2, master3]:
        machine.wait_for_unit("hanix-etcd.service", timeout=40)
    master1.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://master1:2379,http://master2:2379,http://master3:2379 endpoint health")
    for machine in [slave1, slave2]:
        machine.wait_for_unit("httpd.service", timeout=30)
    slave1.succeed("test -s /etc/hanix/remote-source")
    slave2.succeed("curl --fail --silent http://127.0.0.1/ | grep -F slave2-ready")
    slave1.shutdown()
    master2.shutdown()
    slave1.start()
    master2.start()
    master2.wait_for_unit("hanix-etcd.service", timeout=40)
    slave1.wait_for_unit("httpd.service", timeout=30)
    master1.succeed("${pkgs.etcd}/bin/etcdctl --endpoints=http://master1:2379,http://master2:2379,http://master3:2379 endpoint health")
    slave1.succeed("test -s /etc/hanix/remote-source")
    master1.succeed("rss=$(ps -eo comm,rss | awk '$1 == \"etcd\" {sum += $2} END {print sum + 0}'); test $rss -lt 262144")
    master1.succeed("test $(du -sk /var/lib/hanix/etcd | cut -f1) -lt 65536")
  '';
}
