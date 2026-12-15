# Private HaNix fleet template

Replace the sample nodes with your own declarative descriptors and keep this
repository private. `groups/masters.nix` and `groups/slaves.nix` are examples
of normal NixOS modules; they contain no production hosts, credentials, or
secret values. Store only public keys in `keys/` and use the selected encrypted
secret mechanism for private material.

Managed nodes evaluate immutable remote revisions and do not maintain a fleet
checkout. Create the private repository, review the generated lock file, and
publish revisions through the normal authoring workflow.
