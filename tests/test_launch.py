import io
import json
import os
import subprocess
import sys

import pytest
from xpcore import config, launch

CLAUDE_KEYS = (
    "CLAUDE_ENV_FILE",
    "BASH_DEFAULT_TIMEOUT_MS",
    "BASH_MAX_TIMEOUT_MS",
    "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS",
)

FAKE_CLAUDE = """\
import json, os, sys
prompt = sys.stdin.read()
print(json.dumps({"type": "system", "subtype": "init", "session_id": "sess-1"}), flush=True)
print("not json", flush=True)
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text"}]}}), flush=True)
env = sorted(k for k in os.environ if k in ("XP_ROLE", "XP_STORY_ID", "XP_HARNESS", "XP_AGENT"))
if prompt != "silent":
    print(json.dumps({"type": "result", "num_turns": 2, "duration_ms": 3000,
                      "total_cost_usd": 0.5, "result": json.dumps([prompt, env])}))
"""
FAKE_CODEX = """\
import json, os, sys
prompt = sys.stdin.read()
print(json.dumps({"type": "thread.started", "thread_id": "th-1"}), flush=True)
env = {k: v for k, v in os.environ.items() if k in %r}
for text in ("draft", json.dumps([prompt, sys.argv[1:], env])):
    item = {"type": "agent_message", "text": text}
    print(json.dumps({"type": "item.completed", "item": item}), flush=True)
""" % (CLAUDE_KEYS,)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / ".xp").mkdir(parents=True)
    (root / ".xp" / "config.yml").write_text(
        "roles:\n  executor: claude/sonnet/high\n  reviewer: codex/gpt-6\n"
    )
    for args in (["init", "-q", "-b", "main"], ["add", "-A"]):
        subprocess.run(["git", *args], cwd=root, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm", "i"],
        cwd=root,
        check=True,
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("claude", FAKE_CLAUDE), ("codex", FAKE_CODEX)):
        (bin_dir / name).write_text(f"#!{sys.executable}\n{body}")
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("XP_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(root)
    return root


def test_claude_argv():
    argv = launch.agent_argv("claude", "opus", "high")
    assert argv[:2] == ["claude", "-p"] and "--dangerously-skip-permissions" in argv
    assert "--plugin-dir" not in argv  # the bundle carries the prose; the hook stays silent
    assert argv[argv.index("--output-format") + 1] == "stream-json" and "--verbose" in argv
    assert argv[-4:] == ["--model", "opus", "--effort", "high"]
    assert "--effort" not in launch.agent_argv("claude", "opus", "")


def test_codex_argv(tmp_path, monkeypatch):
    monkeypatch.setenv("XP_DATA", str(tmp_path))
    argv = launch.agent_argv("codex", "gpt-6", "medium")
    joined = " ".join(argv)
    assert "shell_environment_policy" not in joined
    assert f"--sandbox danger-full-access --add-dir {tmp_path}" in joined
    assert "-m gpt-6 --effort medium" in joined and argv[-1] == "-"
    assert "model_reasoning_effort" not in joined
    no_effort = launch.agent_argv("codex", "m", "", "workspace-write")
    assert "workspace-write" in launch.sandbox_line(no_effort)
    assert "--effort" not in no_effort and "model_reasoning_effort" not in " ".join(no_effort)
    assert launch.sandbox_line(launch.agent_argv("claude", "m", "")) == ""


def test_codex_widening_only_for_linked_worktrees(project, tmp_path):
    assert launch.codex_widening(project) == []
    tree = tmp_path / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "s", str(tree)], cwd=project, check=True)
    common = (project / ".git").resolve()
    # Codex write-protects a worktree's own git dir unless it is granted by name.
    granted = ["--add-dir", str(common), "--add-dir", str(common / "worktrees" / "wt")]
    assert launch.codex_widening(tree) == granted


def test_parsers():
    echo, result = launch.parse_claude('{"type":"result","is_error":true,"num_turns":1}')
    assert echo == "[result] error 1 turns" and result["is_error"]
    assert launch.parse_claude("plain text") == (None, None)
    echo, result = launch.parse_codex('{"type":"item.completed","item":{"type":"reasoning"}}')
    assert echo == "[item.completed] reasoning" and result is None


def test_tee_survives_a_failing_log(tmp_path):
    class Broken(io.StringIO):
        def write(self, text):
            raise OSError("disk full")

    out = []
    lines = ['{"type":"system","session_id":"s"}\n', '{"type":"result","result":"done"}\n']
    result = launch.tee(lines, Broken(), out.append, "claude", tmp_path)
    assert result["result"] == "done"
    assert out[0].startswith("warning: log write failed") and out[-1].startswith("[result] ok")


def test_missing_harness_names_the_install(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert "npm i -g @openai/codex" in launch.missing_harness("codex")


def test_run_agent_claude_streams_tees_and_returns_result(project, tmp_path, capsys):
    proc = launch.run_agent("executor", "do the thing", project, "story-007-executor")
    assert proc.returncode == 0
    prompt, env = json.loads(proc.stdout)
    assert prompt == "do the thing"
    assert env == [
        "XP_AGENT"
    ]  # session-start reads it to stay silent; the bundle carries the prose
    out = capsys.readouterr().out
    assert "[system] init" in out and "[result] ok 2 turns 3s $0.50" in out
    log = (tmp_path / "data" / "logs" / "story-007-executor.log").read_text()
    assert log.startswith("===== story-007-executor executor claude/sonnet")
    assert "not json\n" in log and log.count("transcript: ") == 1
    assert "sess-1.jsonl" in log


def test_run_agent_without_result_fails(project):
    proc = launch.run_agent("executor", "silent", project, "story-007-executor")
    assert proc.returncode == 1 and proc.stdout == "" and "story-007-executor.log" in proc.stderr


@pytest.mark.parametrize("inherited", [False, True])
def test_claude_role_shell_env(project, tmp_path, monkeypatch, inherited):
    for key in CLAUDE_KEYS:
        monkeypatch.delenv(key, raising=False)
    if inherited:
        sentinel = tmp_path / "parent env.sh"
        sentinel.write_text("")
        monkeypatch.setenv("CLAUDE_ENV_FILE", str(sentinel))
        monkeypatch.setenv("BASH_DEFAULT_TIMEOUT_MS", "12345")
        monkeypatch.setenv("BASH_MAX_TIMEOUT_MS", "67890")
    (tmp_path / "bin" / "claude").write_text(
        f"#!{sys.executable}\n"
        + r'''
import json, os, signal, subprocess, sys
sys.stdin.read()
shell = subprocess.Popen(["bash", "-c", """
if [ -n "$CLAUDE_ENV_FILE" ]; then . "$CLAUDE_ENV_FILE"; fi
cat <<'E'
heredoc
E
printf 'pipe\\n' | cat
cat
printf 'complete\\n'
"""], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True)
try:
    shell.wait(timeout=5)
    status = "eof"
except subprocess.TimeoutExpired:
    status = "timeout"
    os.killpg(shell.pid, signal.SIGKILL)
    shell.wait()
finally:
    shell.stdin.close()
output = shell.stdout.read()
shell.stdout.close()
result = [status, shell.returncode, output, os.environ.get("CLAUDE_ENV_FILE"),
          os.environ.get("BASH_DEFAULT_TIMEOUT_MS"), os.environ.get("BASH_MAX_TIMEOUT_MS")]
print(json.dumps({"type": "result", "result": json.dumps(result)}))
'''
    )
    proc = launch.run_agent("executor", "probe", project, "shell-env")
    result = json.loads(proc.stdout)
    assert result[:3] == ["eof", 0, "heredoc\npipe\ncomplete\n"]
    assert result[3] == str(config.plugin_root() / "scripts" / "role-env.sh")
    assert result[4:] == (["12345", "67890"] if inherited else ["3600000", "14400000"])


def test_run_agent_codex_takes_last_message_and_widens(project, tmp_path, capsys, monkeypatch):
    for key in CLAUDE_KEYS:
        monkeypatch.delenv(key, raising=False)
    tree = tmp_path / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "s", str(tree)], cwd=project, check=True)
    proc = launch.run_agent("reviewer", "look", tree, "x")
    prompt, argv, env = json.loads(proc.stdout)
    assert env == {}
    assert proc.returncode == 0 and prompt == "look"
    common = (project / ".git").resolve()
    assert argv[-5:-1] == ["--add-dir", str(common), "--add-dir", str(common / "worktrees/wt")]
    assert argv[-1] == "-"
    assert "codex sandbox: danger-full-access" in capsys.readouterr().err
    assert "(not written yet)" in (tmp_path / "data" / "logs" / "x.log").read_text()


def test_run_agent_survives_bytes_that_are_not_utf8(project, tmp_path):
    (tmp_path / "bin" / "claude").write_text(
        f"#!{sys.executable}\nimport sys\nsys.stdin.read()\n"
        "sys.stdout.buffer.write(b'tool output \\xff\\xfe\\n')\n"
        """print('{"type": "result", "result": "done"}')\n"""
    )
    proc = launch.run_agent("executor", "go", project, "bad-bytes")
    assert proc.returncode == 0 and proc.stdout == "done"
