"""In-memory store of reconciled profiles, built once at startup.

There is no database: `build_store` runs the whole pipeline (load -> reconcile ->
ground -> aggregate) and keeps the resulting profiles in a dict for the lifetime
of the process. Reads are simple lookups over that dict.
"""

from app.clients.llm import MockLLMClient
from app.config import Settings
from app.domain.models import EntityProfile
from app.repositories.loader import load_data
from app.services.aggregation import build_profiles
from app.services.reconciliation import reconcile_entities


class EntityStore:
    def __init__(self, profiles: list[EntityProfile]):
        self._by_id: dict[str, EntityProfile] = {p.entity_id: p for p in profiles}

    def list(self, unresolved_only: bool = False) -> list[EntityProfile]:
        profiles = list(self._by_id.values())
        if unresolved_only:
            profiles = [p for p in profiles if p.has_unresolved_issue]
        return profiles

    def get(self, entity_id: str) -> EntityProfile | None:
        return self._by_id.get(entity_id)


def build_store(settings: Settings) -> EntityStore:
    data = load_data(settings.records_path, settings.llm_responses_path)
    client = MockLLMClient.from_records(data.records, data.llm_responses)
    profiles = build_profiles(reconcile_entities(data.records), client)
    return EntityStore(profiles)
