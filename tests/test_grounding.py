from app.domain.models import LLMResponse
from app.services.grounding import ground


def _resp(unresolved, evidence=None):
    return LLMResponse(unresolved_issue=unresolved, evidence=evidence)


def test_confirms_issue_when_evidence_is_present_and_open():
    note = "Local outlet reports a payment dispute with a supplier; not commented."
    assert ground(note, _resp(True, "payment dispute with a supplier")) == (
        "payment dispute with a supplier"
    )


def test_discards_issue_when_evidence_not_in_note():
    note = "Quarterly update received. Nothing further to report."
    assert ground(note, _resp(True, "pending regulatory action")) is None


def test_discards_issue_when_context_reads_as_resolved():
    note = "Site visit completed; all previously raised concerns resolved and closed."
    assert ground(note, _resp(True, "previously raised concerns")) is None


def test_model_negative_is_never_an_issue():
    note = "Outstanding safety violation recorded; corrective action still pending."
    assert ground(note, _resp(False, None)) is None


def test_flagged_without_evidence_is_discarded():
    assert ground("some note text", _resp(True, None)) is None


def test_resolution_cue_respects_word_boundaries():
    # "disclosed" contains "closed" but must not count as a resolution cue.
    note = "The arrangement was disclosed and the dispute is ongoing."
    assert ground(note, _resp(True, "the dispute is ongoing")) == "the dispute is ongoing"
