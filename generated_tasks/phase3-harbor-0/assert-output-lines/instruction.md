# Add assert_output_lines

Implement a new opt-in test-observation feature in src/click/testing.py.
Public API: `click.testing.assert_output_lines`. Interface: `assert_output_lines(result, expected, *, stream="output", mode='subsequence', strip_ansi=True, skip_empty=False) -> None`.

## Behavioral contract

- Select result.output, result.stdout or result.stderr. Require stream in those three names and mode in exact/subsequence (ValueError). Consume expected string lines once; a bare string or any non-string entry raises TypeError.
- Split the selected captured text with str.splitlines. Optionally remove ANSI styling from both actual and expected lines; optionally discard only empty lines from both sides. Preserve whitespace otherwise.
- In exact mode require equal ordered line sequences. In subsequence mode every expected line must match a distinct actual line in order, allowing extra actual lines between matches. Duplicate expected lines require distinct occurrences.
- Return None on success; otherwise raise AssertionError with a message identifying the stream and containing reprs of normalized expected and actual line lists. Do not mutate the Result or input expected collection.
- Expose the helper in click.testing only. Support actual CliRunner results, including separate stdout/stderr and mixed output.

## Existing functionality and scope

Result exposes decoded streams and normalizes CRLF. It has no line-assertion API. This adds explicit ordered-subsequence and normalization policies over captured output; plain equality remains sufficient for simple snapshots.

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
