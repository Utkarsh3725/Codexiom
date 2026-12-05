# Add echo_records

Implement a new opt-in stream-output feature in src/click/utils.py.
Public API: `click.echo_records and click.utils.echo_records`. Interface: `echo_records(records, *, prefix="", numbered=False, start=1, skip_empty=False, file=None, err=False, color=None) -> int`.

## Behavioral contract

- Consume an iterable of string records once, in order. Each record is one output unit, even if it contains embedded newlines. Non-string records raise TypeError when encountered.
- Prefix each emitted record with prefix, then (when numbered) its decimal index followed by ": ". Append one newline using echo and preserve its file, err and color behavior.
- With skip_empty=True, skip only the empty string; skipped records do not advance numbering. Return the number of emitted records, including when numbering is disabled.
- Validate prefix as str (TypeError) and start as an integer excluding bool (ValueError) before consuming records. Negative and zero starts are valid. Partial output before an invalid record is retained.

## Existing functionality and scope

echo emits one object; echo_via_pager streams through a pager. Neither provides record numbering, filtering and an emitted-record count. This is a convenience composition, not a replacement for echo.

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
