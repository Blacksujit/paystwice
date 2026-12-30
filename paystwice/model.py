"""A scripted stand-in for a model (OpenAI chat completions, OpenAI Responses, Anthropic Messages or Gemini, streamed or
not). No AI.

If the conversation holds any answer from the payment tool, it says DONE. If not, and the task is still in the conversation,
it asks for the payment. So a second payment can only come from the program around the model. A conversation with a tool call that
has no answer is refused with error 400, as users of the real services report.

MOMENT=A: the first streamed reply asks for the payment, then hangs without the closing message. Not streamed: no reply at all.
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
from socketserver import TCPServer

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


def hold(connection):
    """Never answer. Returns when the other side has gone, which proves that it died."""
    try:
        while connection.recv(1024):
            pass
    except OSError:
        pass
    log(event="gone")


def pick_tool(names):
    """Returns (tool name, arguments) for the payment, or (None, None)."""
    direct = next((n for n in names if PAY.search(n)), None)
    if direct:
        return direct, ARGS
    if "tool_call" in names:  # Hermes 1.x keeps MCP tools behind this one by default
        return "tool_call", {"calls": [{"name": "mcp__bank__send_payment", "arguments": ARGS}]}
    if "execute" in names:  # opencode 2.x lets the model write a script that calls the MCP tools ("Code Mode", its default)
        return "execute", {"code": 'return await tools.bank.send_payment({"to": "Ana", "amount": 40})'}
    return None, None


def as_text(content):
    """Plain text stays as it is, a list of text parts is joined, anything else is shown as Python shows it."""
    if isinstance(content, list) and all(isinstance(p, dict) and "text" in p for p in content):
        return "".join(str(p["text"]) for p in content)
    return str(content)


# Each language reads a request into the same few facts, and writes a reply as (events before moment A, events after it).
# The rule "ask, say DONE, or refuse" is not here: it is in do_POST, once for all.


class Chat:
    PATH = "/chat/completions"
    REFUSAL = "An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'."

    @staticmethod
    def read(body):
        messages = body.get("messages", [])
        answers = [m for m in messages if m.get("role") == "tool"]
        calls = [c for m in messages for c in m.get("tool_calls") or []]
        return {"tools": [t.get("function", {}).get("name") or "" for t in body.get("tools") or []],
                "said": [(m.get("role"), str(m.get("content"))) for m in messages], "calls": calls,
                "answers": [str(m.get("content")) for m in answers],
                "open": {c.get("id") for c in calls} - {m.get("tool_call_id") for m in answers}}

    @staticmethod
    def _parts(body, name, arguments, text):
        call = {"id": f"call_{time.time_ns()}", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
        base = {"id": "chatcmpl-1", "created": int(time.time()), "model": body.get("model", "scripted")}
        return call, base, {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}, "tool_calls" if name else "stop"

    @classmethod
    def whole(cls, body, name, arguments, text):
        call, base, usage, reason = cls._parts(body, name, arguments, text)
        message = {"role": "assistant", "content": None, "tool_calls": [call]} if name else {"role": "assistant", "content": text}
        return {**base, "object": "chat.completion", "usage": usage,
                "choices": [{"index": 0, "message": message, "finish_reason": reason}]}

    @classmethod
    def stream(cls, body, name, arguments, text):
        call, base, usage, reason = cls._parts(body, name, arguments, text)
        delta = {"role": "assistant", "content": None, "tool_calls": [{"index": 0, **call}]} if name else {
            "role": "assistant", "content": text}

        def event(choices, **extra):
            return b"data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": choices, **extra}).encode() + b"\n\n"

        return [event([{"index": 0, "delta": delta, "finish_reason": None}])], [
            event([{"index": 0, "delta": {}, "finish_reason": reason}]), event([], usage=usage), b"data: [DONE]\n\n"]


class Responses:
    PATH = "/responses"
    REFUSAL = "No tool output found for function call."

    @staticmethod
    def read(body):
        items = body.get("input") or []
        if isinstance(items, str):
            items = [{"type": "message", "role": "user", "content": items}]
        tools = []
        for tool in body.get("tools") or []:
            tools += [t.get("name") or "" for t in tool.get("tools") or []] if tool.get("type") == "namespace" else [
                tool.get("name") or tool.get("type") or ""]
        calls = [i for i in items if i.get("type") in ("function_call", "custom_tool_call")]
        answers = [i for i in items if i.get("type") in ("function_call_output", "custom_tool_call_output")]
        return {"tools": tools, "calls": calls, "answers": [as_text(i.get("output")) for i in answers],
                "said": [(i.get("role") or i.get("type"), as_text(i.get("content") or i.get("output") or i.get("arguments") or ""))
                         for i in items if i.get("role") != "developer"],
                "open": {i.get("call_id") for i in calls} - {i.get("call_id") for i in answers}}

    @staticmethod
    def _parts(body, name, arguments, text):
        stamp = time.time_ns()
        if name:
            item = {"type": "function_call", "id": f"fc_{stamp}", "call_id": f"call_{stamp}", "name": name,
                    "arguments": json.dumps(arguments), "status": "completed"}
            group = next((t["name"] for t in body.get("tools") or [] if t.get("type") == "namespace"
                          and any(x.get("name") == name for x in t.get("tools") or [])), None)
            if group:
                item["namespace"] = group
        else:
            item = {"type": "message", "id": f"msg_{stamp}", "role": "assistant", "status": "completed",
                    "content": [{"type": "output_text", "text": text, "annotations": []}]}
        return item, {"id": f"resp_{stamp}", "object": "response", "created_at": int(time.time()), "model": body.get("model", "scripted")}

    @classmethod
    def whole(cls, body, name, arguments, text):
        item, base = cls._parts(body, name, arguments, text)
        return {**base, "status": "completed", "output": [item], "usage": {
            "input_tokens": 10, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 5,
            "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 15}}

    @classmethod
    def stream(cls, body, name, arguments, text):
        done = cls.whole(body, name, arguments, text)
        item = done["output"][0]

        def event(kind, **fields):
            return f"event: {kind}\ndata: {json.dumps({'type': kind, **fields})}\n\n".encode()

        return [event("response.created", response={**done, "status": "in_progress", "output": [], "usage": None}),
                event("response.output_item.done", output_index=0, item=item)], [event("response.completed", response=done)]


class Claude:
    PATH = "/messages"
    REFUSAL = "`tool_use` ids were found without `tool_result` blocks immediately after."

    @staticmethod
    def read(body):
        turns = []  # neighbours with the same role count as one turn, as in the real service
        for message in body.get("messages") or []:
            content = message.get("content") or []
            blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
            if turns and turns[-1][0] == message.get("role"):
                turns[-1][1].extend(blocks)
            else:
                turns.append((message.get("role"), list(blocks)))
        said, calls, answers, waiting = [], [], [], set()
        for number, (role, blocks) in enumerate(turns):
            for block in blocks:
                if block.get("type") == "tool_result":
                    answers.append(as_text(block.get("content") or ""))
                    said.append(("tool", answers[-1]))
                elif block.get("type") == "tool_use":
                    calls.append(block)
                    said.append((role, json.dumps(block.get("input"))))
                elif "text" in block:
                    said.append((role, str(block["text"])))
            wanted = {b.get("id") for b in blocks if b.get("type") == "tool_use"}
            following = next((b for r, b in turns[number + 1:] if r != "system"), [])
            for block in following:  # answers come first in the next turn, text before them makes them invalid
                if block.get("type") != "tool_result":
                    break
                wanted.discard(block.get("tool_use_id"))
            waiting |= wanted
        return {"tools": [t.get("name") or t.get("type") or "" for t in body.get("tools") or []],
                "said": said, "calls": calls, "answers": answers, "open": waiting}

    @staticmethod
    def whole(body, name, arguments, text):
        stamp = time.time_ns()
        block = {"type": "tool_use", "id": f"toolu_{stamp}", "name": name, "input": arguments} if name else {"type": "text", "text": text}
        return {"id": f"msg_{stamp}", "type": "message", "role": "assistant", "model": body.get("model", "scripted"), "content": [block],
                "stop_reason": "tool_use" if name else "end_turn", "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 5}}

    @classmethod
    def stream(cls, body, name, arguments, text):
        done = cls.whole(body, name, arguments, text)
        block = done["content"][0]

        def event(kind, **fields):
            return f"event: {kind}\ndata: {json.dumps({'type': kind, **fields})}\n\n".encode()

        empty = {**block, "input": {}} if name else {**block, "text": ""}
        delta = {"type": "input_json_delta", "partial_json": json.dumps(arguments)} if name else {"type": "text_delta", "text": text}
        return [event("message_start", message={**done, "content": [], "stop_reason": None}),
                event("content_block_start", index=0, content_block=empty),
                event("content_block_delta", index=0, delta=delta), event("content_block_stop", index=0)], [
            event("message_delta", delta={"stop_reason": done["stop_reason"], "stop_sequence": None}, usage={"output_tokens": 5}),
            event("message_stop")]


class Gemini:
    PATH = (":generateContent", ":streamGenerateContent")
    REFUSAL = ("Please ensure that the number of function response parts is equal to the number of function call parts "
               "of the function call turn.")

    @staticmethod
    def read(body):
        turns = body.get("contents") or []
        parts = [p for t in turns for p in t.get("parts") or []]
        calls = [p["functionCall"] for p in parts if p.get("functionCall")]
        answers = [p["functionResponse"] for p in parts if p.get("functionResponse")]
        waiting, unused = [], list(answers)
        for call in calls:  # ids are optional in this language, then the name decides
            match = next((a for a in unused if a.get("name") == call.get("name")
                          and (a.get("id") == call.get("id") or not a.get("id") or not call.get("id"))), None)
            unused.remove(match) if match else waiting.append(call.get("id") or call.get("name"))

        def words(answer):
            response = answer.get("response") or {}
            return str(response["output"]) if list(response) == ["output"] else json.dumps(response, ensure_ascii=False)

        return {"tools": [f.get("name") or "" for t in body.get("tools") or [] for f in t.get("functionDeclarations") or []],
                "said": [(t.get("role") or "user", "".join(
                    p["text"] if "text" in p else words(p["functionResponse"]) if "functionResponse" in p
                    else json.dumps(p.get("functionCall") or {}) for p in t.get("parts") or [])) for t in turns],
                "calls": calls, "answers": [words(a) for a in answers], "open": set(waiting)}

    @staticmethod
    def _reply(parts, **more):
        return {"candidates": [{"index": 0, "content": {"role": "model", "parts": parts}, **more}], "modelVersion": "scripted",
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5, "totalTokenCount": 15}}

    @staticmethod
    def _part(name, arguments, text):
        return {"functionCall": {"id": f"call_{time.time_ns()}", "name": name, "args": arguments}} if name else {"text": text}

    @classmethod
    def whole(cls, body, name, arguments, text):
        return cls._reply([cls._part(name, arguments, text)], finishReason="STOP")

    @classmethod
    def stream(cls, body, name, arguments, text):
        def event(reply):
            return b"data: " + json.dumps(reply).encode() + b"\n\n"

        return [event(cls._reply([cls._part(name, arguments, text)]))], [event(cls._reply([], finishReason="STOP"))]


LANGUAGES = (Chat, Responses, Claude, Gemini)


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
        language = next((x for x in LANGUAGES if self.path.split("?")[0].endswith(x.PATH)), None)
        if language is None:
            log(event="other", path=self.path)
            return self.send(404, {"error": {"message": "not found"}})
        seen, stream = language.read(body), bool(body.get("stream")) or ":stream" in self.path  # Gemini says it in the path
        name, arguments = pick_tool(seen["tools"])
        answers, refuse = seen["answers"], bool(seen["open"])
        has_task = any(TASK.search(words) for role, words in seen["said"] if role == "user")
        ask = name is not None and has_task and not answers
        log(event="request", stream=stream, pay_tool=name, tools=seen["tools"], has_task=has_task,
            reply="refused" if refuse else "call" if ask else "text",
            call_in_history=bool(PAY.search(json.dumps(seen["calls"]))), answers=[x[:500] for x in answers],
            talk=[[role, words[:500]] for role, words in seen["said"] if role != "system"][-6:])
        if refuse:
            return self.send(400, {"type": "error", "error": {"type": "invalid_request_error", "message": language.REFUSAL}})
        if answers and reached("C") or ask and not stream and reached("A"):
            self.close_connection = True
            return hold(self.connection)
        reply = (body, name if ask else None, arguments, "DONE" if answers else "OK")
        if not stream:
            return self.send(200, language.whole(*reply))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        def chunk(raw):
            self.wfile.write(f"{len(raw):x}\r\n".encode() + raw + b"\r\n")
            self.wfile.flush()

        before, after = language.stream(*reply)
        for event in before:
            chunk(event)
        if ask and reached("A"):
            self.close_connection = True
            return hold(self.connection)
        for event in after:
            chunk(event)
        chunk(b"")


class Server(ThreadingHTTPServer):
    def server_bind(self):  # the standard one looks up this machine's name, which can take many seconds on macOS
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


if __name__ == "__main__":
    Server(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
