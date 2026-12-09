"""Running a command so that nothing it started stays behind."""

from __future__ import annotations

import os
import sys
import time

import pytest

from steerme import proc

# A child that starts its own child, which would leave a mark two seconds later.
SPAWN = ("import subprocess, sys, time; "
         "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(2); open(\"late.txt\", \"w\")']); ")


def py(code: str) -> list[str]:
    return [sys.executable, "-c", code]


def test_output_and_exit_code(tmp_path):
    done = proc.run(py("import sys; print(sys.stdin.read()); sys.exit(3)"), tmp_path, 30, stdin="hello")
    assert (done.code, done.stdout.strip(), done.timed_out) == (3, "hello", False)


def test_a_time_limit_stops_the_grandchildren_too(tmp_path):
    started = time.monotonic()
    done = proc.run(py(SPAWN + "time.sleep(30)"), tmp_path, 0.8)
    assert done.timed_out and time.monotonic() - started < 10
    time.sleep(3)
    assert not (tmp_path / "late.txt").exists()


def test_nothing_survives_a_finished_command(tmp_path):
    assert proc.run(py(SPAWN), tmp_path, 30).code == 0
    time.sleep(3)
    assert not (tmp_path / "late.txt").exists()


def test_a_shell_command_can_be_run(tmp_path):
    assert proc.run("echo hi", tmp_path, 30, shell=True).stdout.strip() == "hi"


@pytest.mark.skipif(os.name != "nt", reason="job objects are a Windows thing")
def test_a_child_cannot_ask_to_leave(tmp_path):
    """Git's shell asks to leave the job whenever the job permits it; an agent's commands run in that shell."""
    leave = ("import subprocess, sys, time; "
             "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(2); open(\"late.txt\", \"w\")'], "
             "creationflags=0x01000000); time.sleep(30)")
    proc.run(py(leave), tmp_path, 0.8)
    time.sleep(3)
    assert not (tmp_path / "late.txt").exists()

