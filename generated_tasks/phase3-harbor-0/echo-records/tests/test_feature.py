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
    return getattr(click.utils, 'echo_records')

def test_public_export():
    assert api() is getattr(click, 'echo_records')

@pytest.mark.parametrize("values,numbered,skip,expected,count", [(['alpha', '', 'β', 'two\nlines', ' '], False, False, '> alpha\n> \n> β\n> two\nlines\n>  \n', 5), (['alpha', '', 'β', 'two\nlines', ' '], False, True, '> alpha\n> β\n> two\nlines\n>  \n', 4), (['alpha', '', 'β', 'two\nlines', ' '], True, False, '> -3: alpha\n> -2: \n> -1: β\n> 0: two\nlines\n> 1:  \n', 5), (['alpha', '', 'β', 'two\nlines', ' '], True, True, '> -3: alpha\n> -2: β\n> -1: two\nlines\n> 0:  \n', 4)])
def test_records(values, numbered, skip, expected, count):
    fn = api()
    output = io.StringIO()
    assert fn(iter(values), prefix="> ", numbered=numbered, start=-3, skip_empty=skip, file=output) == count
    assert output.getvalue() == expected


def test_defaults_and_empty():
    fn = api()
    output = io.StringIO()
    assert fn(iter(()), file=output) == 0
    assert output.getvalue() == ""
    assert fn(["x", "y"], file=output) == 2
    assert output.getvalue() == 'x\ny\n'


@pytest.mark.parametrize("err,color", [(False, False), (True, False), (False, True), (True, True)])
def test_cli_routing_and_color(err, color):
    fn = api()
    @click.command()
    def cmd():
        count = fn(["\x1b[31mred\x1b[0m"], numbered=False, err=err, color=color)
        assert count == 1
    result = CliRunner().invoke(cmd, color=True)
    assert result.exit_code == 0, result.exception
    expected = "\x1b[31mred\x1b[0m\n" if color else "red\n"
    assert result.stderr == (expected if err else "")
    assert result.stdout == ("" if err else expected)


@pytest.mark.parametrize("kwargs,error", [({"prefix": 1}, TypeError), ({"start": True}, ValueError), ({"start": 1.5}, ValueError)])
def test_configuration_before_consumption(kwargs, error):
    fn = api()
    consumed = []
    def values():
        consumed.append(True)
        yield "x"
    with pytest.raises(error):
        fn(values(), **kwargs)
    assert consumed == []


def test_invalid_record_retains_prior_output():
    fn = api()
    output = io.StringIO()
    with pytest.raises(TypeError):
        fn(iter(["ok", 12, "later"]), numbered=False, file=output)
    assert output.getvalue() == "ok\n"
