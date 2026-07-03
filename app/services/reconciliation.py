"""Reconcile many records about one entity into a single structured view.

Reconciliation rule (see DECISIONS.md): the most authoritative source wins, and
the most recent observation breaks ties. Concretely we rank a group of records by
``(source_tier ascending, observed_at descending)`` and let the top record decide
each structured field, keeping provenance so the choice is explainable.

Only structured fields (name, status) are reconciled here. The grounded
"unresolved issue" field is derived separately and folded in during aggregation.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass, field

from app.domain.models import Provenance, ReconciledField, Record, RecordStatus
from app.utils.text import normalize_entity_name

logger = logging.getLogger(__name__)


@dataclass
class ReconciledEntity:
    """Structured reconciliation for one entity, before the issue field is added.

    Keeps the (deduped, ranked) records so grounding can run over their notes.
    """

    entity_id: str
    name: ReconciledField[str]
    status: ReconciledField[RecordStatus]
    records: list[Record]
    possible_duplicates: list[str] = field(default_factory=list)


def reconcile_entities(records: list[Record]) -> list[ReconciledEntity]:
    """Group records by entity_id and reconcile each group."""

    groups = _group_by_entity(records)
    entities = [_reconcile_one(entity_id, recs) for entity_id, recs in groups.items()]
    _attach_possible_duplicates(entities)
    return sorted(entities, key=lambda e: e.entity_id)


def _group_by_entity(records: list[Record]) -> dict[str, list[Record]]:
    groups: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        groups[record.entity_id].append(record)
    return groups


def _reconcile_one(entity_id: str, records: list[Record]) -> ReconciledEntity:
    ranked = _rank(_dedupe(records))
    return ReconciledEntity(
        entity_id=entity_id,
        name=_reconcile_name(ranked),
        status=_reconcile_status(ranked),
        records=ranked,
    )


def _rank(records: list[Record]) -> list[Record]:
    """Order records so the most authoritative, then most recent, comes first."""

    return sorted(records, key=lambda r: (r.source_tier, -r.observed_at.timestamp()))


def _dedupe(records: list[Record]) -> list[Record]:
    """Collapse identical observations (same source, time, status, note).

    Records can legitimately repeat (e.g. R-005/R-012). We keep one representative
    per identical observation, chosen deterministically by lowest record_id.
    """

    kept: dict[tuple, Record] = {}
    for record in sorted(records, key=lambda r: r.record_id):
        key = (record.source_id, record.observed_at, record.status, record.note)
        if key in kept:
            logger.info(
                "collapsing duplicate observation %s (same as %s)",
                record.record_id,
                kept[key].record_id,
            )
            continue
        kept[key] = record
    return list(kept.values())


def _reconcile_status(ranked: list[Record]) -> ReconciledField[RecordStatus]:
    top = ranked[0]
    return ReconciledField[RecordStatus](value=top.status, provenance=_provenance(top))


def _reconcile_name(ranked: list[Record]) -> ReconciledField[str]:
    # Prefer the highest-ranked record that actually carries a name.
    chosen = next((r for r in ranked if r.entity_name), ranked[0])
    return ReconciledField[str](value=chosen.entity_name, provenance=_provenance(chosen))


def _attach_possible_duplicates(entities: list[ReconciledEntity]) -> None:
    """Flag distinct entity_ids whose names normalise to the same string."""

    by_name: dict[str, list[str]] = defaultdict(list)
    for entity in entities:
        norm = normalize_entity_name(entity.name.value)
        if norm:
            by_name[norm].append(entity.entity_id)

    for entity in entities:
        norm = normalize_entity_name(entity.name.value)
        entity.possible_duplicates = sorted(
            eid for eid in by_name.get(norm, []) if eid != entity.entity_id
        )


def _provenance(record: Record) -> Provenance:
    return Provenance(
        record_id=record.record_id,
        source_id=record.source_id,
        source_tier=record.source_tier,
        observed_at=record.observed_at,
    )
