"""Executable node-agent heartbeat loop."""

import argparse
import json
import socket
import subprocess
import time

from hanix.agent import NodeHeartbeat, NodeRegistration
from hanix.etcd import EtcdClient, EtcdEndpoint


class AgentDaemon:
    """Register one node and renew its lease until systemd stops the process."""

    def __init__(self, arguments: argparse.Namespace) -> None:
        """Build the etcd client and immutable node registration."""
        endpoints = tuple(EtcdEndpoint(item, 2379) for item in arguments.endpoint)
        self._client = EtcdClient(endpoints)
        self._heartbeat = NodeHeartbeat(
            self._client,
            NodeRegistration(
                arguments.node_id,
                arguments.hostname,
                arguments.role,
                tuple(arguments.group),
                arguments.boot_id,
            ),
        )
        self._interval = arguments.interval
        self._node_id = arguments.node_id

    def run(self) -> None:
        """Connect, register, and renew the lease in a bounded loop."""
        self._client.connect()
        self._session_id = self._heartbeat.register()
        while True:
            self._apply_assignment()
            time.sleep(self._interval)
            self._heartbeat.heartbeat()

    def _apply_assignment(self) -> None:
        """Start the assigned local unit only when its node identity matches."""
        raw = self._client.get("/hanix/v1/assignments/hanix-portal")
        if raw is None:
            return
        assignment = json.loads(raw)
        if assignment.get("node_id") != self._node_id:
            self._stop_assigned_unit(assignment)
            return
        if assignment.get("session_id") != self._session_id:
            self._stop_assigned_unit(assignment)
            return
        subprocess.run(
            [
                "/run/wrappers/bin/sudo",
                "-n",
                "/run/current-system/sw/bin/systemctl",
                "start",
                assignment["unit"],
            ],
            check=True,
            timeout=10,
        )

    def _stop_assigned_unit(self, assignment: dict[str, object]) -> None:
        """Stop a local managed unit when this node lacks current ownership."""
        unit = assignment.get("unit")
        if not isinstance(unit, str) or not unit:
            return
        subprocess.run(
            [
                "/run/wrappers/bin/sudo",
                "-n",
                "/run/current-system/sw/bin/systemctl",
                "stop",
                unit,
            ],
            check=True,
            timeout=10,
        )


def _arguments() -> argparse.Namespace:
    """Parse the declarative node identity and etcd endpoints."""
    parser = argparse.ArgumentParser(prog="hanix-agent")
    parser.add_argument("--node-id", required=True)
    parser.add_argument("--hostname", required=True)
    parser.add_argument("--role", choices=("master", "slave"), required=True)
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument("--endpoint", action="append", default=["127.0.0.1"])
    parser.add_argument("--boot-id", default=socket.gethostname())
    parser.add_argument("--interval", type=float, default=10.0)
    return parser.parse_args()


def main() -> None:
    """Run the node agent entrypoint."""
    AgentDaemon(_arguments()).run()
