import pytest
from conftest import sh

from steerme.worktree import Worktree, git, taken_numbers


def test_commit_diff_push_and_remove(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "LAB-7")
    cwd = wt.prepare()
    assert wt.commit_all("nothing yet") is False

    (cwd / "app.py").write_text("X = 2\n")
    assert wt.commit_all("change") is True
    assert wt.diff_names() == [("M", "app.py")]
    assert "+X = 2" in wt.diff()

    wt.push()
    assert "steer/LAB-7" in git(repo, "ls-remote", "--heads", "origin")
    wt.remove()
    assert not cwd.exists()


def test_prepare_reuses_existing_work(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "LAB-7")
    (wt.prepare() / "half-done.py").write_text("pass\n")
    assert (wt.prepare() / "half-done.py").exists()


def test_the_branch_and_the_folder_are_named_after_the_full_change_id(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "LAB-12")
    cwd = wt.prepare()
    assert wt.branch == "steer/LAB-12" and cwd == tmp_path / "wt" / "LAB-12"
    assert git(cwd, "branch", "--show-current").strip() == "steer/LAB-12"


# --- ids that are already used somewhere (question 14) --------------------------------------------------------------

def test_nothing_is_taken_in_a_fresh_project(repo):
    assert taken_numbers(repo, "LAB", "main") == set()


def test_a_local_branch_takes_its_number(repo):
    sh(repo, "git", "branch", "steer/LAB-3")
    assert taken_numbers(repo, "LAB", "main") == {3}


def test_a_branch_only_on_github_takes_its_number(repo, tmp_path):
    sh(repo, "git", "push", "origin", "main:refs/heads/steer/LAB-5")  # the database was lost, the branch is not local
    assert taken_numbers(repo, "LAB", "main") == {5}


def test_a_steer_folder_on_the_base_branch_takes_its_number(repo):
    (repo / ".steer" / "LAB-2").mkdir(parents=True)
    (repo / ".steer" / "LAB-2" / "charter.md").write_text("done\n")
    sh(repo, "git", "add", ".")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "merged change")
    sh(repo, "git", "push", "origin", "main")
    assert taken_numbers(repo, "LAB", "main") == {2}


def test_other_projects_and_other_names_do_not_count(repo):
    sh(repo, "git", "branch", "steer/OTHER-4")
    sh(repo, "git", "branch", "steer/LAB-x")
    sh(repo, "git", "branch", "feature/LAB-6")
    assert taken_numbers(repo, "LAB", "main") == set()


def test_every_place_adds_up(repo):
    sh(repo, "git", "branch", "steer/LAB-1")
    sh(repo, "git", "push", "origin", "main:refs/heads/steer/LAB-2")
    assert taken_numbers(repo, "LAB", "main") == {1, 2}


def test_an_unreachable_origin_is_an_error_not_a_guess(repo, tmp_path):
    sh(repo, "git", "remote", "set-url", "origin", str(tmp_path / "nowhere.git"))
    with pytest.raises(ValueError, match="cannot reach origin"):
        taken_numbers(repo, "LAB", "main")


# --- dropping an early change ----------------------------------------------------------------------------------------

def test_drop_removes_the_folder_and_the_local_branch(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "LAB-4")
    cwd = wt.prepare()
    wt.drop()
    assert not cwd.exists()
    assert git(repo, "branch", "--list", "steer/LAB-4").strip() == ""


def test_drop_removes_the_branch_on_github_too(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "LAB-4")
    (wt.prepare() / "note.md").write_text("x\n")
    wt.commit_all("a stage file")
    wt.push()
    wt.drop()
    assert "steer/LAB-4" not in git(repo, "ls-remote", "--heads", "origin")


def test_drop_works_when_there_is_nothing_left_to_remove(repo, tmp_path):
    Worktree(repo, tmp_path / "wt", "LAB-4").drop()  # no folder, no branch, nothing pushed


def test_drop_leaves_other_changes_alone(repo, tmp_path):
    keep, gone = Worktree(repo, tmp_path / "wt", "LAB-1"), Worktree(repo, tmp_path / "wt", "LAB-10")
    kept = keep.prepare()
    gone.prepare()
    gone.drop()
    assert kept.exists() and git(repo, "branch", "--list", "steer/LAB-1").strip()


def test_drop_refuses_when_worktree_folder_could_not_be_removed(repo, tmp_path, monkeypatch):
    wt = Worktree(repo, tmp_path / "wt", "LAB-9")
    wt.prepare()
    monkeypatch.setattr(wt, "remove", lambda: None)  # simulates a locked folder on Windows
    with pytest.raises(RuntimeError, match="could not remove worktree"):
        wt.drop()
    assert git(repo, "branch", "--list", "steer/LAB-9").strip()
