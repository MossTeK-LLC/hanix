"""Executable node-agent heartbeat loop."""

import argparse
import socket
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

    def run(self) -> None:
        """Connect, register, and renew the lease in a bounded loop."""
        self._client.connect()
        self._heartbeat.register()
        while True:
            time.sleep(self._interval)
            self._heartbeat.heartbeat()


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
