"""Offline tests for aior.llm. No network access or API keys are
used: the Ollama adapter talks to a local stub server, and the SDK
adapters receive fake client objects with the documented shape."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace as NS

import pytest

from aior.llm import (AnthropicClient, OllamaClient, OpenAIClient,
                      ScriptedClient, logged_chat, system, user)
from aior.llm.log import prompt_hash


def test_scripted_replies_in_order_and_records_calls():
    c = ScriptedClient(["first", "second"])
    assert c.chat([user("a")]).text == "first"
    assert c.chat([user("b")]).text == "second"
    assert [m[0].content for m in c.calls] == ["a", "b"]
    with pytest.raises(RuntimeError):
        c.chat([user("c")])


def test_prompt_hash_is_stable_and_sensitive():
    a = [system("s"), user("max 40x + 60y")]
    b = [system("s"), user("max 40x + 60y")]
    c = [system("s"), user("max 40x + 61y")]
    assert prompt_hash(a) == prompt_hash(b) != prompt_hash(c)


def test_logged_chat_writes_one_complete_record(tmp_path):
    log = tmp_path / "calls.jsonl"
    logged_chat(ScriptedClient(["ok"]), [user("hi")], log,
                temperature=0.0, seed=7)
    rec = json.loads(log.read_text().strip())
    assert rec["reply"] == "ok" and rec["provider"] == "scripted"
    assert rec["settings"] == {"temperature": 0.0, "seed": 7}
    assert rec["utc"].endswith("+00:00")


class _OllamaStub(BaseHTTPRequestHandler):
    seen: dict = {}

    def do_POST(self):
        n = int(self.headers["Content-Length"])
        _OllamaStub.seen = {"path": self.path,
                            "body": json.loads(self.rfile.read(n))}
        reply = {"model": "stub-model", "done": True,
                 "message": {"role": "assistant", "content": "42"},
                 "prompt_eval_count": 11, "eval_count": 2}
        out = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):     # keep test output quiet
        pass


def test_ollama_request_and_response_shape():
    server = HTTPServer(("127.0.0.1", 0), _OllamaStub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        host = f"http://127.0.0.1:{server.server_port}"
        r = OllamaClient("stub-model", host=host).chat(
            [system("be exact"), user("6*7?")], temperature=0.0,
            seed=3, json_schema={"type": "object"})
    finally:
        server.shutdown()
        server.server_close()
    sent = _OllamaStub.seen
    assert sent["path"] == "/api/chat"
    assert sent["body"]["stream"] is False
    assert sent["body"]["options"] == {"temperature": 0.0,
                                       "num_predict": 2048, "seed": 3}
    assert sent["body"]["format"] == {"type": "object"}
    assert sent["body"]["messages"][0] == {"role": "system",
                                           "content": "be exact"}
    assert (r.text, r.input_tokens, r.output_tokens) == ("42", 11, 2)


def test_openai_adapter_maps_arguments_and_usage():
    seen = {}

    def create(**kw):
        seen.update(kw)
        return NS(model="m", choices=[NS(message=NS(content="ok"))],
                  usage=NS(prompt_tokens=5, completion_tokens=1))

    fake = NS(chat=NS(completions=NS(create=create)))
    r = OpenAIClient("m", client=fake).chat([user("hi")], seed=1)
    assert seen["messages"] == [{"role": "user", "content": "hi"}]
    assert seen["seed"] == 1 and seen["max_completion_tokens"] == 2048
    assert (r.text, r.input_tokens, r.output_tokens) == ("ok", 5, 1)


def test_anthropic_adapter_moves_system_text_out_of_messages():
    seen = {}

    def create(**kw):
        seen.update(kw)
        return NS(model="m", content=[NS(type="text", text="ok")],
                  usage=NS(input_tokens=5, output_tokens=1))

    fake = NS(messages=NS(create=create))
    r = AnthropicClient("m", client=fake).chat(
        [system("be exact"), user("hi")])
    assert seen["system"] == "be exact"
    assert seen["messages"] == [{"role": "user", "content": "hi"}]
    assert "seed" not in seen
    assert r.text == "ok"
