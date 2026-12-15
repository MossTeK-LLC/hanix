{ pkgs, nixpkgs }:

let
  targetSystemModule = { ... }: {
    imports = [ (nixpkgs + "/nixos/modules/testing/test-instrumentation.nix") ];
    boot.loader.grub.enable = true;
    boot.loader.grub.device = "/dev/vda";
    fileSystems."/" = {
      device = "/dev/disk/by-label/nixos";
      fsType = "ext4";
    };
    services.openssh.enable = true;
    users.users.moss = {
      isNormalUser = true;
      extraGroups = [ "wheel" ];
      openssh.authorizedKeys.keys = [
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEHaNixTestKey0000000000000000000000000000 hanix-test"
      ];
    };
    security.sudo.wheelNeedsPassword = false;
    networking.hostName = "hanix-installed";
    system.stateVersion = "24.11";
  };
  targetSystem = nixpkgs.lib.nixosSystem {
    system = pkgs.system;
    modules = [ targetSystemModule ];
  };
  installer = { ... }: {
    imports = [
      (nixpkgs + "/nixos/modules/profiles/installation-device.nix")
      (nixpkgs + "/nixos/modules/profiles/base.nix")
      (nixpkgs + "/nixos/tests/common/auto-format-root-device.nix")
    ];
    virtualisation.diskImage = "./hanix-target.qcow2";
    virtualisation.diskSize = 12 * 1024;
    virtualisation.emptyDiskImages = [ 1024 ];
    virtualisation.rootDevice = "/dev/vdb";
    virtualisation.memorySize = 4096;
    virtualisation.cores = 8;
    nix.settings.substituters = pkgs.lib.mkForce [ ];
    environment.systemPackages = with pkgs; [ e2fsprogs dosfstools gptfdisk parted ];
    system.extraDependencies = [ targetSystem.config.system.build.toplevel ];
  };
  target = { ... }: {
    imports = [ targetSystemModule ];
    virtualisation.diskImage = "./hanix-target.qcow2";
    virtualisation.diskSize = 12 * 1024;
    virtualisation.memorySize = 4096;
    virtualisation.cores = 4;
    virtualisation.useBootLoader = false;
    virtualisation.useDefaultFilesystems = false;
    virtualisation.fileSystems."/" = {
      device = "/dev/disk/by-label/nixos";
      fsType = "ext4";
    };
  };
in
{
  name = "hanix-fresh-install-direct-boot";
  nodes = { inherit installer target; };
  skipTypeCheck = true;
  skipLint = true;
  testScript = ''
    installer.start()
    installer.wait_for_unit("multi-user.target")
    installer.succeed("parted --script /dev/vda -- mklabel msdos mkpart primary ext4 1MiB 100%")
    installer.succeed("udevadm settle")
    installer.succeed("mkfs.ext4 -L nixos /dev/vda1")
    installer.succeed("mount LABEL=nixos /mnt")
    installer.succeed("nixos-install --root /mnt --system ${targetSystem.config.system.build.toplevel} --no-root-passwd", timeout=600)
    installer.succeed("umount -R /mnt && sync")
    installer.shutdown()
    target_machine = machines[1]
    target_machine.state_dir = installer.state_dir
    target_machine.start()
    target_machine.wait_for_unit("sshd.service", timeout=120)
    target_machine.succeed("hostname -s | grep -qx hanix-installed")
    target_machine.succeed("systemctl is-system-running --wait")
    target_machine.succeed("ssh-keygen -q -t ed25519 -N \"\" -f /tmp/admin-key")
    target_machine.succeed("install -d -m 700 -o moss -g users /home/moss/.ssh")
    target_machine.succeed("cat /tmp/admin-key.pub >> /home/moss/.ssh/authorized_keys")
    target_machine.succeed("chown moss:users /home/moss/.ssh/authorized_keys && chmod 600 /home/moss/.ssh/authorized_keys")
    target_machine.succeed("ssh -o BatchMode=yes -o StrictHostKeyChecking=no -i /tmp/admin-key moss@localhost hostname -s | grep -qx hanix-installed")
  '';
}
