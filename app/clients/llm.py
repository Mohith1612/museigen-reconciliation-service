"""The model step, behind a swappable interface.

The conceptual model exposes one method that takes a note and returns whether it
describes an unresolved issue, with supporting evidence:

    extract_unresolved_issue(note_text) -> {"unresolved_issue": bool, "evidence": str | None}

There is no real model in this exercise, so `MockLLMClient` serves precomputed
answers instead. Because the answers are keyed by record_id but the interface
takes note text, the mock builds a note -> response index at construction time.
A real client (calling an actual model with `note_text`) implements the same
`LLMClient` protocol and drops in with no other changes.
"""

import logging
from collections.abc import Iterable, Mapping
from typing import Protocol

from app.domain.models import LLMResponse, Record

logger = logging.getLogger(__name__)


class LLMClient(Protocol):
    def extract_unresolved_issue(self, note_text: str) -> LLMResponse: ...


class MockLLMClient:
    """Replays precomputed model responses, looked up by note text."""

    def __init__(self, responses_by_note: Mapping[str, LLMResponse]):
        self._by_note = dict(responses_by_note)

    @classmethod
    def from_records(
        cls,
        records: Iterable[Record],
        responses_by_id: Mapping[str, LLMResponse],
    ) -> "MockLLMClient":
        """Join records to their precomputed responses to key by note text."""

        by_note: dict[str, LLMResponse] = {}
        for record in records:
            response = responses_by_id.get(record.record_id)
            if response is not None:
                by_note[record.note] = response
        return cls(by_note)

    def extract_unresolved_issue(self, note_text: str) -> LLMResponse:
        response = self._by_note.get(note_text)
        if response is None:
            # No precomputed answer (e.g. the malformed record). Treat as no issue
            # rather than inventing one; grounding only ever confirms, never fabricates.
            logger.debug("no precomputed model response for note; defaulting to no issue")
            return LLMResponse(unresolved_issue=False, evidence=None)
        return response
