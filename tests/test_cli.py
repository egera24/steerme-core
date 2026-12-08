import pytest

from steerme import __version__, cli


def test_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0 and __version__ in capsys.readouterr().out


def test_no_arguments_explains_the_rebuild(capsys):
    cli.main([])
    assert "docs/roadmap" in capsys.readouterr().out


def test_old_runner_commands_are_gone():
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["run"])
    assert exit_info.value.code != 0
