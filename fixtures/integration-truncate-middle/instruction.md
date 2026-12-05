# Add `truncate_middle` to `click.utils`

The Click repository in `/app` is a Python command-line library. Add a new public
helper function to `src/click/utils.py` that shortens a string by removing its middle.

## Required behavior

Signature:

```python
def truncate_middle(text: str, max_length: int) -> str:
```

1. If `len(text) <= max_length`, return `text` unchanged.
2. Otherwise return a string of **exactly** `max_length` characters that consists of
   a leading part of `text`, the literal three-dot ellipsis `...`, and a trailing part of `text`.
3. The number of kept characters is `max_length - 3`. The leading part gets the extra
   character when that count is odd. For example, with `max_length=8` and
   `text="abcdefghij"` the leading part is `abc` and the trailing part is `ij`,
   giving `abc...ij`.
4. Characters are counted as Python code points (`len(str)`), so non-ASCII text is handled
   the same way as ASCII text.
5. If `max_length < 3`, raise `ValueError` (with any message). This applies even when
   `text` is short enough to be returned unchanged.

Worked examples:

| text           | max_length | result         |
|----------------|-----------:|----------------|
| `"hello"`      | 5          | `"hello"`      |
| `"hello"`      | 10         | `"hello"`      |
| `"abcdef"`     | 4          | `"a..."`       |
| `"abcdef"`     | 3          | `"..."`        |
| `"abcdefghij"` | 8          | `"abc...ij"`   |
| `"abcdefghi"`  | 8          | `"abc...hi"`   |
| `""`           | 0          | raises `ValueError` |

## Constraints

- Add the function to `src/click/utils.py` and give it a docstring.
- Do not change any existing public behavior.
- Do not modify files under `tests/`.
- Do not add dependencies.

Verify your change by running `python -m pytest tests` from `/app`.
