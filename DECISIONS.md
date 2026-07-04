# Decisions

## Scope

I kept the core small: load the records, reconcile one profile per entity, ground
the model's "unresolved issue" field, and expose three reads. Data stays in memory
after loading, so there's no database. Everything runs offline against the two JSON
files.

## Reconciliation strategy

Records are grouped by `entity_id`. Within a group I rank the records by
`(source_tier ascending, observed_at descending)` and let the top one decide each
structured field (`name`, `status`). Put plainly: the most authoritative source
wins, and the most recent observation breaks ties.

The reasoning is that tier 1 is defined as the most authoritative, so an official
record should beat unverified news even when the news is newer. That's why E1 stays
`active` (from its tier-1 official record) even though a newer tier-3 report calls
it flagged. The dispute in that report isn't thrown away. It shows up separately as
the unresolved-issue field, with its own provenance, so the reconciled status and
the open concern sit side by side instead of one clobbering the other.

Identical observations (same source, time, status, and note) collapse to a single
representative, keeping the lowest `record_id`. Records can legitimately repeat, and
R-005/R-012 are exactly that.

## Provenance

Every reconciled value carries a `Provenance` (`record_id`, `source_id`,
`source_tier`, `observed_at`). That's enough to see both which record a value came
from and why it won. Confirmed issues keep their own provenance too.

## Entity grouping and duplicate detection

I group strictly by `entity_id`, so `E2` (Vega Components) and `E2b` (Vega
Components Pvt Ltd) stay as separate profiles. Merging different ids just because
the names look alike is the kind of thing that goes wrong quietly, so instead the
service points the likely duplicates out without acting on them. It normalises the
names (lowercase, drop corporate suffixes like "Pvt Ltd") and lists any other
entity with the same normalised name under `possible_duplicates`. A human gets the
hint; nothing gets silently collapsed.

## Grounding approach

I treat the model as useful but unreliable. Before trusting a claim of an unresolved
issue, I run two simple checks against the note:

1. **Existence**: the evidence has to actually appear in the note (compared
   lowercased, with whitespace collapsed). This throws out made-up evidence, like
   R-008's "pending regulatory action" against a note that says "nothing further to
   report".
2. **Resolution**: I split the note into clauses and look at the one the evidence
   sits in. If that clause reads as resolved (`resolved`, `closed`, `cleared`,
   `no outstanding`, `nothing further`, `no longer`, matched on word boundaries), I
   drop the issue. This catches things the note itself says are closed, like R-007's
   "all previously raised concerns resolved and closed".

I went with plain rules rather than anything fuzzy so the behaviour is easy to
explain and easy to test. One thing it deliberately doesn't do: grounding only
confirms or rejects what the model says. When the model misses a real issue (R-013,
an open safety violation it labelled `false`), the service doesn't invent one.
Doing that would mean rebuilding the model instead of supervising it.

## Aggregation

An entity has an unresolved issue if any of its records has a confirmed, grounded
one. That's deliberately cautious: for a supervision use case I'd rather one
credible open concern show up than get averaged away.

## Malformed data

Every record is validated as it loads. If validation fails, I log it and set the
record aside as malformed instead of letting it throw, so a bad record never takes
down the service or corrupts a profile. R-010 (null `entity_id`, tier "two",
"not-a-date") gets dropped this way and simply never becomes an entity.

## Where I used AI tools

I used Claude Code as a pair: scaffolding the incremental commits, drafting
boilerplate for the models and tests, and poking at edge cases. The actual calls
(reconciliation precedence, the grounding rules, reporting duplicates instead of
merging them) were mine, and I reviewed everything that went in.

## What I'd do with more time

- Real entity resolution for the E2/E2b case, with a confidence score and behind a
  flag so it stays opt-in.
- Smarter grounding: token overlap or negation-aware scoring instead of substring
  and cue words, plus a confidence value on each issue.
- Expose load diagnostics (like the malformed count) over an endpoint, and move to
  structured logging.
- Reconcile more fields and expose the full observation history per entity.
