"""Domain models.

These are the only shapes the rest of the service reasons about. `Record` is the
validated form of one raw observation; everything else describes the reconciled
view we build from a group of records.
"""

from datetime import datetime
from enum import StrEnum
from typing import Generic, TypeVar

from pydantic import BaseModel, Field, field_validator


class RecordStatus(StrEnum):
    ACTIVE = "active"
    DORMANT = "dormant"
    FLAGGED = "flagged"
    UNKNOWN = "unknown"


class Record(BaseModel):
    """One observation about an entity, from a source, at a time.

    Validation here is deliberately strict: anything that cannot be trusted to
    group and reconcile (missing entity id, unparseable timestamp, out-of-range
    tier, unknown status) fails and is treated as malformed by the loader rather
    than silently corrupting a profile.
    """

    model_config = {"frozen": True}

    record_id: str = Field(min_length=1)
    entity_id: str = Field(min_length=1)
    entity_name: str = ""
    source_id: str = Field(min_length=1)
    source_tier: int = Field(ge=1, le=3)
    observed_at: datetime
    status: RecordStatus
    note: str = ""

    @field_validator("status", mode="before")
    @classmethod
    def _normalize_status(cls, value: object) -> object:
        # Statuses arrive with stray casing/whitespace (e.g. "ACTIVE ").
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("note", mode="before")
    @classmethod
    def _default_note(cls, value: object) -> str:
        # Notes are free text and are sometimes null or missing.
        return value if isinstance(value, str) else ""


class LLMResponse(BaseModel):
    """The model's raw output for a single note. Trusted only after grounding."""

    unresolved_issue: bool
    evidence: str | None = None


class Provenance(BaseModel):
    """Points at the exact observation a reconciled value came from, and why it won."""

    record_id: str
    source_id: str
    source_tier: int
    observed_at: datetime

    @classmethod
    def from_record(cls, record: Record) -> "Provenance":
        return cls(
            record_id=record.record_id,
            source_id=record.source_id,
            source_tier=record.source_tier,
            observed_at=record.observed_at,
        )


T = TypeVar("T")


class ReconciledField(BaseModel, Generic[T]):
    """A reconciled value paired with the provenance of the record it came from."""

    value: T
    provenance: Provenance


class IssueEvidence(BaseModel):
    """A confirmed unresolved issue: the supporting quote plus where it came from."""

    evidence: str
    provenance: Provenance


class EntityProfile(BaseModel):
    """One reconciled profile per entity, exposed over the API."""

    entity_id: str
    name: ReconciledField[str]
    status: ReconciledField[RecordStatus]
    has_unresolved_issue: bool
    issues: list[IssueEvidence] = Field(default_factory=list)
    possible_duplicates: list[str] = Field(default_factory=list)
    record_ids: list[str] = Field(default_factory=list)
