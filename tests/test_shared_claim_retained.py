import subprocess

import xp
from test_records import refused, repo, state  # noqa: F401
from test_shared import CARD, plan
from xpcore import cards


def test_claim_retained_card_names_full_text_holder_without_writes(repo, monkeypatch, capsys):  # noqa: F811
    plan("## Sprint 1\n" + CARD + "Do: keep the full instructions local\n")
    assert xp.main(["card", "publish", "free-share"]) == 0
    issue = state(repo)["issues"][0]
    context = next(line for line in issue["body"].splitlines() if line.startswith("Context:"))
    publishing_owner = context.removeprefix("Context: local to ")
    assert context == f"Context: local to {publishing_owner}"
    assert "private local detail" not in issue["body"]
    assert "Do:" not in issue["body"]
    assert issue["labels"] == [{"name": "card"}]

    subprocess.run(["git", "clone", "-q", str(repo / "r"), str(repo / "second")], check=True)
    monkeypatch.chdir(repo / "second")
    monkeypatch.setenv("XP_DATA", str(repo / "second-data"))
    plan("unrelated sentinel text\n")
    before = cards.plan_path().read_bytes()
    snapshot = state(repo)

    error = refused(capsys, ["card", "claim", "224"])
    assert f"{publishing_owner} holds the card's full text" in error
    assert cards.plan_path().read_bytes() == before
    after = state(repo)
    assert after["issues"] == snapshot["issues"]
    assert after["labels"] == snapshot["labels"]
    assert [call[0] for call in after["calls"][len(snapshot["calls"]) :]] == [
        ["issue", "view", "224", "--json", "body,labels"]
    ]
