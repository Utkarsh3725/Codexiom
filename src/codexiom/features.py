"""Capability-checked finite grammar for opt-in features in multiple modules.

Contracts contain no source implementations or test bodies. Variants select
public defaults; runtime options still expose the complete behavioral contract.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import random


@dataclass(frozen=True)
class Capability:
    symbol: str
    methods: tuple[str, ...] = ()


@dataclass(frozen=True)
class Family:
    key: str
    module: str
    symbol: str
    category: str
    complexity: int
    capabilities: tuple[Capability, ...]
    policies: tuple[tuple[str, tuple[object, ...]], ...]
    interface: str
    requirements: tuple[str, ...]
    overlap: str


@dataclass(frozen=True)
class FeatureSpec:
    family: Family
    policy: tuple[tuple[str, object], ...]

    @property
    def symbol(self):
        return self.family.symbol

    @property
    def config(self):
        return dict(self.policy)


FAMILIES = (
    Family('records', 'utils', 'echo_records', 'stream-output', 2,
        (Capability('echo'),), (('numbered', (False, True)),),
        'echo_records(records, *, prefix="", numbered={numbered}, start=1, skip_empty=False, file=None, err=False, color=None) -> int',
        ('Consume an iterable of string records once, in order. Each record is one output unit, even if it contains embedded newlines. Non-string records raise TypeError when encountered.',
         'Prefix each emitted record with prefix, then (when numbered) its decimal index followed by ": ". Append one newline using echo and preserve its file, err and color behavior.',
         'With skip_empty=True, skip only the empty string; skipped records do not advance numbering. Return the number of emitted records, including when numbering is disabled.',
         'Validate prefix as str (TypeError) and start as an integer excluding bool (ValueError) before consuming records. Negative and zero starts are valid. Partial output before an invalid record is retained.'),
        'echo emits one object; echo_via_pager streams through a pager. Neither provides record numbering, filtering and an emitted-record count. This is a convenience composition, not a replacement for echo.'),
    Family('list-format', 'formatting', 'ListFormatter', 'help-layout', 2,
        (Capability('HelpFormatter', ('write', 'getvalue', 'indentation')), Capability('wrap_text')),
        (('numbered', (False, True)),),
        'ListFormatter(HelpFormatter); write_items(items, *, marker="*", numbered={numbered}, start=1) -> None',
        ('Add an opt-in HelpFormatter subclass with write_items. Consume string items once; preserve order and the current formatter indentation.',
         'Use marker plus one space, or decimal index plus ". " when numbered. Numbering starts at start and advances for every item. Continuation lines align after the visible prefix.',
         'Wrap each item with existing Click wrap_text semantics and the formatter width. Preserve ANSI sequences and measure prefix width without ANSI codes. Empty items emit only the indented marker with a newline (no trailing separator space).',
         'Before consuming items, require a nonempty string marker without CR or LF (ValueError), an integer start excluding bool (ValueError), and space for at least one content character after the first prefix (ValueError). Recheck width for subsequent numbered prefixes. Non-string items raise TypeError.',
         'Append to the existing buffer and leave current_indent unchanged. Inherited HelpFormatter behavior remains available.'),
        'HelpFormatter.write_dl formats two-column definitions; write_text wraps prose. wrap_text already supplies ANSI-aware wrapping. The new API adds list enumeration and hanging indentation, delegating wrapping rather than reimplementing it.'),
    Family('prefix-command', 'core', 'PrefixGroup', 'command-resolution', 3,
        (Capability('Group', ('get_command', 'list_commands')), Capability('Context')),
        (('min_prefix', (1, 2)),),
        'PrefixGroup(*args, min_prefix={min_prefix}, **kwargs), a Group subclass',
        ('Exact command names always win, including hidden commands. Otherwise resolve a unique visible command whose registered name starts with the requested token, case sensitively.',
         'Prefix tokens shorter than min_prefix and unknown tokens return None from get_command. Exclude hidden commands from abbreviation matching. Resolve against current registered commands on every call.',
         'Ambiguous prefixes raise UsageError mentioning all matches in sorted order; return None instead during resilient parsing. CLI invocations must retain ordinary Click usage-error exit behavior.',
         'Require min_prefix to be a positive integer excluding bool (ValueError). Existing Group decorators, command options, help and completion must continue working; list_commands lists canonical names only.',
         'Export PrefixGroup from click and click.core. Regular Group behavior must remain unchanged.'),
        'Group.get_command uses exact lookup; resolve_command supports token normalization and NoSuchCommand suggestions. Custom Group subclasses can implement abbreviation. This promotes a bounded opt-in policy to a built-in API; it does not claim a new command-resolution concept.'),
    Family('token-confirm', 'termui', 'confirm_token', 'interactive-input', 3,
        (Capability('prompt'), Capability('confirm')), (('case_sensitive', (True, False)),),
        'confirm_token(text, token, *, attempts=1, case_sensitive={case_sensitive}, strip=False, err=False) -> bool',
        ('Prompt for a specified confirmation token up to attempts times and return True on the first match, False on exhaustion. Every entered line, including empty input, consumes an attempt; do not consume input after success.',
         'Apply optional strip to both the entered value and token, then Unicode casefold to both when case_sensitive=False. Otherwise require exact equality.',
         'Require token to be a nonempty string without CR or LF, remaining nonempty after optional stripping (ValueError), and attempts to be a positive integer excluding bool (ValueError). Validate before prompting.',
         'Use Click prompt behavior with text and suffix ": ", without showing a default or choices. Route prompts to stderr when err=True. EOF and keyboard interrupts retain Click Abort behavior; mismatches need no extra diagnostic.'),
        'confirm accepts yes/no and prompt(confirmation_prompt=True) repeats user input. Neither verifies a predetermined token with a finite attempt budget. This is typed-phrase confirmation, not authentication.'),
    Family('output-assertion', 'testing', 'assert_output_lines', 'test-observation', 1,
        (Capability('Result'), Capability('CliRunner', ('invoke',))),
        (('mode', ('exact', 'subsequence')),),
        'assert_output_lines(result, expected, *, stream="output", mode={mode!r}, strip_ansi=True, skip_empty=False) -> None',
        ('Select result.output, result.stdout or result.stderr. Require stream in those three names and mode in exact/subsequence (ValueError). Consume expected string lines once; a bare string or any non-string entry raises TypeError.',
         'Split the selected captured text with str.splitlines. Optionally remove ANSI styling from both actual and expected lines; optionally discard only empty lines from both sides. Preserve whitespace otherwise.',
         'In exact mode require equal ordered line sequences. In subsequence mode every expected line must match a distinct actual line in order, allowing extra actual lines between matches. Duplicate expected lines require distinct occurrences.',
         'Return None on success; otherwise raise AssertionError with a message identifying the stream and containing reprs of normalized expected and actual line lists. Do not mutate the Result or input expected collection.',
         'Expose the helper in click.testing only. Support actual CliRunner results, including separate stdout/stderr and mixed output.'),
        'Result exposes decoded streams and normalizes CRLF. It has no line-assertion API. This adds explicit ordered-subsequence and normalization policies over captured output; plain equality remains sufficient for simple snapshots.'),
)


def supported(family: Family, context: dict) -> bool:
    module = next((m for m in context['modules'] if m['path'] == f'src/click/{family.module}.py'), None)
    if module is None:
        return False
    symbols = {s['name']: s for s in module['symbols']}
    if family.symbol in symbols:
        return False
    return all(c.symbol in symbols and set(c.methods) <= {
        signature.split('(', 1)[0] for signature in symbols[c.symbol].get('methods', [])
    } for c in family.capabilities)


def discover(context: dict, seed: int) -> list[FeatureSpec]:
    import itertools
    rng = random.Random(seed)
    pool = []
    for family in FAMILIES:
        if supported(family, context):
            variants = [FeatureSpec(family, tuple(zip((p[0] for p in family.policies), values)))
                        for values in itertools.product(*(p[1] for p in family.policies))]
            rng.shuffle(variants)
            pool.extend(variants)
    rng.shuffle(pool)
    # Stable seeded ties, greedily reward new modules, behaviors and complexity.
    ordered = []
    modules, categories, complexities, families = set(), set(), set(), set()
    while pool:
        best = max(pool, key=lambda s: (s.family.key not in families,
            s.family.module not in modules, s.family.category not in categories,
            s.family.complexity not in complexities))
        pool.remove(best)
        ordered.append(best)
        modules.add(best.family.module)
        categories.add(best.family.category)
        complexities.add(best.family.complexity)
        families.add(best.family.key)
    return ordered


def candidate(spec: FeatureSpec, repo: Path, seed: int) -> dict:
    from . import feature_solutions, feature_cases
    f = spec.family
    interface = f.interface.format(**spec.config)
    requirements = '\n'.join(f'- {r}' for r in f.requirements)
    export = f'click.{f.symbol} and click.{f.module}.{f.symbol}' if f.module != 'testing' else f'click.testing.{f.symbol}'
    instruction = f'''# Add {f.symbol}

Implement a new opt-in {f.category} feature in src/click/{f.module}.py.
Public API: `{export}`. Interface: `{interface}`.

## Behavioral contract

{requirements}

## Existing functionality and scope

{f.overlap}

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
'''
    return {'symbol': f.symbol, 'symbols': [f.symbol], 'title': f'Add {f.symbol}',
        'families': [f.key], 'modules': [f'src/click/{f.module}.py'],
        'category': f.category, 'complexity': f.complexity,
        'specification': {'family': f.key, 'policy': spec.config, 'interface': interface,
            'requirements': list(f.requirements), 'overlap_review': f.overlap,
            'capabilities': [asdict(c) for c in f.capabilities]},
        'instruction': instruction, 'tests': feature_cases.render(spec, seed),
        'changes': feature_solutions.render(spec, repo), 'provider': 'rules', 'model': None, 'seed': seed}
