import pytest
import xp
from test_land import git
from test_retro import released


@pytest.mark.parametrize("identifier", ["..", "."])
def test_retro_refuses_scratch_escape(tmp_path, monkeypatch, fake_retro, capsys, identifier):
    root, data, folder = released(tmp_path, monkeypatch)
    git(root, "remote", "remove", "origin")
    plan = data / "plan.md"
    plan.write_text(plan.read_text() + f"\n#### {identifier} — unsafe   [planned]\n")
    sibling = data / "scratch/other/output"
    sibling.parent.mkdir(parents=True)
    sibling.write_bytes(b"keep\x00")
    previous = {path: path.read_bytes() for path in (plan, folder / "release.json", sibling)}

    assert xp.main(["retro", "1"]) == 1
    assert "scratch target must be a direct child" in capsys.readouterr().err
    assert {path: path.read_bytes() for path in previous} == previous
