"""One runner per change."""

from __future__ import annotations

import subprocess
import sys

import pytest

from steerme import lock


def test_a_change_can_be_locked_once(tmp_path):
    with lock.change_lock("LAB-1"):
        with pytest.raises(lock.Busy, match="LAB-1"), lock.change_lock("LAB-1"):
            pass
        with lock.change_lock("LAB-2"):  # other changes stay free
            pass
    with lock.change_lock("LAB-1"):  # released afterwards
        pass


def test_a_dead_process_does_not_keep_its_lock(tmp_path):
    code = "import os\nfrom steerme import lock\nlock.change_lock('LAB-1').__enter__()\nos._exit(1)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 1
    with lock.change_lock("LAB-1"):
        pass
