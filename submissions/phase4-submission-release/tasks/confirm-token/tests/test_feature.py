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
    return getattr(click.termui, 'confirm_token')

def test_public_export():
    assert api() is getattr(click, 'confirm_token')

def run(token, input, **kwargs):
    fn = api()
    received = []
    @click.command()
    def cmd():
        received.append(fn("Confirm", token, **kwargs))
    return CliRunner().invoke(cmd, input=input), received


@pytest.mark.parametrize("token,input,kwargs,want,prompts", [
    ("GO", "GO\n", {}, True, 1),
    ("GO", "no\nGO\n", {"attempts": 2}, True, 2),
    ("GO", "no\nGO\n", {"attempts": 1}, False, 1),
    ("GO", "\nGO\n", {"attempts": 2}, True, 2),
    ("GO", "\nGO\n", {"attempts": 1}, False, 1),
    ("GO", " GO \n", {"strip": False}, False, 1),
    (" GO ", "GO\n", {"strip": True}, True, 1),
    ("STRASSE", "Straße\n", {"case_sensitive": False}, True, 1),
    ("STRASSE", "Straße\n", {"case_sensitive": True}, False, 1),
    ("GO", "go\n", {}, False, 1),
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
    result = CliRunner().invoke(cmd, input="GO\nremaining\n")
    assert result.exit_code == 0, result.exception
    assert "Confirm: " in result.stderr
    assert "Confirm: " not in result.stdout
    assert "remaining" in result.stdout


def test_eof_aborts():
    result, received = run("GO", "", attempts=2)
    assert result.exit_code == 1
    assert received == []
    assert "Aborted" in result.output


@pytest.mark.parametrize("token,kwargs", [("", {}), (None, {}), ("a\nb", {}), ("a\rb", {}), (" ", {"strip": True}), ("x", {"attempts": 0}), ("x", {"attempts": -1}), ("x", {"attempts": True}), ("x", {"attempts": 1.5})])
def test_invalid_before_prompt(token, kwargs):
    fn = api()
    @click.command()
    def cmd():
        with pytest.raises(ValueError):
            fn("Confirm", token, **kwargs)
    result = CliRunner().invoke(cmd, input="anything\n")
    assert result.exit_code == 0, result.exception
    assert result.output == ""

def test_exhaustion_and_combined_normalization():
    result, received = run(" GO ", "bad\nwrong\nGO\n", attempts=2, strip=True)
    assert result.exit_code == 0 and received == [False]
    assert result.output.count("Confirm: ") == 2
    result, received = run(" STRASSE ", " Straße \n", strip=True, case_sensitive=False)
    assert result.exit_code == 0 and received == [True]
