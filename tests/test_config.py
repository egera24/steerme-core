from steerme import config


def test_load_reads_each_projects_own_settings(tmp_path):
    clone = tmp_path / "clone"
    clone.mkdir()
    (clone / ".steer.yaml").write_text("base: dev\nchecks:\n  - {name: t, run: pytest}\ncaps: {rounds: 2}\n")
    path = tmp_path / "steer.config.yaml"
    path.write_text(f"worktree_root: {(tmp_path / 'wt').as_posix()}\n"
                    f"projects:\n  - {{name: demo, repo: o/r, clone: {clone.as_posix()}}}\n")
    cfg = config.load(path)
    project = cfg.projects[0]
    assert cfg.worktree_root == tmp_path / "wt"
    assert project.base == "dev" and project.checks[0].run == "pytest" and project.caps.rounds == 2
