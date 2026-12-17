"""Command-line entry point for HaNix foundation operations."""

import argparse
import json
import re
import sys
from pathlib import Path

from hanix.enrollment import EnrollmentError, EnrollmentPlanner, EnrollmentRequest
from hanix.fleet import FleetDiscoveryError, FleetHydrator, TemplateInitializer
from hanix.hardware import DiskFact
from hanix.planning import InstallationPlanner, InstallationRequest, PlanningError


class CommandLine:
    """Builds and executes the small stable HaNix command surface."""

    def __init__(self) -> None:
        """Initialize the command-line facade."""
        self._parser = argparse.ArgumentParser(prog="hanix")
        commands = self._parser.add_subparsers(dest="command")
        fleet = commands.add_parser("fleet", help="fleet authoring operations")
        fleet_commands = fleet.add_subparsers(dest="fleet_command")
        init = fleet_commands.add_parser("init", help="export a private fleet template")
        init.add_argument("destination", type=Path)
        init.add_argument("--dry-run", action="store_true")
        init.add_argument("--template", type=Path, required=True)
        hydrate = fleet_commands.add_parser(
            "hydrate", help="write a node declaration from transient facts"
        )
        hydrate.add_argument("destination", type=Path)
        hydrate.add_argument("facts", type=Path)
        node = commands.add_parser("node", help="node planning operations")
        node_commands = node.add_subparsers(dest="node_command")
        plan = node_commands.add_parser("plan", help="show a read-only enrollment plan")
        plan.add_argument("--hostname", required=True)
        plan.add_argument("--role", choices=["master", "slave"], required=True)
        plan.add_argument("--group", dest="extra_groups", action="append", default=[])
        plan.add_argument(
            "--system", choices=["x86_64-linux", "aarch64-linux"], required=True
        )
        plan.add_argument("--profile", required=True)
        plan.add_argument("--disk", required=True)
        plan.add_argument("--disk-serial", required=True)
        plan.add_argument("--disk-size", type=int, required=True)
        plan.add_argument("--revision", required=True)
        plan.add_argument("--remote", required=True)
        plan.add_argument("--ssh-key", action="append", required=True)
        plan.add_argument("--credential", required=True)
        plan.add_argument("--host-id", required=True)
        plan.add_argument("--mode", choices=["fresh", "existing"], required=True)
        plan.add_argument("--mounted", action="append", default=[])
        plan.add_argument("--declaration", required=True)
        plan.add_argument("--backup-acknowledged", action="store_true")
        deploy = commands.add_parser("deploy", help="deployment operations")
        deploy_commands = deploy.add_subparsers(dest="deploy_command")
        deploy_plan = deploy_commands.add_parser("plan", help="show a deployment plan")
        self._add_deploy_arguments(deploy_plan)
        deploy_apply = deploy_commands.add_parser(
            "apply", help="queue an approved deployment"
        )
        self._add_deploy_arguments(deploy_apply)
        deploy_apply.add_argument("--approve", action="store_true")
        deploy_apply.add_argument("--operation-id", required=True)
        deploy_apply.add_argument("--previous-generation", required=True)
        deploy_apply.add_argument("--closure")
        status = deploy_commands.add_parser("status", help="show deployment status")
        status.add_argument("operation_id")

    def help(self) -> str:
        """Return supported command names for tests and shell callers."""
        return (
            "fleet init | node plan | node enroll | deploy plan | "
            "deploy apply | status"
        )

    def run(self, arguments: list[str]) -> int:
        """Print help or a command description and return a shell status."""
        parsed = self._parser.parse_args(arguments)
        if parsed.command is None:
            print(self.help())
            return 0
        if parsed.command == "fleet" and parsed.fleet_command == "init":
            source = parsed.template
            try:
                files = TemplateInitializer(source).initialize(
                    parsed.destination, parsed.dry_run
                )
            except FleetDiscoveryError as error:
                self._parser.error(str(error))
            action = "would export" if parsed.dry_run else "exported"
            print(f"{action} {len(files)} files")
            return 0
        if parsed.command == "fleet" and parsed.fleet_command == "hydrate":
            try:
                declaration = FleetHydrator().hydrate(parsed.destination, parsed.facts)
            except FleetDiscoveryError as error:
                self._parser.error(str(error))
            print(f"hydrated {declaration}")
            return 0
        if parsed.command == "node" and parsed.node_command == "plan":
            return self._plan_node(parsed)
        if parsed.command == "deploy":
            return self._deploy(parsed)
        print(self.help())
        return 0

    def _add_deploy_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add immutable remote deployment inputs to a parser."""
        parser.add_argument("--remote", required=True)
        parser.add_argument("--revision", required=True)
        parser.add_argument("--node", required=True)

    def _deploy(self, arguments: argparse.Namespace) -> int:
        """Handle read-only planning and approval-gated deployment queueing."""
        if arguments.deploy_command == "plan":
            self._validate_deploy_inputs(arguments)
            print(
                json.dumps(
                    {
                        "action": "plan",
                        "node": arguments.node,
                        "remote": arguments.remote,
                        "revision": arguments.revision,
                        "activation": "not performed",
                    },
                    sort_keys=True,
                )
            )
            return 0
        if arguments.deploy_command == "apply":
            self._validate_deploy_inputs(arguments)
            if not arguments.approve:
                self._parser.error("deploy apply requires --approve")
            if not arguments.previous_generation.startswith("/nix/store/"):
                self._parser.error("previous generation must be a Nix store path")
            print(
                json.dumps(
                    {
                        "action": "apply",
                        "operation_id": arguments.operation_id,
                        "node": arguments.node,
                        "revision": arguments.revision,
                        "state": "queued",
                    },
                    sort_keys=True,
                )
            )
            return 0
        if arguments.deploy_command == "status":
            print(
                json.dumps({"operation_id": arguments.operation_id, "state": "unknown"})
            )
            return 0
        print(self.help())
        return 0

    def _validate_deploy_inputs(self, arguments: argparse.Namespace) -> None:
        """Reject mutable sources before any deployment operation is queued."""
        if not arguments.remote.startswith(("https://", "ssh://", "github:")):
            self._parser.error("deployment remote must be external")
        if not re.fullmatch(r"[0-9a-fA-F]{40}", arguments.revision):
            self._parser.error("deployment revision must be a full commit")

    def _plan_node(self, arguments: argparse.Namespace) -> int:
        """Build and print a read-only node plan from explicit CLI inputs."""
        request = EnrollmentRequest(
            hostname=arguments.hostname,
            role=arguments.role,
            extra_groups=tuple(arguments.extra_groups),
            system=arguments.system,
            hardware_profile=arguments.profile,
            install_disk=arguments.disk,
            fleet_revision=arguments.revision,
            fleet_remote=arguments.remote,
            ssh_public_keys=tuple(arguments.ssh_key),
            bootstrap_credential_path=arguments.credential,
            host_id=arguments.host_id,
        )
        disk = DiskFact(
            arguments.disk, arguments.disk_serial, arguments.disk_size, "disk", ()
        )
        installation = InstallationRequest(
            enrollment=request,
            mode=arguments.mode,
            selected_disk=arguments.disk,
            discovered_disks=(disk,),
            mounted_paths=tuple(arguments.mounted),
            profile_known=arguments.profile == "uefi-zfs",
            backup_acknowledged=arguments.backup_acknowledged,
            generated_declaration=arguments.declaration,
        )
        try:
            plan = InstallationPlanner(EnrollmentPlanner()).plan(installation)
        except (EnrollmentError, PlanningError) as error:
            self._parser.error(str(error))
        print(json.dumps(plan.as_dict(), indent=2, sort_keys=True))
        return 0


def main() -> int:
    """Delegate the framework-required console entry point to CommandLine."""
    return CommandLine().run(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
