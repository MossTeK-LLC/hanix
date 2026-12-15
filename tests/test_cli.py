"""Tests for the HaNix command-line foundation."""

import pytest

from hanix.cli import CommandLine


class TestCommandLine:
    """Checks the initial stable CLI surface."""

    def test_help_lists_stable_commands(self) -> None:
        """Ensures every documented command family is exposed."""
        output = CommandLine().help()
        assert "fleet init" in output
        assert "deploy apply" in output
        assert "status" in output

    def test_deploy_plan_is_read_only(self, capsys) -> None:
        """Print a pinned plan without activating a system."""
        result = CommandLine().run(
            [
                "deploy",
                "plan",
                "--remote",
                "https://example/fleet.git",
                "--revision",
                "a" * 40,
                "--node",
                "node-a",
            ]
        )
        assert result == 0
        assert '"activation": "not performed"' in capsys.readouterr().out

    def test_deploy_apply_requires_approval(self) -> None:
        """Require explicit approval before queueing deployment work."""
        with pytest.raises(SystemExit):
            CommandLine().run(
                [
                    "deploy",
                    "apply",
                    "--remote",
                    "https://example/fleet.git",
                    "--revision",
                    "a" * 40,
                    "--node",
                    "node-a",
                    "--operation-id",
                    "op-1",
                    "--previous-generation",
                    "/nix/store/old",
                ]
            )
