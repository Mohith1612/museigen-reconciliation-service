from datetime import datetime, timezone

from app.domain.models import Record, RecordStatus
from app.services.reconciliation import reconcile_entities


def _rec(record_id, entity_id, tier, day, status, name="Acme", source_id=None, note=""):
    return Record(
        record_id=record_id,
        entity_id=entity_id,
        entity_name=name,
        source_id=source_id or f"S-{record_id}",
        source_tier=tier,
        observed_at=datetime(2026, day // 100, day % 100, tzinfo=timezone.utc),
        status=status,
        note=note,
    )


def test_more_authoritative_source_wins_over_more_recent():
    records = [
        _rec("R1", "E1", 1, 502, RecordStatus.ACTIVE),
        _rec("R2", "E1", 3, 610, RecordStatus.FLAGGED),
    ]
    [entity] = reconcile_entities(records)
    assert entity.status.value is RecordStatus.ACTIVE
    assert entity.status.provenance.record_id == "R1"


def test_recency_breaks_ties_within_the_same_tier():
    records = [
        _rec("R1", "E1", 1, 101, RecordStatus.ACTIVE),
        _rec("R2", "E1", 1, 601, RecordStatus.DORMANT),
    ]
    [entity] = reconcile_entities(records)
    assert entity.status.value is RecordStatus.DORMANT
    assert entity.status.provenance.record_id == "R2"


def test_identical_observations_collapse_to_one():
    records = [
        _rec("R1", "E1", 1, 520, RecordStatus.ACTIVE, source_id="S-OFF", note="Passed."),
        _rec("R2", "E1", 1, 520, RecordStatus.ACTIVE, source_id="S-OFF", note="Passed."),
    ]
    [entity] = reconcile_entities(records)
    assert [r.record_id for r in entity.records] == ["R1"]


def test_similar_names_are_flagged_as_duplicates_but_not_merged():
    records = [
        _rec("R1", "E2", 1, 415, RecordStatus.ACTIVE, name="Vega Components"),
        _rec("R2", "E2b", 2, 601, RecordStatus.ACTIVE, name="Vega Components Pvt Ltd"),
    ]
    entities = {e.entity_id: e for e in reconcile_entities(records)}
    assert set(entities) == {"E2", "E2b"}
    assert entities["E2"].possible_duplicates == ["E2b"]
    assert entities["E2b"].possible_duplicates == ["E2"]
