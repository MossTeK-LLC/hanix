{
  description = "Private HaNix fleet";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-24.11";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      nodeEntries = builtins.readDir ./nodes;
      nodeFiles = builtins.filter
        (name: nodeEntries.${name} == "regular" && nixpkgs.lib.hasSuffix ".nix" name)
        (builtins.attrNames nodeEntries);
      nodeNames = map (name: builtins.substring 0 (builtins.stringLength name - 4) name) nodeFiles;
      groupEntries = builtins.readDir ./groups;
      groupFiles = builtins.filter
        (name: groupEntries.${name} == "regular" && nixpkgs.lib.hasSuffix ".nix" name)
        (builtins.attrNames groupEntries);
      groupNames = map (name: builtins.substring 0 (builtins.stringLength name - 4) name) groupFiles;
      validNodeName = name: builtins.match "[a-z][a-z0-9-]*[a-z0-9]" name != null || builtins.match "[a-z]" name != null;
      nodeDescriptor = name: import (./nodes + "/${name}.nix");
      manifestNode = name:
        let descriptor = nodeDescriptor name;
        in {
          inherit name;
          role = descriptor.role;
          groups = [ (if descriptor.role == "master" then "masters" else "slaves") ] ++ (descriptor.groups or []);
          hardwareProfile = descriptor.hardwareProfile;
          applications = [ ];
        };
      hanixManifest = {
        schemaVersion = 1;
        fleet = "private-hanix-fleet";
        nodes = map manifestNode nodeNames;
        applications = [ ];
      };
      nodeConfiguration = name:
        let descriptor = nodeDescriptor name;
            roleGroup = if descriptor.role == "master" then "masters" else "slaves";
            requestedGroups = [ roleGroup ] ++ (descriptor.groups or []);
            groupModules = map (group: ./groups + "/${group}.nix") requestedGroups;
            profileModules = if descriptor.hardwareProfile == "uefi-zfs"
              then [ ./profiles/uefi-zfs.nix ]
              else [ ];
        in assert validNodeName name;
           assert builtins.elem descriptor.role [ "master" "slave" ];
           assert builtins.all (group: builtins.elem group groupNames) requestedGroups;
           assert descriptor.system == system;
           nixpkgs.lib.nixosSystem {
             inherit system;
             modules = [ ./configuration.nix ] ++ profileModules ++ [ {
               services.hanix.role = descriptor.role;
               services.hanix.controller.enable = descriptor.role == "master";
               hanix.admin.publicKey = null;
               environment.etc."hanix/manifest.json".text = builtins.toJSON hanixManifest;
             } ] ++ groupModules ++ descriptor.configuration;
           };
    in {
      nixosConfigurations = builtins.listToAttrs (map (name: {
        inherit name;
        value = nodeConfiguration name;
      }) nodeNames);
      inherit hanixManifest;
      checks.${system}.template-evaluates = pkgs.runCommand "template-evaluates" {} ''
        test -e ${./configuration.nix}
        touch $out
      '';
    };
}
