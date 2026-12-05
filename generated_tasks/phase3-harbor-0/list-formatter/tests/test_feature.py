import io
import click
import click.testing
import click.formatting
import click.core
import click.utils
import click.termui
import pytest
from click.testing import CliRunner


def api():
    return getattr(click.formatting, 'ListFormatter')

def test_public_export():
    assert api() is getattr(click, 'ListFormatter')

@pytest.mark.parametrize("numbered,expected", [(False, "  * one two\n    three\n    four\n  *\n  * β\n"), (True, "  9. one\n     two\n     three\n     four\n  10.\n  11. β\n")])
def test_wrapping_and_empty(numbered, expected):
    formatter = api()(width=11)
    with formatter.indentation():
        formatter.write_items(iter(["one two three four", "", "β"]), numbered=numbered, start=9)
        assert formatter.current_indent == 2
    assert formatter.current_indent == 0
    assert formatter.getvalue() == expected


def test_default_policy_and_append():
    formatter = api()(width=40)
    formatter.write("before\n")
    formatter.write_items(["alpha", "beta"])
    assert formatter.getvalue() == 'before\n1. alpha\n2. beta\n'
    formatter.write_items([])
    assert formatter.current_indent == 0


def test_ansi_marker_width():
    formatter = api()(width=9)
    formatter.write_items(["one two three"], marker="\x1b[31m*\x1b[0m", numbered=False)
    assert formatter.getvalue() == "\x1b[31m*\x1b[0m one two\n  three\n"


@pytest.mark.parametrize("kwargs", [{"marker": ""}, {"marker": "x\ny"}, {"marker": "\r"}, {"marker": 1}, {"start": True}, {"start": 1.5}])
def test_invalid_options(kwargs):
    formatter = api()(width=40)
    consumed = []
    def values():
        consumed.append(True)
        yield "x"
    with pytest.raises(ValueError):
        formatter.write_items(values(), **kwargs)
    assert consumed == []
    assert formatter.getvalue() == ""


def test_width_validation_and_number_growth():
    cls = api()
    formatter = cls(width=2)
    with pytest.raises(ValueError):
        formatter.write_items([], numbered=False)
    formatter = cls(width=4)
    with pytest.raises(ValueError):
        formatter.write_items(["x", "y"], numbered=True, start=9)
    assert formatter.getvalue() == "9. x\n"


def test_string_requirement_and_negative_start():
    formatter = api()(width=40)
    formatter.write_items(["x", "y"], numbered=True, start=-1)
    with pytest.raises(TypeError):
        formatter.write_items([None])
    assert formatter.getvalue() == "-1. x\n0. y\n"


def test_custom_context_integration():
    cls = api()
    class Context(click.Context):
        formatter_class = cls
    class Command(click.Command):
        context_class = Context
        def format_help(self, ctx, formatter):
            formatter.write_heading("Steps")
            with formatter.indentation():
                formatter.write_items(["build", "run"], numbered=False)
    result = CliRunner().invoke(Command("workflow"), ["--help"])
    assert result.exit_code == 0, result.exception
    assert result.output == "Steps:\n  * build\n  * run\n"
