"""Executable controller leadership loop."""

import argparse
import time

from hanix.etcd import EtcdClient, EtcdEndpoint
from hanix.leader import LeaderElector


class ControllerDaemon:
    """Acquire and renew the controller lease while the node is eligible."""

    def __init__(self, arguments: argparse.Namespace) -> None:
        """Build the etcd client and lease-bound controller identity."""
        self._client = EtcdClient(tuple(EtcdEndpoint(item, 2379) for item in arguments.endpoint))
        self._leader = LeaderElector(self._client, arguments.controller_id, arguments.session_id)
        self._interval = arguments.interval

    def run(self) -> None:
        """Connect and maintain leadership with loss treated as fatal."""
        self._client.connect()
        if not self._leader.acquire():
            raise RuntimeError("controller leadership is already held")
        while True:
            time.sleep(self._interval)
            self._leader.renew()


def _arguments() -> argparse.Namespace:
    """Parse controller identity and etcd endpoint arguments."""
    parser = argparse.ArgumentParser(prog="hanix-controller")
    parser.add_argument("--controller-id", required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--endpoint", action="append", default=["127.0.0.1"])
    parser.add_argument("--interval", type=float, default=10.0)
    return parser.parse_args()


def main() -> None:
    """Run the controller entrypoint."""
    ControllerDaemon(_arguments()).run()
