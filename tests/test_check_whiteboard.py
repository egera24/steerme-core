import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "check_whiteboard", Path(__file__).parent.parent / "scripts" / "check_whiteboard.py"
)
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)


def shape(text, w=200, h=100, **extra):
    return {"type": "shape", "kind": "rounded", "size": "body", "w": w, "h": h, "text": text, **extra}


def test_short_text_fits():
    assert cw.check_element(shape("**Charter**\ngoal, scope")) is None


def test_long_text_overflows_height():
    long = "word " * 80
    assert "needs about" in cw.check_element(shape(long, h=84))


def test_wrapping_counts_lines():
    assert cw.wrapped_lines("aaaa bbbb cccc", width=90, size=15) == 2


def test_container_title_too_wide():
    el = {"type": "container", "w": 100, "text": "A very long section title indeed"}
    assert cw.check_element(el)


def test_load_reads_db_list_lines(tmp_path):
    f = tmp_path / "e.jsonl"
    f.write_text(json.dumps({"id": "e1", "data": shape("hi")}) + "\n", encoding="utf-8")
    assert cw.load(f)[0]["id"] == "e1"
