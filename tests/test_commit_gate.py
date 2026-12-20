"""Runs a real `git commit` through the hook, with a local stand in for Ollama."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import cli

SRC = Path(__file__).resolve().parent.parent / "src" / "council"
MODEL = "qwen2.5:3b"


@pytest.fixture
def ollama():
    """Serves `server.reply` as every model answer, streamed the way Ollama does."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _send(self, *objects):
            body = b"".join(json.dumps(o).encode() + b"\n" for o in objects)
            self.send_response(200)
            self.send_header("content-type", "application/x-ndjson")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._send({"models": [{"name": MODEL, "model": MODEL, "size": 1}]})

        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length", 0)))
            text = self.server.reply
            done = {"model": MODEL, "done": True, "done_reason": "stop", "prompt_eval_count": 1, "eval_count": 1}
            self._send({"model": MODEL, "done": False, "response": text, "message": {"role": "assistant", "content": text}},
                       {**done, "response": "", "message": {"role": "assistant", "content": ""}})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def commit(tmp_path, ollama, code="def add(a, b):\n    return a + b\n"):
    env = {**os.environ, "OLLAMA_API_BASE": f"http://127.0.0.1:{ollama.server_address[1]}", "NO_PROXY": "127.0.0.1",
           "COUNCIL_DB_PATH": str(tmp_path / "c.db"), "COUNCIL_METRICS_FILE": str(tmp_path / "m.jsonl"),
           "GIT_CONFIG_GLOBAL": os.devnull, "PYTHONIOENCODING": "utf-8"}
    repo = tmp_path / "repo"
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], env=env, capture_output=True, text=True, timeout=120)
    subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{SRC / "cli.py"}" check_diff --model {MODEL}\n')
    hook.chmod(0o755)
    (repo / "app.py").write_text(code)
    git("add", "app.py")
    return git("commit", "-m", "change")


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX hook script")
class TestRealCommit:
    def test_approved_change_is_committed(self, tmp_path, ollama):
        ollama.reply = json.dumps({"verdict": "APPROVE", "risk_score": 1, "confidence": 9, "action_items": []})
        result = commit(tmp_path, ollama)
        assert result.returncode == 0, result.stderr

    def test_unreadable_review_blocks_the_commit(self, tmp_path, ollama):
        ollama.reply = "Looks broadly reasonable to me."
        result = commit(tmp_path, ollama)
        assert result.returncode != 0
        assert "NOT reviewed" in result.stderr

    def test_rejected_change_is_blocked(self, tmp_path, ollama):
        ollama.reply = json.dumps({"verdict": "BLOCK", "risk_score": 9, "confidence": 9, "action_items": ["no"]})
        assert commit(tmp_path, ollama).returncode != 0


def findings(line, path="app.py"):
    return cli._static_diff_findings(f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -0,0 +1 @@\n+{line}\n")


@pytest.mark.parametrize("line", ["model.eval()", "m = pattern.exec(line)", "df.eval('a + b')", "def eval(self):", "function exec(x) {"])
def test_harmless_methods_are_not_flagged(line):
    assert findings(line) == []


@pytest.mark.parametrize("line", ["eval(x)", "y = eval (x)", "exec(code)", "builtins.eval(x)", "child_process.exec(cmd)", "window.eval(x)", "++eval(x)"])
def test_dangerous_calls_are_still_flagged(line):
    assert len(findings(line)) == 1


def test_prose_files_may_mention_dangerous_calls():
    assert findings("Never call eval() or os.system() on input.", "docs/guide.md") == []


def test_code_after_a_prose_file_is_still_checked():
    diff = ("diff --git a/a.md b/a.md\n+++ b/a.md\n@@ -0,0 +1 @@\n+eval()\n"
            "diff --git a/b.py b/b.py\n+++ b/b.py\n@@ -0,0 +1 @@\n+eval(x)\n")
    assert len(cli._static_diff_findings(diff)) == 1
