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
    return getattr(click.testing, 'assert_output_lines')

def result_for(lines, err=False):
    @click.command()
    def cmd():
        for line in lines:
            click.echo(line, err=err, color=True)
    result = CliRunner().invoke(cmd, color=True)
    assert result.exit_code == 0
    return result


@pytest.mark.parametrize("actual,expected,mode,success", [([], [], 'exact', True), (['a', 'x', 'b'], ['a', 'b'], 'exact', False), (['a', 'a'], ['a', 'a'], 'subsequence', True), (['x'], [], 'subsequence', True), ([' a '], ['a'], 'exact', False), (['x'], [], 'exact', False), (['b', 'a'], ['a', 'b'], 'subsequence', False), (['a', 'x', 'b'], ['a', 'b'], 'subsequence', True), (['a'], ['a', 'a'], 'subsequence', False), (['a', 'b'], ['a', 'b'], 'exact', True)])
def test_matching(actual, expected, mode, success):
    fn = api()
    result = result_for(actual)
    before = (result.output_bytes, list(expected))
    if success:
        assert fn(result, iter(expected), mode=mode) is None
    else:
        with pytest.raises(AssertionError) as exc:
            fn(result, iter(expected), mode=mode)
        message = str(exc.value)
        assert "output" in message and repr(actual) in message and repr(expected) in message
    assert (result.output_bytes, expected) == before


def test_default_policy():
    fn = api()
    result = result_for(["a", "extra", "b"])
    with pytest.raises(AssertionError):
        fn(result, ["a", "b"])


@pytest.mark.parametrize("stream", ["output", "stdout", "stderr"])
def test_stream_selection(stream):
    fn = api()
    @click.command()
    def cmd():
        click.echo("out")
        click.echo("err", err=True)
    result = CliRunner().invoke(cmd)
    expected = {"output": ["out", "err"], "stdout": ["out"], "stderr": ["err"]}[stream]
    assert fn(result, expected, stream=stream, mode="exact") is None


def test_normalization():
    fn = api()
    result = result_for(["\x1b[31ma\x1b[0m", "", " b "])
    assert fn(result, ["a", " b "], skip_empty=True, mode="exact") is None
    assert fn(result, ["\x1b[32ma\x1b[0m", "", " b "], mode="exact") is None
    assert fn(result, ["\x1b[31ma\x1b[0m", "", " b "], strip_ansi=False, mode="exact") is None
    with pytest.raises(AssertionError):
        fn(result, ["a", "", " b "], strip_ansi=False, mode="exact")
    with pytest.raises(AssertionError):
        fn(result, ["a", " b "], skip_empty=False, mode="exact")


@pytest.mark.parametrize("kwargs", [{"stream": "invalid"}, {"mode": "unordered"}])
def test_invalid_configuration(kwargs):
    fn = api()
    with pytest.raises(ValueError):
        fn(result_for([]), [], **kwargs)


@pytest.mark.parametrize("expected", ["line", [1], ["x", None]])
def test_invalid_expected(expected):
    fn = api()
    with pytest.raises(TypeError):
        fn(result_for([]), expected)

def test_normalize_expected_empty_lines():
    fn = api()
    result = result_for(["a", " "])
    expected = ["", "a", "", " ", ""]
    assert fn(result, iter(expected), mode="exact", skip_empty=True) is None
    assert expected == ["", "a", "", " ", ""]
    with pytest.raises(AssertionError):
        fn(result, ["a"], mode="exact", skip_empty=True)
