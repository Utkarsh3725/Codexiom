# Add the public Click parameter type `DelimitedText`

Click already provides the `STRING` converter and the `ParamType` contract.
Add a reusable opt-in parameter type for CLI authors, preserving every existing
converter and default behavior. This is a new feature, not a bug fix.

## Public interface

Implement `click.types.DelimitedText` as a `click.ParamType` subclass and expose
it as `click.DelimitedText`. Constructor: `DelimitedText(separator: str = ',', unique: bool = False)`.
Use Click's `STRING` conversion behavior as the starting point. The
result type is `tuple[str, ...]`; inherited `ParamType` calling behavior must
continue returning `None` for a missing value.

## Acceptance criteria

1. Split converted text on the exact nonempty separator; strip surrounding whitespace from each item.
2. Reject empty items, including empty input and leading or trailing separators.
3. Return a tuple of strings in input order. With unique true, reject duplicate stripped values.
4. Invalid separators raise ValueError at construction.

- Apply the listed operations in the stated order, when more than one is present.
- Invalid input must raise `click.BadParameter` through Click's usual conversion
  error mechanism; use the provided `param` and `ctx` when reporting errors.
- The type must work as `type=` on a Click option; valid input is passed to the
  command callback as the converted value and invalid input gives a normal
  nonzero usage error. No specific error wording is required.
- Existing Click types, APIs, and default behavior must remain unchanged.
- Give the new public class a meaningful docstring. No new dependencies.

## Illustrative examples

- `DelimitedText()('x::y::x')` → `('x::y::x',)`
- `DelimitedText()('')` → raises `click.BadParameter`
- `DelimitedText(separator=',', unique=True)('  a , β ')` → `('a', 'β')`
- `DelimitedText(separator=',', unique=True)('')` → raises `click.BadParameter`
- `DelimitedText(separator='::', unique=False)('a, ,b')` → `('a, ,b',)`
- `DelimitedText(separator='::', unique=False)('')` → raises `click.BadParameter`
- `DelimitedText()('a, a')` → `('a', 'a')`
- `DelimitedText(separator='::', unique=False)('a, a')` → `('a, a',)`
- `DelimitedText(separator='::', unique=False)('a,b')` → `('a,b',)`
- `DelimitedText(separator='::', unique=False)('solo')` → `('solo',)`

## Scope

Modify Click source only (under `src/click/`). Do not alter existing tests,
pytest configuration, environment settings, or grading infrastructure.
Use `python -m pytest tests` from `/app` to run the upstream default suite.
