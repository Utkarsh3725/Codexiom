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
    return getattr(click.core, 'PrefixGroup')

def test_public_export():
    assert api() is getattr(click, 'PrefixGroup')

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
    assert root.get_command(click.Context(root), "l") is None
    assert root.get_command(click.Context(root), "launch"[:2]) is command
    assert root.get_command(click.Context(root), "launch"[:1]) is None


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
    assert result.output == "payload\n"
    help_result = CliRunner().invoke(cli, ["--help"])
    assert help_result.exit_code == 0 and "launch" in help_result.output
    assert [item.value for item in cli.shell_complete(click.Context(cli), "lau")] == ["launch"]
    ordinary = click.Group("ordinary", commands={"launch": launch})
    assert ordinary.get_command(click.Context(ordinary), "lau") is None


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "2"])
def test_invalid_minimum(value):
    cls = api()
    with pytest.raises(ValueError):
        cls(min_prefix=value)

@pytest.mark.parametrize("minimum", [1, 2, 3])
def test_minimum_boundary(minimum):
    root = api()("tool", min_prefix=minimum)
    command = click.Command("launch")
    root.add_command(command)
    ctx = click.Context(root)
    assert root.get_command(ctx, "launch"[:minimum-1]) is None
    assert root.get_command(ctx, "launch"[:minimum]) is command
