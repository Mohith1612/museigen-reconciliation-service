import json

from app.repositories.loader import load_data

GOOD = {
    "record_id": "R-1",
    "entity_id": "E1",
    "entity_name": "Acme",
    "source_id": "S-1",
    "source_tier": 1,
    "observed_at": "2026-05-02T09:00:00Z",
    "status": "active",
    "note": "ok",
}
# Same shape as the intentionally broken R-010 in the dataset.
MALFORMED = {
    "record_id": "R-2",
    "entity_id": None,
    "entity_name": "",
    "source_id": "S-???",
    "source_tier": "two",
    "observed_at": "not-a-date",
    "status": "ACTIVE ",
    "note": None,
}


def _write(tmp_path, records, responses):
    records_path = tmp_path / "records.json"
    responses_path = tmp_path / "responses.json"
    records_path.write_text(json.dumps({"records": records}))
    responses_path.write_text(json.dumps({"responses": responses}))
    return records_path, responses_path


def test_malformed_record_is_collected_not_fatal(tmp_path):
    records_path, responses_path = _write(
        tmp_path,
        [GOOD, MALFORMED],
        {"R-1": {"unresolved_issue": False, "evidence": None}},
    )

    data = load_data(records_path, responses_path)

    assert [r.record_id for r in data.records] == ["R-1"]
    assert len(data.malformed) == 1
    assert data.malformed[0].record_id == "R-2"
    # The reason names the fields that failed, which is what we log.
    assert "entity_id" in data.malformed[0].error
