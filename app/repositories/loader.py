"""Load records and mock model responses from disk into memory.

The dataset is deliberately messy, so the one rule that matters here: a bad
record is reported and skipped, never fatal. Everything downstream works off the
valid records only.
"""

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from app.domain.models import LLMResponse, Record

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MalformedRecord:
    """A record that failed validation, kept so we can report what we dropped."""

    record_id: str | None
    raw: dict
    error: str


@dataclass
class LoadedData:
    records: list[Record]
    llm_responses: dict[str, LLMResponse]
    malformed: list[MalformedRecord] = field(default_factory=list)

    @property
    def records_by_id(self) -> dict[str, Record]:
        return {r.record_id: r for r in self.records}


def load_data(records_path: Path, llm_responses_path: Path) -> LoadedData:
    """Load and validate both files. Malformed records are collected, not raised."""

    records, malformed = _load_records(records_path)
    llm_responses = _load_llm_responses(llm_responses_path)
    logger.info(
        "loaded %d records (%d malformed), %d model responses",
        len(records),
        len(malformed),
        len(llm_responses),
    )
    return LoadedData(records=records, llm_responses=llm_responses, malformed=malformed)


def _load_records(path: Path) -> tuple[list[Record], list[MalformedRecord]]:
    payload = _read_json(path)
    records: list[Record] = []
    malformed: list[MalformedRecord] = []
    for raw in payload.get("records", []):
        try:
            records.append(Record.model_validate(raw))
        except ValidationError as exc:
            record_id = raw.get("record_id") if isinstance(raw, dict) else None
            reason = _failed_fields(exc)
            malformed.append(MalformedRecord(record_id=record_id, raw=raw, error=reason))
            logger.warning("skipping malformed record %s: invalid %s", record_id, reason)
    return records, malformed


def _load_llm_responses(path: Path) -> dict[str, LLMResponse]:
    payload = _read_json(path)
    responses: dict[str, LLMResponse] = {}
    for record_id, raw in payload.get("responses", {}).items():
        try:
            responses[record_id] = LLMResponse.model_validate(raw)
        except ValidationError as exc:
            logger.warning("skipping malformed model response %s: %s", record_id, exc)
    return responses


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _failed_fields(exc: ValidationError) -> str:
    """Turn a ValidationError into a short list of the fields that failed."""

    fields = [
        str(err["loc"][0]) if err.get("loc") else err.get("type", "error")
        for err in exc.errors()
    ]
    return ", ".join(dict.fromkeys(fields))  # dedupe, preserve order
