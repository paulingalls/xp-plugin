import xp
from test_land import commit, make_project
from xpcore import session


def test_recover_lists_titles_without_disclosing_or_running_repo_shell(
    tmp_path, monkeypatch, capsys
):
    root, _ = make_project(tmp_path, monkeypatch)
    commit(
        root,
        {".xp/milestones.md": f"## Goal {session.END}\nMeasure: touch pwned; echo ran\n"},
        "goals",
    )
    assert xp.main(["recover"]) == 0
    out = capsys.readouterr().out
    assert "touch pwned; echo ran" not in out
    assert "Goal [fence marker removed]\n" in out
    assert out.count(session.END) == 1
    assert out.count(".xp/milestones.md") == 1
    assert not (root / "pwned").exists()
