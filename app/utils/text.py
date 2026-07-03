"""Small deterministic text helpers used by reconciliation and grounding."""

import re

# Common corporate suffixes dropped when comparing entity names. We only use this
# to *flag* likely duplicates, never to merge, so a short list is enough.
_CORP_SUFFIXES = {
    "pvt",
    "ltd",
    "limited",
    "inc",
    "llc",
    "co",
    "corp",
    "plc",
    "gmbh",
}


def normalize_entity_name(name: str) -> str:
    """Lowercase, split into word tokens, and drop corporate suffixes.

    'Vega Components' and 'Vega Components Pvt Ltd' both normalise to
    'vega components', which is how we notice they might be the same company.
    """

    tokens = re.findall(r"[a-z0-9]+", name.lower())
    return " ".join(t for t in tokens if t not in _CORP_SUFFIXES)
