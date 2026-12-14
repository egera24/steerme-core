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


def test_the_caps_are_in_tokens_and_a_leftover_dollar_cap_is_ignored(tmp_path):
    (tmp_path / ".steer.yaml").write_text("caps: {tokens: 5000, usd: 3.0}\n")
    caps = config.load_project("demo", "o/r", tmp_path).caps
    assert caps.tokens == 5000 and not hasattr(caps, "usd")


def test_the_token_cap_is_unlimited_unless_a_number_is_set(tmp_path):
    assert config.Caps().tokens is None
    (tmp_path / ".steer.yaml").write_text("caps: {tokens: unlimited, rounds: 2}\n")
    caps = config.load_project("demo", "o/r", tmp_path).caps
    assert caps.tokens is None and caps.rounds == 2
