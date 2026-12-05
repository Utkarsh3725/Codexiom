"""Generate independent black-box expectations from the public rule specification.

The oracle consumes the rule keys and configuration, never the reference source.
Concrete expected values are serialized into pytest tests, not computed inside
those tests using the submitted implementation.
"""
from __future__ import annotations
import itertools
import math
import random
import unicodedata
from .rules import Spec


class Rejected(Exception):
    pass


DEFAULTS = {
    "length": {"min_length": 0, "max_length": 20},
    "prefix": {"prefix": "id-", "case_sensitive": True},
    "canonical": {"form": "NFC", "strip": False, "casefold": False},
    "multiple": {"divisor": 2}, "exclude": {"excluded": (0,)},
    "finite": {}, "split_int": {"separator": ",", "unique": False},
    "split_text": {"separator": ",", "unique": False},
}


def oracle(spec: Spec, raw, kwargs):
    config = {}
    for key in spec.keys:
        config.update(DEFAULTS[key])
    config.update(kwargs)
    try:
        value = {"STRING": str, "INT": int, "FLOAT": float}[spec.base](raw)
    except (ValueError, TypeError, OverflowError) as exc:
        raise Rejected from exc
    for key in spec.keys:
        if key == "canonical":
            value = value.strip() if config["strip"] else value
            value = value.casefold() if config["casefold"] else value
            value = unicodedata.normalize(config["form"], value)
        elif key == "length":
            if len(value) not in range(config["min_length"], config["max_length"] + 1):
                raise Rejected
        elif key == "prefix":
            p = config["prefix"]
            v = value
            if not config["case_sensitive"]:
                p, v = p.casefold(), v.casefold()
            if v[:len(p)] != p:
                raise Rejected
        elif key == "multiple":
            if divmod(value, config["divisor"])[1]:
                raise Rejected
        elif key == "exclude":
            if any(value == n for n in config["excluded"]):
                raise Rejected
        elif key == "finite":
            if math.isnan(value) or math.isinf(value):
                raise Rejected
        elif key.startswith("split_"):
            pieces = tuple(s.strip() for s in value.split(config["separator"]))
            if "" in pieces:
                raise Rejected
            if key == "split_int":
                try:
                    pieces = tuple(map(int, pieces))
                except ValueError as exc:
                    raise Rejected from exc
            if config["unique"] and any(x in pieces[:i] for i, x in enumerate(pieces)):
                raise Rejected
            value = pieces
        else:
            raise ValueError(key)
    return value


def domains(key: str, rng: random.Random):
    n = rng.randint(3, 8)
    return {
        "length": ([{"min_length": 2, "max_length": n}, {"min_length": 0, "max_length": 0}], ["", "a", "éé", "x"*n, "x"*(n+1), "id-ok", "  abc ", "e\u0301"]),
        "prefix": ([{"prefix": "id-", "case_sensitive": True}, {"prefix": "STRASSE", "case_sensitive": False}], ["id-", "id-42", "ID-42", "xid-42", "Straße-x", "straße", "", "  id-x"]),
        "canonical": ([{"form": "NFC"}, {"form": "NFKC", "strip": True, "casefold": True}, {"form": "NFD"}, {"form": "NFKD"}], ["e\u0301", "é", "  Straße  ", "  ＡＢＣ  ", "", "id-42", " x ", " plain "]),
        "multiple": ([{"divisor": n}, {"divisor": 1}], [str(n), str(-n), "0", str(n+1), "-1", str(n*3), "abc", n]),
        "exclude": ([{"excluded": (0, n, -n)}, {"excluded": ()}], ["0", str(n), str(-n), str(n+1), "-1", "abc", n, "01"]),
        "finite": ([{}], ["0", "-1.5", "1e3", "nan", "inf", "-Infinity", "not-a-number", 2.5]),
        "split_int": ([{"separator": ",", "unique": True}, {"separator": "::", "unique": False}], ["1,2", "1,01", "1,", "", " 2 , -3 ", "1,no", "1::2::1", "1::", "42", "1, ,2"]),
        "split_text": ([{"separator": ",", "unique": True}, {"separator": "::", "unique": False}], ["a,b", "a, a", "a,", "", "  a , β ", "x::y::x", "x::", "solo", "a, ,b"]),
    }[key]


def sample(spec: Spec, seed: int) -> list[tuple[dict, object, object, bool]]:
    rng = random.Random(seed)
    parts = [domains(key, rng) for key in spec.keys]
    cfgs = [{}] + [dict(itertools.chain.from_iterable(d.items() for d in combination)) for combination in itertools.product(*(p[0] for p in parts))]
    inputs = list(dict.fromkeys(x for _, values in parts for x in values))
    all_cases = []
    for cfg in cfgs:
        for raw in inputs:
            try:
                expected = oracle(spec, raw, cfg)
                all_cases.append((cfg, raw, expected, True))
            except Rejected:
                all_cases.append((cfg, raw, None, False))
    # Preserve both positive and negative cases, and cover all configurations
    # where possible; deterministic sampling avoids huge hidden test suites.
    valid = [x for x in all_cases if x[3]]
    invalid = [x for x in all_cases if not x[3]]
    rng.shuffle(valid)
    rng.shuffle(invalid)
    selected = []
    for cfg in cfgs:
        for pool in (valid, invalid):
            match = next((x for x in pool if x[0] == cfg and x not in selected), None)
            if match:
                selected.append(match)
    for pool in (valid, invalid):
        for x in pool:
            if x not in selected and sum(c[3] == x[3] for c in selected) < 10:
                selected.append(x)
    if not valid:
        raise ValueError(f"No valid examples for {spec.symbol}")
    return selected


BAD_CONFIGS = {
    "length": [{"min_length": -1}, {"min_length": 5, "max_length": 2}],
    "prefix": [{"prefix": ""}, {"prefix": 12}],
    "canonical": [{"form": "invalid"}],
    "multiple": [{"divisor": 0}, {"divisor": -3}],
    "exclude": [{"excluded": ("1",)}],
    "finite": [], "split_int": [{"separator": ""}], "split_text": [{"separator": ""}],
}


def render_tests(spec: Spec, examples: list) -> str:
    good = next(x for x in examples if x[3] and isinstance(x[1], str) and not x[1].startswith("-"))
    bad = next((x for x in examples if not x[3] and isinstance(x[1], str) and not x[1].startswith("-")), None)
    bad_configs = [cfg for key in spec.keys for cfg in BAD_CONFIGS[key]]
    source = f'''"""Black-box tests generated from public requirements and an independent case oracle."""
import click
import pytest
from click.testing import CliRunner


def factory(**kwargs):
    # Lazy lookup: missing API must fail individual tests, not collection.
    return getattr(click, {spec.symbol!r})(**kwargs)


CASES = {examples!r}


@pytest.mark.parametrize("kwargs,raw,expected,valid", CASES)
def test_conversion(kwargs, raw, expected, valid):
    converter = factory(**kwargs)
    if valid:
        assert converter(raw) == expected
        assert type(converter(raw)) is type(expected)
    else:
        with pytest.raises(click.BadParameter):
            converter(raw)


def test_public_export():
    assert getattr(click, {spec.symbol!r}) is getattr(click.types, {spec.symbol!r})
    assert isinstance(factory(), click.ParamType)


def test_missing_value():
    assert factory()(None) is None


def invoke(kwargs, raw):
    received = []
    @click.command()
    @click.option("--value", type=factory(**kwargs), required=True)
    def cmd(value):
        received.append(value)
    result = CliRunner().invoke(cmd, ["--value=" + raw])
    return result, received


def test_cli_success():
    result, received = invoke({good[0]!r}, {good[1]!r})
    assert result.exit_code == 0, result.output
    assert received == [{good[2]!r}]
'''
    if bad:
        source += f'''

def test_cli_rejection():
    result, received = invoke({bad[0]!r}, {bad[1]!r})
    assert result.exit_code == 2, result.output
    assert not received
    assert "Invalid value" in result.output
'''
    if bad_configs:
        source += f'''

@pytest.mark.parametrize("kwargs", {bad_configs!r})
def test_invalid_configuration(kwargs):
    constructor = getattr(click, {spec.symbol!r})
    with pytest.raises(ValueError):
        constructor(**kwargs)
'''
    if "exclude" in spec.keys:
        source += '''

def test_exclusion_iterable_is_snapshotted():
    values = [3]
    converter = factory(excluded=values)
    values.append(8)
    assert converter("8") == 8
    with pytest.raises(click.BadParameter):
        converter("3")
'''
    return source
