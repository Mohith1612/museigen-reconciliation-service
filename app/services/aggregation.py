"""Fold grounded per-record issues into one entity-level profile.

Aggregation strategy (see DECISIONS.md): an entity has an unresolved issue if
*any* of its records carries a grounded, confirmed issue. This is deliberately
conservative for a supervision use case - a single credible open concern should
surface at the entity level rather than be averaged away. Every surfaced issue
keeps its own provenance, so a reader can see exactly which record raised it.
"""

from app.clients.llm import LLMClient
from app.domain.models import EntityProfile, IssueEvidence, Provenance
from app.services.grounding import ground
from app.services.reconciliation import ReconciledEntity


def build_profiles(
    entities: list[ReconciledEntity], client: LLMClient
) -> list[EntityProfile]:
    return [build_profile(entity, client) for entity in entities]


def build_profile(entity: ReconciledEntity, client: LLMClient) -> EntityProfile:
    issues = _grounded_issues(entity, client)
    return EntityProfile(
        entity_id=entity.entity_id,
        name=entity.name,
        status=entity.status,
        has_unresolved_issue=bool(issues),
        issues=issues,
        possible_duplicates=entity.possible_duplicates,
        record_ids=[record.record_id for record in entity.records],
    )


def _grounded_issues(entity: ReconciledEntity, client: LLMClient) -> list[IssueEvidence]:
    issues: list[IssueEvidence] = []
    for record in entity.records:
        response = client.extract_unresolved_issue(record.note)
        evidence = ground(record.note, response)
        if evidence is not None:
            issues.append(
                IssueEvidence(evidence=evidence, provenance=Provenance.from_record(record))
            )
    return issues
