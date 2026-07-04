"""API-facing shapes that differ from the internal domain models.

The list endpoint returns a lean summary; the detail endpoint returns the full
`EntityProfile` (with provenance) directly.
"""

from pydantic import BaseModel

from app.domain.models import EntityProfile, RecordStatus


class EntitySummary(BaseModel):
    entity_id: str
    name: str
    status: RecordStatus
    has_unresolved_issue: bool

    @classmethod
    def from_profile(cls, profile: EntityProfile) -> "EntitySummary":
        return cls(
            entity_id=profile.entity_id,
            name=profile.name.value,
            status=profile.status.value,
            has_unresolved_issue=profile.has_unresolved_issue,
        )
