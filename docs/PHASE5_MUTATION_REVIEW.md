# Review of Phase 4 survivors

Original records and scores remain unchanged: 48 killed, 2 survived, 0 invalid
out of 50 advanced mutations. The cumulative historical figure remains 95/97.

## confirm_token

Record: `phase4-harbor-42/candidates/candidate-01/mutation/`;
`output-order-confirm_token-L1038-622dac912d`.

The operator reverses `range(attempts)`. The index is unused: both versions
execute the same body at most `attempts` times, consume entered lines in the
same order, stop on success and propagate Abort. This is a potentially equivalent
mutation under the specified public contract, consistent with its original
structural hint. Extra assertions about an internal loop variable would not
improve public-behavior coverage. No tests or evidence were changed.

## PrefixGroup

Record: `phase4-harbor-42/candidates/candidate-04/mutation/`;
`output-order-PrefixGroup-L3843-dbdb1d1d05`.

Reversing command enumeration changes only the construction order of the
candidate list. A unique match remains the same command; ambiguity names are
explicitly sorted before reporting; no matches still returns None. Exact lookup
is performed before this loop. For the ordinary public contract and pure command
lookups, this appears potentially equivalent. Side-effectful user overrides
could distinguish lookup order, but that order is not promised by this task.
The historical record correctly remains `survived` (without a structural
equivalence hint). This later review is separate, not an edit to that record.

## Consequences

No surviving mutant is removed from a denominator. There is no justified missing
public-behavior assertion for either mutant. PrefixGroup is excluded from the
Phase 5 final selection because of documented AliasedGroup overlap, independently
of mutation score. Single-site syntactic mutation is useful but can generate
equivalent changes; observed kills are not proof of complete test adequacy.
