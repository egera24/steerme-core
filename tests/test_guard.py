from steerme import guard

TP = ["tests/", "test_"]
PROT = [".github/", ".steer.yaml"]


def diff_adding(path: str, line: str) -> str:
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1,2 @@\n+{line}\n"


def test_clean_change_with_test_passes():
    names = [("M", "src/app.py"), ("A", "tests/test_app.py")]
    assert guard.check(names, diff_adding("tests/test_app.py", "def test_x(): pass"), PROT, TP) == []


def test_code_without_test_fails():
    problems = guard.check([("M", "src/app.py")], "", PROT, TP)
    assert any("no test" in p for p in problems)


def test_docs_only_needs_no_test():
    assert guard.check([("M", "README.md"), ("A", "docs/how.md")], "", PROT, TP) == []


def test_deleted_test_fails():
    names = [("M", "src/app.py"), ("D", "tests/test_old.py"), ("M", "tests/test_app.py")]
    assert any("deletes test" in p for p in guard.check(names, "", PROT, TP))


def test_added_skip_fails():
    names = [("M", "src/app.py"), ("M", "tests/test_app.py")]
    diff = diff_adding("tests/test_app.py", "@pytest.mark.skip(reason='flaky')")
    assert any("adds a skip" in p for p in guard.check(names, diff, PROT, TP))


def test_protected_path_fails():
    names = [("M", ".github/workflows/ci.yml"), ("M", "tests/test_app.py")]
    assert any("protected" in p for p in guard.check(names, "", PROT, TP))
