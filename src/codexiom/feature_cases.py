"""Independent black-box test emission from public family policies.

No reference source or implementation emitter is imported. Expected outputs
are concrete examples or derived with simple specification-level arithmetic.
"""
from __future__ import annotations
import random
from .features import FeatureSpec


HEADER = '''import io
import click
import click.testing
import click.formatting
import click.core
import click.utils
import click.termui
import pytest
from click.testing import CliRunner

'''


def records(spec, rng):
    start = rng.randint(-5, 9)
    rows = []
    for numbered in (False, True):
        for skip in (False, True):
            values = ['alpha', '', 'β', 'two\nlines', ' ']
            selected = [v for v in values if not skip or v != '']
            expected = ''.join('> ' + (f'{start+i}: ' if numbered else '') + v + '\n' for i, v in enumerate(selected))
            rows.append((values, numbered, skip, expected, len(selected)))
    return f'''
@pytest.mark.parametrize("values,numbered,skip,expected,count", {rows!r})
def test_records(values, numbered, skip, expected, count):
    fn = api()
    output = io.StringIO()
    assert fn(iter(values), prefix="> ", numbered=numbered, start={start}, skip_empty=skip, file=output) == count
    assert output.getvalue() == expected


def test_defaults_and_empty():
    fn = api()
    output = io.StringIO()
    assert fn(iter(()), file=output) == 0
    assert output.getvalue() == ""
    assert fn(["x", "y"], file=output) == 2
    assert output.getvalue() == {('1: x\n2: y\n' if spec.config['numbered'] else 'x\ny\n')!r}


@pytest.mark.parametrize("err,color", [(False, False), (True, False), (False, True), (True, True)])
def test_cli_routing_and_color(err, color):
    fn = api()
    @click.command()
    def cmd():
        count = fn(["\\x1b[31mred\\x1b[0m"], numbered=False, err=err, color=color)
        assert count == 1
    result = CliRunner().invoke(cmd, color=True)
    assert result.exit_code == 0, result.exception
    expected = "\\x1b[31mred\\x1b[0m\\n" if color else "red\\n"
    assert result.stderr == (expected if err else "")
    assert result.stdout == ("" if err else expected)


@pytest.mark.parametrize("kwargs,error", [({{"prefix": 1}}, TypeError), ({{"start": True}}, ValueError), ({{"start": 1.5}}, ValueError)])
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
    assert output.getvalue() == "ok\\n"
'''


def list_format(spec, rng):
    return f'''
@pytest.mark.parametrize("numbered,expected", [(False, "  * one two\\n    three\\n    four\\n  *\\n  * β\\n"), (True, "  9. one\\n     two\\n     three\\n     four\\n  10.\\n  11. β\\n")])
def test_wrapping_and_empty(numbered, expected):
    formatter = api()(width=11)
    with formatter.indentation():
        formatter.write_items(iter(["one two three four", "", "β"]), numbered=numbered, start=9)
        assert formatter.current_indent == 2
    assert formatter.current_indent == 0
    assert formatter.getvalue() == expected


def test_default_policy_and_append():
    formatter = api()(width=40)
    formatter.write("before\\n")
    formatter.write_items(["alpha", "beta"])
    assert formatter.getvalue() == {('before\n1. alpha\n2. beta\n' if spec.config['numbered'] else 'before\n* alpha\n* beta\n')!r}
    formatter.write_items([])
    assert formatter.current_indent == 0


def test_ansi_marker_width():
    formatter = api()(width=9)
    formatter.write_items(["one two three"], marker="\\x1b[31m*\\x1b[0m", numbered=False)
    assert formatter.getvalue() == "\\x1b[31m*\\x1b[0m one two\\n  three\\n"


@pytest.mark.parametrize("kwargs", [{{"marker": ""}}, {{"marker": "x\\ny"}}, {{"marker": "\\r"}}, {{"marker": 1}}, {{"start": True}}, {{"start": 1.5}}])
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
    assert formatter.getvalue() == "9. x\\n"


def test_string_requirement_and_negative_start():
    formatter = api()(width=40)
    formatter.write_items(["x", "y"], numbered=True, start=-1)
    with pytest.raises(TypeError):
        formatter.write_items([None])
    assert formatter.getvalue() == "-1. x\\n0. y\\n"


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
    assert result.output == "Steps:\\n  * build\\n  * run\\n"
'''


def prefix_command(spec, rng):
    return f'''
def group(**kwargs):
    cls = api()
    root = cls("tool", **kwargs)
    for name, hidden in [("start", False), ("status", False), ("stop", False), ("secret", True)]:
        root.add_command(click.Command(name, callback=lambda name=name: click.echo(name), hidden=hidden))
    return root


@pytest.mark.parametrize("token,want", [("star", "start"), ("stop", "stop"), ("secret", "secret"), ("se", None), ("missing", None), ("STAR", None)])
def test_lookup(token, want):
    root = group()
    found = root.get_command(click.Context(root), token)
    assert (found.name if found else None) == want


def test_default_minimum():
    root = api()("tool")
    command = click.Command("launch")
    root.add_command(command)
    assert root.get_command(click.Context(root), "l") is {'command' if spec.config['min_prefix'] == 1 else 'None'}
    assert root.get_command(click.Context(root), "launch"[:{spec.config['min_prefix']}]) is command
    assert root.get_command(click.Context(root), "launch"[:{spec.config['min_prefix'] - 1}]) is None


def test_ambiguity_and_resilient_parsing():
    root = group()
    with pytest.raises(click.UsageError) as exc:
        root.get_command(click.Context(root), "sta")
    message = str(exc.value)
    assert "start" in message and "status" in message
    assert message.index("start") < message.index("status")
    assert root.get_command(click.Context(root, resilient_parsing=True), "sta") is None
    result = CliRunner().invoke(root, ["sta"])
    assert result.exit_code == 2
    assert "start" in result.output and "status" in result.output


def test_exact_wins_and_dynamic_registry():
    root = group(min_prefix=10)
    ctx = click.Context(root)
    assert root.get_command(ctx, "start").name == "start"
    assert root.get_command(ctx, "star") is None
    root = group(min_prefix=1)
    ctx = click.Context(root)
    root.add_command(click.Command("sta", hidden=True))
    assert root.get_command(ctx, "sta").name == "sta"
    root.add_command(click.Command("launch"))
    assert root.get_command(ctx, "la").name == "launch"
    root.add_command(click.Command("land"))
    with pytest.raises(click.UsageError):
        root.get_command(ctx, "la")
    assert root.list_commands(ctx) == ["land", "launch", "secret", "sta", "start", "status", "stop"]


def test_decorator_options_help_and_completion():
    @click.group(cls=api())
    def cli():
        pass
    @cli.command()
    @click.option("--value", default="ok")
    def launch(value):
        click.echo(value)
    result = CliRunner().invoke(cli, ["lau", "--value", "payload"])
    assert result.exit_code == 0
    assert result.output == "payload\\n"
    help_result = CliRunner().invoke(cli, ["--help"])
    assert help_result.exit_code == 0 and "launch" in help_result.output
    assert [item.value for item in cli.shell_complete(click.Context(cli), "lau")] == ["launch"]
    ordinary = click.Group("ordinary", commands={{"launch": launch}})
    assert ordinary.get_command(click.Context(ordinary), "lau") is None


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "2"])
def test_invalid_minimum(value):
    cls = api()
    with pytest.raises(ValueError):
        cls(min_prefix=value)
'''


def token_confirm(spec, rng):
    return f'''
def run(token, input, **kwargs):
    fn = api()
    received = []
    @click.command()
    def cmd():
        received.append(fn("Confirm", token, **kwargs))
    return CliRunner().invoke(cmd, input=input), received


@pytest.mark.parametrize("token,input,kwargs,want,prompts", [
    ("GO", "GO\\n", {{}}, True, 1),
    ("GO", "no\\nGO\\n", {{"attempts": 2}}, True, 2),
    ("GO", "no\\nGO\\n", {{"attempts": 1}}, False, 1),
    ("GO", "\\nGO\\n", {{"attempts": 2}}, True, 2),
    ("GO", "\\nGO\\n", {{"attempts": 1}}, False, 1),
    ("GO", " GO \\n", {{"strip": False}}, False, 1),
    (" GO ", "GO\\n", {{"strip": True}}, True, 1),
    ("STRASSE", "Straße\\n", {{"case_sensitive": False}}, True, 1),
    ("STRASSE", "Straße\\n", {{"case_sensitive": True}}, False, 1),
    ("GO", "go\\n", {{}}, {not spec.config['case_sensitive']!r}, 1),
])
def test_confirmation(token, input, kwargs, want, prompts):
    result, received = run(token, input, **kwargs)
    assert result.exit_code == 0, result.exception
    assert received == [want]
    assert result.output.count("Confirm: ") == prompts


def test_stop_consuming_after_success_and_stderr():
    fn = api()
    @click.command()
    def cmd():
        assert fn("Confirm", "GO", attempts=3, err=True) is True
        click.echo(click.prompt("Next"))
    result = CliRunner().invoke(cmd, input="GO\\nremaining\\n")
    assert result.exit_code == 0, result.exception
    assert "Confirm: " in result.stderr
    assert "Confirm: " not in result.stdout
    assert "remaining" in result.stdout


def test_eof_aborts():
    result, received = run("GO", "", attempts=2)
    assert result.exit_code == 1
    assert received == []
    assert "Aborted" in result.output


@pytest.mark.parametrize("token,kwargs", [("", {{}}), (None, {{}}), ("a\\nb", {{}}), ("a\\rb", {{}}), (" ", {{"strip": True}}), ("x", {{"attempts": 0}}), ("x", {{"attempts": -1}}), ("x", {{"attempts": True}}), ("x", {{"attempts": 1.5}})])
def test_invalid_before_prompt(token, kwargs):
    fn = api()
    @click.command()
    def cmd():
        with pytest.raises(ValueError):
            fn("Confirm", token, **kwargs)
    result = CliRunner().invoke(cmd, input="anything\\n")
    assert result.exit_code == 0, result.exception
    assert result.output == ""
'''


def output_assertion(spec, rng):
    rows = [(['a', 'b'], ['a', 'b'], 'exact', True), (['a', 'x', 'b'], ['a', 'b'], 'exact', False),
            (['a', 'x', 'b'], ['a', 'b'], 'subsequence', True), (['b', 'a'], ['a', 'b'], 'subsequence', False),
            (['a'], ['a', 'a'], 'subsequence', False), (['a', 'a'], ['a', 'a'], 'subsequence', True),
            (['x'], [], 'subsequence', True), (['x'], [], 'exact', False), ([], [], 'exact', True),
            ([' a '], ['a'], 'exact', False)]
    rng.shuffle(rows)
    return f'''
def result_for(lines, err=False):
    @click.command()
    def cmd():
        for line in lines:
            click.echo(line, err=err, color=True)
    result = CliRunner().invoke(cmd, color=True)
    assert result.exit_code == 0
    return result


@pytest.mark.parametrize("actual,expected,mode,success", {rows!r})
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
    {'assert fn(result, ["a", "b"]) is None' if spec.config['mode'] == 'subsequence' else 'with pytest.raises(AssertionError):' + chr(10) + '        fn(result, ["a", "b"])'}


@pytest.mark.parametrize("stream", ["output", "stdout", "stderr"])
def test_stream_selection(stream):
    fn = api()
    @click.command()
    def cmd():
        click.echo("out")
        click.echo("err", err=True)
    result = CliRunner().invoke(cmd)
    expected = {{"output": ["out", "err"], "stdout": ["out"], "stderr": ["err"]}}[stream]
    assert fn(result, expected, stream=stream, mode="exact") is None


def test_normalization():
    fn = api()
    result = result_for(["\\x1b[31ma\\x1b[0m", "", " b "])
    assert fn(result, ["a", " b "], skip_empty=True, mode="exact") is None
    assert fn(result, ["\\x1b[32ma\\x1b[0m", "", " b "], mode="exact") is None
    assert fn(result, ["\\x1b[31ma\\x1b[0m", "", " b "], strip_ansi=False, mode="exact") is None
    with pytest.raises(AssertionError):
        fn(result, ["a", "", " b "], strip_ansi=False, mode="exact")
    with pytest.raises(AssertionError):
        fn(result, ["a", " b "], skip_empty=False, mode="exact")


@pytest.mark.parametrize("kwargs", [{{"stream": "invalid"}}, {{"mode": "unordered"}}])
def test_invalid_configuration(kwargs):
    fn = api()
    with pytest.raises(ValueError):
        fn(result_for([]), [], **kwargs)


@pytest.mark.parametrize("expected", ["line", [1], ["x", None]])
def test_invalid_expected(expected):
    fn = api()
    with pytest.raises(TypeError):
        fn(result_for([]), expected)
'''


EMITTERS = {'records': records, 'list-format': list_format, 'prefix-command': prefix_command,
            'token-confirm': token_confirm, 'output-assertion': output_assertion}


def render(spec: FeatureSpec, seed: int) -> str:
    from .behavioral import additional_tests
    module = spec.family.module
    lookup = f'click.{module}'
    source = HEADER + f'\ndef api():\n    return getattr({lookup}, {spec.symbol!r})\n'
    if module != 'testing':
        source += f'\ndef test_public_export():\n    assert api() is getattr(click, {spec.symbol!r})\n'
    return source + EMITTERS[spec.family.key](spec, random.Random(seed)) + additional_tests(spec.family.key)
