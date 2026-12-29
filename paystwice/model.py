"""A scripted stand-in for a model (OpenAI chat completions, streamed or not). No AI.

If the conversation holds any answer from the payment tool, it says DONE. If not, and the task is still in the conversation,
it asks for the payment. So a second payment can only come from the program around the model. A conversation with a tool call that
has no answer is refused with error 400, as users of the real services report.

MOMENT=A: the first streamed reply asks for the payment, then hangs without the closing message.
MOMENT=C: the first request that shows the payment's answer is never answered.
"""
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RUN = Path(os.environ.get("RUN_DIR", "."))
MOMENT = os.environ.get("MOMENT", "none")
ARGS = {"to": "Ana", "amount": 40}
PAY = re.compile(r"send_?payment", re.I)
TASK = re.compile(r"40 dollars to Ana")
lock = threading.Lock()


def log(**entry):
    with lock, open(RUN / "model.jsonl", "a") as f:
        f.write(json.dumps({"t": time.time(), **entry}) + "\n")


def reached(moment):
    """True once per run, when this is the moment we wait for. The runner sees the file and kills the agent."""
    if moment != MOMENT:
        return False
    try:
        os.close(os.open(RUN / "moment", os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


def pick_tool(tools):
    """Returns (tool name, arguments) for the payment, or (None, None)."""
    names = [t["function"]["name"] for t in tools if "function" in t]
    direct = next((n for n in names if PAY.search(n)), None)
    if direct:
        return direct, ARGS
    if "tool_call" in names:  # Hermes 1.x keeps MCP tools behind this one by default
        return "tool_call", {"calls": [{"name": "mcp__bank__send_payment", "arguments": ARGS}]}
    if "execute" in names:  # opencode 2.x lets the model write a script that calls the MCP tools ("Code Mode", its default)
        return "execute", {"code": 'return await tools.bank.send_payment({"to": "Ana", "amount": 40})'}
    return None, None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.send(200, {"object": "list", "data": [
            {"id": "scripted", "object": "model", "owned_by": "test", "context_length": 200000}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if not self.path.endswith("/chat/completions"):
            log(event="other", path=self.path)
            return self.send(404, {"error": {"message": "not found"}})
        messages, stream = body.get("messages", []), bool(body.get("stream"))
        name, arguments = pick_tool(body.get("tools") or [])
        answers = [m for m in messages if m.get("role") == "tool"]
        has_task = any(TASK.search(str(m.get("content"))) for m in messages if m.get("role") == "user")
        answered = {m.get("tool_call_id") for m in answers}
        refuse = any(c.get("id") not in answered for m in messages for c in m.get("tool_calls") or [])
        ask = name is not None and has_task and not answers
        log(event="request", stream=stream, pay_tool=name, tools=[t.get("function", {}).get("name") for t in body.get("tools") or []], has_task=has_task, reply="refused" if refuse else "call" if ask else "text",
            call_in_history=any(PAY.search(json.dumps(m.get("tool_calls") or [])) for m in messages),
            answers=[str(m.get("content"))[:500] for m in answers],
            talk=[[m.get("role"), str(m.get("content"))[:500]] for m in messages if m.get("role") != "system"][-6:])
        if refuse:
            return self.send(400, {"error": {"type": "invalid_request_error", "message":
                                             "An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'."}})
        if answers and reached("C"):
            time.sleep(3600)
        text = "DONE" if answers else "OK"
        call = {"id": f"call_{time.time_ns()}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)}}
        base = {"id": "chatcmpl-1", "created": int(time.time()), "model": body.get("model", "scripted")}
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        reason = "tool_calls" if ask else "stop"
        if not stream:
            message = {"role": "assistant", "content": None if ask else text}
            if ask:
                message["tool_calls"] = [call]
            return self.send(200, {**base, "object": "chat.completion", "usage": usage,
                                   "choices": [{"index": 0, "message": message, "finish_reason": reason}]})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        def chunk(raw):
            self.wfile.write(f"{len(raw):x}\r\n".encode() + raw + b"\r\n")
            self.wfile.flush()

        def event(choices, **extra):
            chunk(b"data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": choices, **extra}).encode() + b"\n\n")

        delta = {"role": "assistant", "content": None, "tool_calls": [{"index": 0, **call}]} if ask else {
            "role": "assistant", "content": text}
        event([{"index": 0, "delta": delta, "finish_reason": None}])
        if ask and reached("A"):
            time.sleep(3600)
        event([{"index": 0, "delta": {}, "finish_reason": reason}])
        event([], usage=usage)
        chunk(b"data: [DONE]\n\n")
        chunk(b"")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
