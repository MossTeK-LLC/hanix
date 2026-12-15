{
  role = "master";
  hardwareProfile = "uefi-zfs";
  groups = [ "network" "workload" ];
  system = "x86_64-linux";
  configuration = [
    ({ ... }: {
      networking.hostName = "sample-master";
      networking.hostId = "deadbeef";
    })
  ];
}
