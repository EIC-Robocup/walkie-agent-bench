"""The API backend against a small fake server: no network, no key."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from walkie_bench import backends
from walkie_bench.backends import ChatAPI, make_backend


@pytest.fixture
def server():
    """Replies with `server.script` (status, body) in turn, then echoes the last message."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            httpd.seen.append((body, dict(self.headers)))
            status, reply = httpd.script.pop(0) if httpd.script else (
                200, {"choices": [{"message": {"content": body["messages"][-1]["content"]}}],
                      "usage": {"prompt_tokens": 10, "completion_tokens": 2, "cost": 0.5}})
            data = json.dumps(reply).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    httpd.seen, httpd.script = [], []
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    httpd.url = f"http://127.0.0.1:{httpd.server_port}/v1"
    yield httpd
    httpd.shutdown()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(backends.time, "sleep", lambda s: None)


def chats(*texts):
    return [[{"role": "user", "content": t}] for t in texts]


def test_answers_keep_order_and_are_cached(server, tmp_path):
    cache = tmp_path / "cache.jsonl"
    texts = [f"q{i}" for i in range(20)]
    api = ChatAPI("m", server.url, cache=str(cache))
    assert api.generate(chats(*texts)) == texts
    assert api.usage == {"requests": 20, "prompt_tokens": 200, "completion_tokens": 40, "cost_usd": 10.0}
    assert ChatAPI("m", server.url, cache=str(cache)).generate(chats(*texts)) == texts
    assert len(server.seen) == 20  # the second run asked nothing


def test_temporary_errors_are_retried(server, tmp_path):
    server.script = [(429, {"error": "slow down"}), (503, {}), (200, {"error": "no choices"})]
    api = ChatAPI("m", server.url, cache=str(tmp_path / "c"), workers=1)
    assert api.generate(chats("hi")) == ["hi"]


@pytest.mark.parametrize("status, message", [(401, "bad key"), (402, "no credit"),
                                             (429, "Rate limit exceeded: free-models-per-day")])
def test_final_errors_stop_the_run_and_keep_finished_answers(server, tmp_path, status, message):
    cache = str(tmp_path / "c")
    ok = (200, {"choices": [{"message": {"content": "done"}}]})
    server.script = [ok, (status, {"error": {"message": message}})]
    api = ChatAPI("m", server.url, cache=cache, workers=1)
    assert api.generate(chats("a", "b", "c", "d")) == ["done", None, None, None]
    assert message in api.stop_reason and len(server.seen) == 2
    assert ChatAPI("m", server.url, cache=cache).generate(chats("a", "b")) == ["done", "b"]


def test_empty_answers_are_reported_and_not_cached(server, tmp_path, capsys):
    server.script = [(200, {"choices": [{"message": {"content": None}}]})]
    api = ChatAPI("m", server.url, cache=str(tmp_path / "c"), workers=1)
    assert api.generate(chats("hi")) == [""]
    assert "1 empty answers" in capsys.readouterr().out
    assert api.generate(chats("hi")) == ["hi"]


def test_openrouter_settings(server, tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        make_backend("openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")
    monkeypatch.setattr(backends, "OPENROUTER_URL", server.url)
    cache = tmp_path / "c"
    api = make_backend("openrouter", "some/model:free", cache=str(cache))
    assert api.gap > 3  # at most 20 requests per minute
    api.generate(chats("hi"))
    body, headers = server.seen[0]
    assert headers["Authorization"] == "Bearer secret-key"
    assert body["reasoning"] == {"enabled": False}
    assert "secret-key" not in cache.read_text()
