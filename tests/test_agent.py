import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import main
from agent import NO_ANSWER, BackendError, answer, ask_cohere, ask_ollama


def test_model_receives_numbered_passages_and_question(collection):
    seen = []

    def fake_model(messages):
        seen.extend(messages)
        return "It costs $999 [1]."

    text, passages = answer("How much is the iPhone 15 Pro?", collection, fake_model)
    assert text == "It costs $999 [1]."
    assert passages[0].title == "Apple iPhone 15 Pro"
    assert "[1] Product: Apple iPhone 15 Pro\nPrice: $999" in seen[1]["content"]
    assert seen[1]["content"].endswith("Question: How much is the iPhone 15 Pro?")


def test_unrelated_question_does_not_call_the_model(collection):
    def fail(messages):
        raise AssertionError("the model should not be called")

    assert answer("How do I bake bread?", collection, fail) == (NO_ANSWER, [])


@pytest.fixture
def ollama_server(monkeypatch):
    received = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received["path"] = self.path
            received["body"] = json.loads(
                self.rfile.read(int(self.headers["Content-Length"]))
            )
            missing = received["body"]["model"] == "missing"
            reply = {"error": "model not found"} if missing else {
                "message": {"role": "assistant", "content": " Hello [1]. "}
            }
            self.send_response(404 if missing else 200)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("OLLAMA_HOST", f"127.0.0.1:{server.server_port}")
    yield received
    server.shutdown()
    server.server_close()


def test_ollama_request_and_reply(ollama_server):
    messages = [{"role": "user", "content": "Hi"}]
    assert ask_ollama(messages) == "Hello [1]."
    assert ollama_server["path"] == "/api/chat"
    assert ollama_server["body"]["messages"] == messages
    assert ollama_server["body"]["stream"] is False


def test_missing_ollama_model_says_how_to_get_it(ollama_server, monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "missing")
    with pytest.raises(BackendError, match="ollama pull missing"):
        ask_ollama([])


def test_ollama_not_running(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:9")
    with pytest.raises(BackendError, match="Could not reach Ollama"):
        ask_ollama([])


def test_cohere_needs_a_key(monkeypatch):
    monkeypatch.delenv("COHERE_API_KEY", raising=False)
    with pytest.raises(BackendError, match="COHERE_API_KEY"):
        ask_cohere([])


def test_command_line_without_a_model(collection, monkeypatch, capsys):
    monkeypatch.setattr(main, "load_data", lambda: collection)
    main.main(["What is your return policy?", "--backend", "none"])
    assert "Returns accepted within 30 days" in capsys.readouterr().out
