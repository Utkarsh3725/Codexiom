"""Source emitters consume contracts/policies, never behavioral tests."""
from __future__ import annotations
from pathlib import Path
from textwrap import dedent
from .features import FeatureSpec


def records(spec):
    return f'''
def {spec.symbol}(records, *, prefix="", numbered={spec.config['numbered']!r}, start=1,
                   skip_empty=False, file=None, err=False, color=None):
    """Echo string records with optional prefixes and numbering; return their count."""
    if not isinstance(prefix, str):
        raise TypeError("prefix must be a string")
    if not isinstance(start, int) or isinstance(start, bool):
        raise ValueError("start must be an integer")
    count = 0
    for record in records:
        if not isinstance(record, str):
            raise TypeError("records must contain strings")
        if skip_empty and record == "":
            continue
        label = prefix
        if numbered:
            label += str(start + count) + ": "
        echo(label + record, file=file, err=err, color=color)
        count += 1
    return count
'''


def list_format(spec):
    return f'''
class {spec.symbol}(HelpFormatter):
    """Format ordered or marked lists using hanging indentation."""

    def write_items(self, items, *, marker="*", numbered={spec.config['numbered']!r}, start=1):
        if not isinstance(marker, str) or not marker or "\\r" in marker or "\\n" in marker:
            raise ValueError("marker must be nonempty single-line text")
        if not isinstance(start, int) or isinstance(start, bool):
            raise ValueError("start must be an integer")
        def prefix_at(index):
            label = str(index) + "." if numbered else marker
            return " " * self.current_indent + label + " "
        if term_len(prefix_at(start)) >= self.width:
            raise ValueError("width leaves no room for list content")
        for index, item in enumerate(items, start):
            if not isinstance(item, str):
                raise TypeError("items must contain strings")
            prefix = prefix_at(index)
            if term_len(prefix) >= self.width:
                raise ValueError("width leaves no room for list content")
            if item == "":
                self.write(prefix[:-1] + "\\n")
            else:
                self.write(wrap_text(item, self.width, initial_indent=prefix,
                                     subsequent_indent=" " * term_len(prefix)) + "\\n")
'''


def prefix_command(spec):
    return f'''
class {spec.symbol}(Group):
    """Resolve unique visible command prefixes without changing ordinary groups."""

    def __init__(self, *args, min_prefix={spec.config['min_prefix']!r}, **kwargs):
        if not isinstance(min_prefix, int) or isinstance(min_prefix, bool) or min_prefix < 1:
            raise ValueError("min_prefix must be a positive integer")
        self.min_prefix = min_prefix
        super().__init__(*args, **kwargs)

    def get_command(self, ctx, cmd_name):
        exact = super().get_command(ctx, cmd_name)
        if exact is not None:
            return exact
        if len(cmd_name) < self.min_prefix:
            return None
        matches = []
        for name in self.list_commands(ctx):
            command = super().get_command(ctx, name)
            if command is not None and not command.hidden and name.startswith(cmd_name):
                matches.append((name, command))
        if len(matches) == 1:
            return matches[0][1]
        if len(matches) > 1 and not ctx.resilient_parsing:
            raise UsageError("Ambiguous command: " + ", ".join(sorted(name for name, _ in matches)), ctx)
        return None
'''


def token_confirm(spec):
    return f'''
def {spec.symbol}(text, token, *, attempts=1, case_sensitive={spec.config['case_sensitive']!r},
                   strip=False, err=False):
    """Confirm a specified token within a finite number of input attempts."""
    if not isinstance(token, str) or not token or "\\r" in token or "\\n" in token:
        raise ValueError("token must be nonempty single-line text")
    if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 1:
        raise ValueError("attempts must be a positive integer")
    expected = token.strip() if strip else token
    if not expected:
        raise ValueError("token must remain nonempty after stripping")
    if not case_sensitive:
        expected = expected.casefold()
    for _ in range(attempts):
        value = prompt(text, default="", type=str, show_default=False, show_choices=False, err=err)
        if strip:
            value = value.strip()
        if not case_sensitive:
            value = value.casefold()
        if value == expected:
            return True
    return False
'''


def output_assertion(spec):
    return f'''
def {spec.symbol}(result, expected, *, stream="output", mode={spec.config['mode']!r},
                   strip_ansi=True, skip_empty=False):
    """Assert exact or ordered-subsequence captured lines after optional normalization."""
    from .termui import unstyle
    if stream not in ("output", "stdout", "stderr") or mode not in ("exact", "subsequence"):
        raise ValueError("invalid stream or mode")
    if isinstance(expected, str):
        raise TypeError("expected must be an iterable of lines")
    expected = list(expected)
    if any(not isinstance(line, str) for line in expected):
        raise TypeError("expected lines must be strings")
    actual = getattr(result, stream).splitlines()
    if strip_ansi:
        actual = [unstyle(line) for line in actual]
        expected = [unstyle(line) for line in expected]
    if skip_empty:
        actual = [line for line in actual if line != ""]
        expected = [line for line in expected if line != ""]
    if mode == "exact":
        matched = actual == expected
    else:
        position = 0
        for line in actual:
            if position < len(expected) and line == expected[position]:
                position += 1
        matched = position == len(expected)
    if not matched:
        raise AssertionError(f"{{stream}}: expected {{expected!r}}, actual {{actual!r}}")
'''


EMITTERS = {'records': records, 'list-format': list_format, 'prefix-command': prefix_command,
            'token-confirm': token_confirm, 'output-assertion': output_assertion}


def render(spec: FeatureSpec, repo: Path) -> dict[str, str]:
    path = f'src/click/{spec.family.module}.py'
    source = (repo / path).read_text().rstrip() + '\n\n' + dedent(EMITTERS[spec.family.key](spec)).lstrip() + '\n'
    changes = {path: source}
    if spec.family.module != 'testing':
        init_path = 'src/click/__init__.py'
        changes[init_path] = (repo / init_path).read_text().rstrip() + f'\nfrom .{spec.family.module} import {spec.symbol} as {spec.symbol}\n'
    return changes
