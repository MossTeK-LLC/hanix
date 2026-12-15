"""Tests for bounded readiness and health semantics."""

from hanix.health import HealthPolicy, ReadinessChecker


class TestReadinessChecker:
    """Verify systemd, TCP failure, and recovery behavior."""

    def test_systemd_is_ready_without_network_probe(self) -> None:
        """Treat systemd state as the readiness source for oneshot helpers."""
        checker = ReadinessChecker(HealthPolicy("systemd"))
        assert checker.check()
        assert checker.healthy()

    def test_tcp_failure_is_not_healthy(self) -> None:
        """Keep an unavailable endpoint unhealthy after bounded failures."""
        checker = ReadinessChecker(HealthPolicy("tcp", failure_threshold=2))
        assert not checker.check(port=1)
        assert not checker.healthy()
        assert not checker.check(port=1)
        assert not checker.healthy()
