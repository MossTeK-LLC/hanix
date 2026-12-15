{ pkgs, ... }:

{
  name = "hanix-storage-gate";
  nodes = {
    server = { ... }: {
      imports = [ ../nix/modules/nfs.nix ];
      networking.firewall.allowedTCPPorts = [ 2049 ];
      boot.supportedFilesystems = [ "zfs" ];
      networking.hostId = "deadbeef";
      environment.systemPackages = [ pkgs.zfs ];
      services.hanix.nfsProvider = {
        enable = true;
        exportPath = "/srv/hanix/data";
        authorizedClients = [ "worker1" "worker2" ];
        providerNode = "server";
      };
      virtualisation.emptyDiskImages = [ 1024 ];
    };
    worker1 = { ... }: {
      environment.systemPackages = [ pkgs.nfs-utils ];
    };
    worker2 = { ... }: {
      environment.systemPackages = [ pkgs.nfs-utils ];
    };
  };
  testScript = ''
    start_all()
    server.succeed("zpool create -o ashift=12 -O compression=lz4 -O dedup=off -O mountpoint=none hanix-data /dev/vdb")
    server.succeed("zfs create -o mountpoint=/srv/hanix/data hanix-data/apps")
    server.succeed("chmod 0777 /srv/hanix/data")
    server.succeed("systemctl restart nfs-server.service hanix-nfs-provider.service")
    server.wait_for_unit("hanix-nfs-provider.service", timeout=60)
    server.succeed("exportfs -v")
    worker1.succeed("mkdir -p /mnt/shared")
    try:
        worker1.succeed("timeout 20 mount -t nfs -o vers=4,proto=tcp server:/ /mnt/shared")
    except Exception:
        print(server.succeed("exportfs -v; journalctl -u nfs-server --no-pager || true"))
        raise
    worker1.succeed("echo preserved-data > /mnt/shared/data.txt && sync && umount /mnt/shared")
    worker2.succeed("mkdir -p /mnt/shared && mount -t nfs -o vers=4,proto=tcp server:/ /mnt/shared")
    worker2.succeed("grep -qx preserved-data /mnt/shared/data.txt && umount /mnt/shared")
    worker2.fail("timeout 10 mount -t nfs -o vers=4,proto=tcp server:/missing /mnt/shared")
    server.succeed("systemctl stop nfs-server.service")
    worker2.fail("timeout 10 mount -t nfs -o vers=4,proto=tcp server:/ /mnt/shared")
    server.succeed("systemctl start nfs-server.service")
    server.succeed("systemctl restart hanix-nfs-provider.service")
    server.succeed("exportfs -v")
    worker2.succeed("mount -t nfs -o vers=4,proto=tcp server:/ /mnt/shared && grep -qx preserved-data /mnt/shared/data.txt && umount /mnt/shared")
    server.succeed("zpool status hanix-data")
    server.succeed("zfs get -H -o value dedup hanix-data/apps | grep -qx off")
  '';
}
