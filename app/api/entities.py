"""Entity read endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_store
from app.api.schemas import EntitySummary
from app.domain.models import EntityProfile
from app.repositories.store import EntityStore

router = APIRouter(prefix="/entities", tags=["entities"])


@router.get("", response_model=list[EntitySummary])
def list_entities(
    unresolved: bool = Query(False, description="Only entities with an unresolved issue"),
    store: EntityStore = Depends(get_store),
) -> list[EntitySummary]:
    profiles = store.list(unresolved_only=unresolved)
    return [EntitySummary.from_profile(p) for p in profiles]


@router.get("/{entity_id}", response_model=EntityProfile)
def get_entity(
    entity_id: str,
    store: EntityStore = Depends(get_store),
) -> EntityProfile:
    profile = store.get(entity_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"entity {entity_id!r} not found")
    return profile
