{ pkgs, nixpkgs }:

let
  targetSystemModule = { ... }: {
    boot.loader.systemd-boot.enable = true;
    boot.loader.efi.canTouchEfiVariables = false;
    boot.supportedFilesystems = [ "zfs" ];
    boot.initrd.supportedFilesystems = [ "zfs" ];
    boot.initrd.availableKernelModules = [ "virtio_pci" "virtio_blk" ];
  boot.kernelParams = [ "root=ZFS=zroot/root" "console=ttyS0,115200n8" "earlycon=ttyS0,115200n8" ];
    boot.zfs.forceImportRoot = true;
    networking.hostId = "deadbeef";
    fileSystems."/" = { device = "zroot/root"; fsType = "zfs"; };
    fileSystems."/nix" = { device = "zroot/nix"; fsType = "zfs"; };
    fileSystems."/home" = { device = "zroot/home"; fsType = "zfs"; };
    fileSystems."/boot" = { device = "/dev/disk/by-label/EFI"; fsType = "vfat"; };
    services.openssh.enable = true;
    users.users.moss = {
      isNormalUser = true;
      extraGroups = [ "wheel" ];
      openssh.authorizedKeys.keys = [
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKCJIC9BrSIHY1xX5+t/7/DbuvRcS6Azn/KiG8cHDFyd moss@nad"
      ];
    };
    security.sudo.wheelNeedsPassword = false;
    networking.hostName = "hanix-zfs-installed";
    system.stateVersion = "24.11";
  };
  targetSystem = nixpkgs.lib.nixosSystem {
    system = pkgs.system;
    modules = [ targetSystemModule ];
  };
  targetRegistration = pkgs.closureInfo {
    rootPaths = [ targetSystem.config.system.build.toplevel ];
  };
  targetClosure = pkgs.runCommand "hanix-zfs-target-closure" {
    nativeBuildInputs = [ pkgs.nix ];
    exportReferencesGraph = "closure ${targetSystem.config.system.build.toplevel}";
  } ''
    state=$TMPDIR/nix-state
    mkdir -p "$state/db" "$state/profiles"
    NIX_STATE_DIR="$state" nix-store --load-db < ${targetRegistration}/registration
    NIX_STATE_DIR="$state" nix-store --export $(awk '$1 ~ /^\/nix\/store\// { print $1 }' closure) > $out
  '';
  installer = { ... }: {
    imports = [
      (nixpkgs + "/nixos/modules/profiles/installation-device.nix")
      (nixpkgs + "/nixos/modules/profiles/base.nix")
      (nixpkgs + "/nixos/tests/common/auto-format-root-device.nix")
    ];
    virtualisation.diskImage = "./hanix-zfs-target.qcow2";
    virtualisation.diskSize = 16 * 1024;
    virtualisation.emptyDiskImages = [ 1024 ];
    virtualisation.rootDevice = "/dev/vdb";
    virtualisation.memorySize = 1024;
    virtualisation.cores = 2;
    nix.settings.substituters = pkgs.lib.mkForce [ ];
    environment.systemPackages = with pkgs; [ dosfstools gptfdisk zfs ];
    environment.etc."hanix-target-closure".source = targetClosure;
  };
  target = { lib, ... }: {
    imports = [ targetSystemModule ];
    virtualisation.diskImage = "./hanix-zfs-target.qcow2";
    virtualisation.diskSize = 16 * 1024;
    virtualisation.memorySize = 1024;
    virtualisation.cores = 2;
    virtualisation.useBootLoader = false;
    virtualisation.rootDevice = null;
    virtualisation.fileSystems."/" = lib.mkForce {
      device = "zroot/root";
      fsType = "zfs";
    };
  };
in {
  name = "hanix-fresh-zfs-install";
  nodes = { inherit installer target; };
  skipTypeCheck = true;
  skipLint = true;
  testScript = ''
    installer.start()
    installer.wait_for_unit("multi-user.target")
    installer.succeed("sgdisk --zap-all /dev/vda")
    installer.succeed("sgdisk -n 1:1M:+512M -t 1:EF00 -n 2:0:0 -t 2:BF00 /dev/vda")
    installer.succeed("mkfs.vfat -n EFI /dev/vda1")
    installer.succeed("zpool create -R /mnt -O mountpoint=none zroot /dev/vda2")
    installer.succeed("zfs create -o mountpoint=legacy zroot/root && mount -t zfs zroot/root /mnt")
    installer.succeed("zfs create -o mountpoint=legacy zroot/nix && mkdir -p /mnt/nix && mount -t zfs zroot/nix /mnt/nix")
    installer.succeed("zfs create -o mountpoint=legacy zroot/home && mkdir -p /mnt/home && mount -t zfs zroot/home /mnt/home")
    installer.succeed("mkdir -p /mnt/boot && mount /dev/vda1 /mnt/boot")
    installer.succeed("nix-store --import --store /mnt < /etc/hanix-target-closure")
    installer.succeed("nixos-install --root /mnt --system ${targetSystem.config.system.build.toplevel} --no-root-passwd --no-channel-copy --option substitute false --option require-sigs false", timeout=600)
    installer.succeed("findmnt -n -o FSTYPE /mnt | grep -qx zfs")
    installer.succeed("zpool status zroot")
    installer.succeed("test -e /mnt/etc/NIXOS && test -L /mnt/nix/var/nix/profiles/system")
    installer.succeed("umount /mnt/boot /mnt/home /mnt/nix /mnt")
    installer.succeed("zpool export zroot")
    installer.shutdown()
    import os
    import shutil
    from pathlib import Path
    shutil.copyfile(
        Path(installer.state_dir) / "hanix-zfs-target.qcow2",
        Path(os.environ["out"]) / "hanix-zfs-target.qcow2",
    )
    target_machine = machines[1]
    target_machine.state_dir = installer.state_dir
    target_machine.start()
    target_machine.wait_for_unit("sshd.service", timeout=180)
    target_machine.succeed("findmnt -n -o FSTYPE / | grep -qx zfs")
    target_machine.succeed("zpool status zroot")
    target_machine.succeed("hostname -s | grep -qx hanix-zfs-installed")
  '';
}
