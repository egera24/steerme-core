"""The log: levels, one line per entry, one file per month, and no secrets."""

from __future__ import annotations

import subprocess
import sys

import pytest
from samples import SECRETS, kind_of, planted

from steerme import cli, log


def text() -> str:
    return "".join(p.read_text(encoding="utf-8") for p in log.files())


@pytest.mark.parametrize("kind", SECRETS)
def test_a_planted_secret_never_reaches_the_file(kind):
    log.warn(f"before {planted(kind)} after")
    assert SECRETS[kind] not in text() and f"[SECRET masked: {kind_of(kind)}]" in text()
    assert "before" in text() and "after" in text()


@pytest.mark.parametrize("harmless", [
    "call ok: fast-cheap (claude, claude-haiku-5-5), 12 s, tokens 4 in, 1317 out",
    "commit 58c18d0f2b7e4a9d8c6b5a4f3e2d1c0b9a8f7e6d on steer/LAB-12",
    "see https://github.com/owner/repo/pull/3 and C:/Users/me/task-list-of-things",
])
def test_ordinary_text_is_left_alone(harmless):
    log.info(harmless)
    assert harmless in text()


def test_an_entry_is_always_one_line():
    log.info("first\nsecond\r\n\x1b[31mred\u2028end")
    assert len(text().splitlines()) == 1 and "first second" in text() and "\x1b" not in text()


def test_a_filter_shows_a_level_and_everything_above_it():
    log.info("all fine")
    log.warn("look here", change="LAB-1")
    log.error("broken", change="LAB-10")
    assert len(log.read()) == 3
    assert [line.split()[1] for line in log.read(level="WARN")] == ["WARN", "ERROR"]
    assert [line.split()[-1] for line in log.read(change="lab-1")] == ["here"]  # not LAB-10
    assert log.read(last=1)[0].endswith("broken")


def test_a_year_of_months_is_kept(steer_home):
    folder = steer_home / "logs"
    folder.mkdir(parents=True)
    old = [folder / f"steer-2024-{month:02}.log" for month in range(1, 13)]
    for path in old:
        path.write_text("2024-01-01T00:00:00+00:00 INFO  - old\n", encoding="utf-8")
    (folder / "mine.txt").write_text("not a log")
    log.info("new")
    assert len(log.files()) == 12 and not old[0].exists() and old[1].exists() and (folder / "mine.txt").exists()
    assert log.read()[0].endswith("old") and log.read()[-1].endswith("new")


def test_several_windows_can_write_at_once(steer_home):
    code = "from steerme import log\nfor i in range(60): log.info(f'entry {i} ' + 'x' * 200)"
    writers = [subprocess.Popen([sys.executable, "-c", code]) for _ in range(5)]
    assert [w.wait() for w in writers] == [0] * 5
    lines = text().splitlines()
    assert len(lines) == 300 and all(line.endswith("x" * 200) and " entry " in line for line in lines)


def test_a_log_that_cannot_be_written_stops_nothing(steer_home, capsys):
    steer_home.mkdir()
    (steer_home / "logs").write_text("a file where the folder should be")
    log.error("lost")
    assert "could not write the log" in capsys.readouterr().err


def test_steer_log(capsys):
    cli.main(["log"])
    assert "nothing" in capsys.readouterr().out
    log.info("quiet")
    log.error("loud")
    cli.main(["log", "--level", "error"])
    out = capsys.readouterr().out
    assert "loud" in out and "quiet" not in out


def test_the_log_can_be_read_when_the_database_cannot(steer_home, capsys):
    log.error("the reason")
    (steer_home / "steer.db").write_text("this is not a database, and it is long enough to be noticed as one" * 20)
    with pytest.raises(SystemExit):
        cli.main(["changes"])
    cli.main(["log"])
    out = capsys.readouterr().out
    assert "the reason" in out and "database" in out
