# Add ListFormatter

Implement a new opt-in help-layout feature in src/click/formatting.py.
Public API: `click.ListFormatter and click.formatting.ListFormatter`. Interface: `ListFormatter(HelpFormatter); write_items(items, *, marker="*", numbered=False, start=1) -> None`.

## Behavioral contract

- Add an opt-in HelpFormatter subclass with write_items. Consume string items once; preserve order and the current formatter indentation.
- Use marker plus one space, or decimal index plus ". " when numbered. Numbering starts at start and advances for every item. Continuation lines align after the visible prefix.
- Wrap each item with existing Click wrap_text semantics and the formatter width. Preserve ANSI sequences and measure prefix width without ANSI codes. Empty items emit only the indented marker with a newline (no trailing separator space).
- Before consuming items, require a nonempty string marker without CR or LF (ValueError), an integer start excluding bool (ValueError), and space for at least one content character after the first prefix (ValueError). Recheck width for subsequent numbered prefixes. Non-string items raise TypeError.
- Append to the existing buffer and leave current_indent unchanged. Inherited HelpFormatter behavior remains available.

## Existing functionality and scope

HelpFormatter.write_dl formats two-column definitions; write_text wraps prose. wrap_text already supplies ANSI-aware wrapping. The new API adds list enumeration and hanging indentation, delegating wrapping rather than reimplementing it.

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
