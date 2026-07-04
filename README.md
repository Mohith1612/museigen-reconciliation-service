# Museigen Reconciliation Service

A small backend that takes a pile of messy, sometimes conflicting records and turns
them into one reconciled profile per entity. It also derives an "unresolved issue"
flag for each entity from a mock model, but only trusts that flag once it has been
checked against the actual note.

## Requirements

- [uv](https://docs.astral.sh/uv/) (handles Python and dependencies)
- Python 3.13 (uv fetches this for you)

## Run

```bash
uv sync
uv run uvicorn app.main:app --reload
```

The service comes up on http://127.0.0.1:8000 and loads everything under `data/`
once at startup. Interactive docs are at http://127.0.0.1:8000/docs.

## Endpoints

```bash
# All reconciled entities (id, name, current status, unresolved flag)
curl http://127.0.0.1:8000/entities

# Only the entities that actually have an unresolved issue
curl 'http://127.0.0.1:8000/entities?unresolved=true'

# Full profile for one entity, with provenance for each reconciled value
curl http://127.0.0.1:8000/entities/E1
```

`GET /entities/{id}` gives you the reconciled `name` and `status`, each tagged with
the `provenance` (which record and source it came from), any confirmed `issues`
with their own provenance, `possible_duplicates`, and the `record_ids` that fed the
profile. Unknown ids return `404`.

## Tests

```bash
uv run pytest
```

## Layout

```
app/
  api/           # FastAPI routes, dependencies, response schemas
  clients/       # LLMClient protocol + mock implementation
  domain/        # Pydantic models (Record, EntityProfile, Provenance, ...)
  repositories/  # JSON loading + in-memory store
  services/      # reconciliation, grounding, aggregation
  utils/         # small text helpers
data/            # records.json, mock_llm_responses.json
tests/
```

See `DECISIONS.md` for the thinking behind the main choices.
