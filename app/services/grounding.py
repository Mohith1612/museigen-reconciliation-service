"""Ground the model's "unresolved issue" claim against the actual note.

The model is treated as useful but unreliable, so a claim only survives if the
note genuinely supports it. Two deterministic checks, in order:

1. Existence  - the evidence must actually appear in the note. This rejects
   hallucinated evidence (e.g. "pending regulatory action" for a note that says
   "nothing further to report").
2. Resolution - the clause the evidence sits in must not read as resolved. This
   rejects issues the note itself says are closed (e.g. "all previously raised
   concerns resolved and closed").

Kept intentionally simple and deterministic; the trade-offs are in DECISIONS.md.
"""

import logging
import re

from app.domain.models import LLMResponse
from app.utils.text import normalize_text, split_clauses

logger = logging.getLogger(__name__)

# Word-boundary matched so "closed" does not match inside "disclosed".
_RESOLUTION_CUES = re.compile(
    r"\b(resolved|closed|cleared|no longer|no outstanding|nothing further)\b"
)


def ground(note_text: str, response: LLMResponse) -> str | None:
    """Return confirmed evidence if the note supports an open issue, else None."""

    if not response.unresolved_issue:
        return None

    evidence = (response.evidence or "").strip()
    if not evidence:
        logger.info("discarding issue: model flagged unresolved but gave no evidence")
        return None

    if normalize_text(evidence) not in normalize_text(note_text):
        logger.info("discarding issue: evidence %r not found in note", evidence)
        return None

    if _reads_as_resolved(note_text, evidence):
        logger.info("discarding issue: evidence %r appears in a resolved context", evidence)
        return None

    return evidence


def _reads_as_resolved(note_text: str, evidence: str) -> bool:
    """True if the clause containing the evidence carries a resolution cue."""

    evidence_norm = normalize_text(evidence)
    for clause in split_clauses(note_text):
        clause_norm = normalize_text(clause)
        if evidence_norm in clause_norm:
            return bool(_RESOLUTION_CUES.search(clause_norm))
    return False
