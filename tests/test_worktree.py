from steerme.worktree import Worktree, git


def test_commit_diff_push_and_remove(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "demo", 7)
    cwd = wt.prepare()
    assert wt.commit_all("nothing yet") is False

    (cwd / "app.py").write_text("X = 2\n")
    assert wt.commit_all("change") is True
    assert wt.diff_names() == [("M", "app.py")]
    assert "+X = 2" in wt.diff()

    wt.push()
    assert "steer/7" in git(repo, "ls-remote", "--heads", "origin")
    wt.remove()
    assert not cwd.exists()


def test_prepare_reuses_existing_work(repo, tmp_path):
    wt = Worktree(repo, tmp_path / "wt", "demo", 7)
    (wt.prepare() / "half-done.py").write_text("pass\n")
    assert (wt.prepare() / "half-done.py").exists()
