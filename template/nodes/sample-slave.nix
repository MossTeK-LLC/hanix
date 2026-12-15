{
  role = "slave";
  hardwareProfile = "uefi-zfs";
  groups = [ ];
  system = "x86_64-linux";
  configuration = [
    ({ ... }: {
      networking.hostName = "sample-slave";
      networking.hostId = "deadbeef";
    })
  ];
}
