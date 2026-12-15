"""Tests for the versioned etcd record contract."""

import pytest

from hanix.schema import RuntimeRecord, SchemaCatalog, SchemaError


class TestSchemaCatalog:
    """Verify round-trip records and rejection of unsafe data."""

    def test_round_trip_preserves_record(self) -> None:
        """Serialize and decode a canonical desired revision."""
        record = SchemaCatalog().record("revision", "fleet", {"revision": "a" * 40})
        assert RuntimeRecord.deserialize(record.serialize()) == record

    def test_rejects_secrets_and_unknown_kinds(self) -> None:
        """Reject secret fields and unrecognized namespaces."""
        with pytest.raises(SchemaError):
            SchemaCatalog().record("revision", "fleet", {"token": "hidden"}).validate()
        with pytest.raises(SchemaError):
            SchemaCatalog().record("unknown", "x", {})
