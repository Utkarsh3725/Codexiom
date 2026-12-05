"""Composable, repository-aware feature grammar (no model credentials needed).

A rule describes a public conversion operation, not a finished task package.
The factory combines rules supported by the discovered Click converters,
instantiates public APIs, generates specs, then builds reference code and
black-box test cases via separate functions. The finite grammar is deliberately
limited to Click parameter types; it is not an unrestricted AI generator.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import itertools
import random
import re


@dataclass(frozen=True)
class Rule:
    key: str
    family: str
    name: str
    base: str
    output: str
    parameters: tuple[str, ...]
    setup: str
    behavior: str
    requirements: tuple[str, ...]


# Reusable operators. Conversion always begins with an existing Click converter.
# Their implementation emitters are separate from the specification-driven
# black-box oracle in cases.py; no reference code is passed to that oracle.
RULES = {
    "length": Rule("length", "length", "Length", "STRING", "str",
        ("min_length: int = 0", "max_length: int = 20"),
        "if not isinstance(min_length, int) or not isinstance(max_length, int) or min_length < 0 or max_length < min_length:\n    raise ValueError('Invalid length bounds')\nself.min_length = min_length\nself.max_length = max_length",
        "if not self.min_length <= len(value) <= self.max_length:\n    self.fail('Text length outside allowed bounds', param, ctx)",
        ("Accept text only when its Python code-point length is between min_length and max_length, inclusive.", "Raise ValueError at construction unless both bounds are integers and 0 <= min_length <= max_length.")),
    "prefix": Rule("prefix", "affix", "Prefix", "STRING", "str",
        ("prefix: str = 'id-'", "case_sensitive: bool = True"),
        "if not isinstance(prefix, str) or not prefix:\n    raise ValueError('Prefix must be nonempty text')\nself.prefix = prefix\nself.case_sensitive = case_sensitive",
        "candidate = value if self.case_sensitive else value.casefold()\nexpected = self.prefix if self.case_sensitive else self.prefix.casefold()\nif not candidate.startswith(expected):\n    self.fail('Required prefix missing', param, ctx)",
        ("Require a nonempty prefix at the start of the converted text, not elsewhere.", "When case_sensitive is false, compare Unicode-casefolded values; preserve the original text.", "Raise ValueError at construction for a missing or non-string prefix.")),
    "canonical": Rule("canonical", "normalization", "Canonical", "STRING", "str",
        ("form: str = 'NFC'", "strip: bool = False", "casefold: bool = False"),
        "if form not in ('NFC', 'NFD', 'NFKC', 'NFKD'):\n    raise ValueError('Unknown normalization form')\nself.form = form\nself.strip = strip\nself.casefold = casefold",
        "import unicodedata\nif self.strip:\n    value = value.strip()\nif self.casefold:\n    value = value.casefold()\nvalue = unicodedata.normalize(self.form, value)",
        ("Optionally strip surrounding whitespace, then optionally apply Unicode casefolding, then apply Unicode normalization.", "Support NFC, NFD, NFKC and NFKD. Any other form raises ValueError at construction.", "Return the transformed text, rather than only checking it.")),
    "multiple": Rule("multiple", "divisibility", "Multiple", "INT", "int",
        ("divisor: int = 2",),
        "if not isinstance(divisor, int) or divisor <= 0:\n    raise ValueError('Divisor must be a positive integer')\nself.divisor = divisor",
        "if value % self.divisor != 0:\n    self.fail('Integer is not an allowed multiple', param, ctx)",
        ("Convert using Click's existing INT converter and accept only exact integer multiples of divisor, including zero and negative multiples.", "Raise ValueError at construction unless divisor is a positive integer.")),
    "exclude": Rule("exclude", "exclusion", "Excluded", "INT", "int",
        ("excluded: t.Iterable[int] = (0,)",),
        "self.excluded = tuple(excluded)\nif any(not isinstance(item, int) for item in self.excluded):\n    raise ValueError('Excluded values must be integers')",
        "if value in self.excluded:\n    self.fail('Integer is excluded', param, ctx)",
        ("Convert using INT and reject only explicitly excluded integer values; all other valid integers are accepted.", "Snapshot the excluded iterable at construction. Empty exclusions are allowed. Non-integer entries raise ValueError.")),
    "finite": Rule("finite", "finite-number", "Finite", "FLOAT", "float", (), "",
        "import math\nif not math.isfinite(value):\n    self.fail('Float must be finite', param, ctx)",
        ("Convert using FLOAT and reject positive infinity, negative infinity and NaN, including their string representations.", "Accept finite values, including zero, negative numbers and scientific notation.")),
    "split_int": Rule("split_int", "collection", "DelimitedInt", "STRING", "tuple[int, ...]",
        ("separator: str = ','", "unique: bool = False"),
        "if not isinstance(separator, str) or not separator:\n    raise ValueError('Separator must be nonempty text')\nself.separator = separator\nself.unique = unique",
        "parts = [item.strip() for item in value.split(self.separator)]\nif any(not item for item in parts):\n    self.fail('Empty delimited item', param, ctx)\nitems = tuple(INT.convert(item, param, ctx) for item in parts)\nif self.unique and len(set(items)) != len(items):\n    self.fail('Duplicate delimited item', param, ctx)\nvalue = items",
        ("Split converted text on the exact nonempty separator; strip whitespace around each item.", "Reject empty items, including empty input and leading or trailing separators.", "Convert every item with INT and return a tuple in input order.", "If unique is true, reject duplicate converted values (for example 1 and 01). Invalid separators raise ValueError.")),
    "split_text": Rule("split_text", "collection", "DelimitedText", "STRING", "tuple[str, ...]",
        ("separator: str = ','", "unique: bool = False"),
        "if not isinstance(separator, str) or not separator:\n    raise ValueError('Separator must be nonempty text')\nself.separator = separator\nself.unique = unique",
        "items = tuple(item.strip() for item in value.split(self.separator))\nif any(not item for item in items):\n    self.fail('Empty delimited item', param, ctx)\nif self.unique and len(set(items)) != len(items):\n    self.fail('Duplicate delimited item', param, ctx)\nvalue = items",
        ("Split converted text on the exact nonempty separator; strip surrounding whitespace from each item.", "Reject empty items, including empty input and leading or trailing separators.", "Return a tuple of strings in input order. With unique true, reject duplicate stripped values.", "Invalid separators raise ValueError at construction.")),
}


@dataclass(frozen=True)
class Spec:
    symbol: str
    keys: tuple[str, ...]
    base: str
    output: str

    @property
    def families(self) -> tuple[str, ...]:
        return tuple(RULES[key].family for key in self.keys)

    @property
    def parameters(self) -> tuple[str, ...]:
        return tuple(p for key in self.keys for p in RULES[key].parameters)

    @property
    def requirements(self) -> list[str]:
        return [r for key in self.keys for r in RULES[key].requirements]


def discover(context: dict, seed: int) -> list[Spec]:
    """Derive compatible feature variants from the repository's AST inventory.

    Select different rule families before trying same-family variants or
    multi-rule compositions. No task packages, patches, or test files are inputs.
    """
    available = set(context["type_converters"])
    public = {s["name"] for m in context["modules"] if m["path"].endswith("/types.py") for s in m["symbols"]}
    if "ParamType" not in public:
        raise ValueError("Click ParamType was not discovered in the baseline AST")
    rng = random.Random(seed)
    groups: dict[str, list[Rule]] = {}
    for rule in RULES.values():
        if rule.base in available and (rule.key != "split_int" or "INT" in available):
            groups.setdefault(rule.family, []).append(rule)
    for group in groups.values():
        rng.shuffle(group)
    # Prefer all major converter/output domains in the required first five.
    primary = ["normalization", "divisibility", "finite-number", "collection"]
    rng.shuffle(primary)
    remaining = sorted(set(groups) - set(primary))
    rng.shuffle(remaining)
    family_order = [f for f in primary + remaining if f in groups]
    chosen = [groups[f][0] for f in family_order]
    extras = [r for f in family_order for r in groups[f][1:]]
    sequences = [(r,) for r in chosen + extras]
    # Rule composition adds genuinely ordered interactions, not just renamed tasks.
    for a, b in itertools.permutations(chosen, 2):
        if a.base == b.base and a.key == "canonical" and b.key in {"length", "prefix"}:
            sequences.append((a, b))
        if a.key == "multiple" and b.key == "exclude":
            sequences.append((a, b))
    specs = []
    for seq in sequences:
        if len(seq) == 1 and seq[0].key.startswith("split_"):
            symbol = seq[0].name
        else:
            prefix = {"STRING": "Text", "INT": "Int", "FLOAT": "Float"}[seq[0].base]
            symbol = prefix + "".join(r.name for r in seq)
        if symbol not in public:
            specs.append(Spec(symbol, tuple(r.key for r in seq), seq[0].base, seq[-1].output))
    return specs


def instruction(spec: Spec, examples: list[tuple[dict, object, object, bool]]) -> str:
    sig = ", ".join(spec.parameters).replace("t.Iterable", "Iterable")
    req = "\n".join(f"{i}. {item}" for i, item in enumerate(spec.requirements, 1))
    rows = []
    for kwargs, raw, expected, valid in examples[:10]:
        rows.append(f"- `{spec.symbol}({', '.join(f'{k}={v!r}' for k,v in kwargs.items())})({raw!r})` → " + (f"`{expected!r}`" if valid else "raises `click.BadParameter`"))
    return f'''# Add the public Click parameter type `{spec.symbol}`

Click already provides the `{spec.base}` converter and the `ParamType` contract.
Add a reusable opt-in parameter type for CLI authors, preserving every existing
converter and default behavior. This is a new feature, not a bug fix.

## Public interface

Implement `click.types.{spec.symbol}` as a `click.ParamType` subclass and expose
it as `click.{spec.symbol}`. Constructor: `{spec.symbol}({sig})`.
Use Click's `{spec.base}` conversion behavior as the starting point. The
result type is `{spec.output}`; inherited `ParamType` calling behavior must
continue returning `None` for a missing value.

## Acceptance criteria

{req}

- Apply the listed operations in the stated order, when more than one is present.
- Invalid input must raise `click.BadParameter` through Click's usual conversion
  error mechanism; use the provided `param` and `ctx` when reporting errors.
- The type must work as `type=` on a Click option; valid input is passed to the
  command callback as the converted value and invalid input gives a normal
  nonzero usage error. No specific error wording is required.
- Existing Click types, APIs, and default behavior must remain unchanged.
- Give the new public class a meaningful docstring. No new dependencies.

## Illustrative examples

{chr(10).join(rows)}

## Scope

Modify Click source only (under `src/click/`). Do not alter existing tests,
pytest configuration, environment settings, or grading infrastructure.
Use `python -m pytest tests` from `/app` to run the upstream default suite.
'''


def reference(spec: Spec, repo: Path) -> dict[str, str]:
    """Emit the reference class from composable conversion operations."""
    lines = [f"class {spec.symbol}(ParamType[{spec.output}]):", '    """' + spec.requirements[0] + '"""',
             "", f"    name = {re.sub(r'(?<!^)(?=[A-Z])', ' ', spec.symbol).lower()!r}"]
    if spec.parameters:
        lines += ["", f"    def __init__(self, {', '.join(spec.parameters)}) -> None:"]
        for key in spec.keys:
            lines.extend("        " + line for line in RULES[key].setup.splitlines())
    lines += ["", "    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> " + spec.output + ":", f"        value = {spec.base}.convert(value, param, ctx)"]
    for key in spec.keys:
        lines.extend("        " + line for line in RULES[key].behavior.splitlines())
    lines.append("        return value")
    types = (repo / "src/click/types.py").read_text().rstrip() + "\n\n\n" + "\n".join(lines) + "\n"
    init = (repo / "src/click/__init__.py").read_text()
    marker = "from .types import ParamType as ParamType\n"
    if marker not in init:
        raise ValueError("Expected Click public export anchor is missing")
    init = init.replace(marker, marker + f"from .types import {spec.symbol} as {spec.symbol}\n", 1)
    return {"src/click/types.py": types, "src/click/__init__.py": init}
