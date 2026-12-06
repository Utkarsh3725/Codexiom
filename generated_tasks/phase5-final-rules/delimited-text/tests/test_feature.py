"""Black-box tests generated from public requirements and an independent case oracle."""
import click
import pytest
from click.testing import CliRunner


def factory(**kwargs):
    # Lazy lookup: missing API must fail individual tests, not collection.
    return getattr(click, 'DelimitedText')(**kwargs)


CASES = [({}, 'x::y::x', ('x::y::x',), True), ({}, '', None, False), ({'separator': ',', 'unique': True}, '  a , β ', ('a', 'β'), True), ({'separator': ',', 'unique': True}, '', None, False), ({'separator': '::', 'unique': False}, 'a, ,b', ('a, ,b',), True), ({'separator': '::', 'unique': False}, '', None, False), ({}, 'a, a', ('a', 'a'), True), ({'separator': '::', 'unique': False}, 'a, a', ('a, a',), True), ({'separator': '::', 'unique': False}, 'a,b', ('a,b',), True), ({'separator': '::', 'unique': False}, 'solo', ('solo',), True), ({'separator': '::', 'unique': False}, 'x::y::x', ('x', 'y', 'x'), True), ({}, 'a,b', ('a', 'b'), True), ({'separator': ',', 'unique': True}, 'solo', ('solo',), True), ({'separator': ',', 'unique': True}, 'a, a', None, False), ({'separator': ',', 'unique': True}, 'a,', None, False), ({}, 'a, ,b', None, False), ({'separator': ',', 'unique': True}, 'a, ,b', None, False), ({}, 'a,', None, False), ({'separator': '::', 'unique': False}, 'x::', None, False)]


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
    assert getattr(click, 'DelimitedText') is getattr(click.types, 'DelimitedText')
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
    result, received = invoke({}, 'x::y::x')
    assert result.exit_code == 0, result.output
    assert received == [('x::y::x',)]


def test_cli_rejection():
    result, received = invoke({}, '')
    assert result.exit_code == 2, result.output
    assert not received
    assert "Invalid value" in result.output


@pytest.mark.parametrize("kwargs", [{'separator': ''}])
def test_invalid_configuration(kwargs):
    constructor = getattr(click, 'DelimitedText')
    with pytest.raises(ValueError):
        constructor(**kwargs)
