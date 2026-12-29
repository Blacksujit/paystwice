"""Pretend agents with a known answer: pretend.py BEHAVIOUR start|resume. They prove the test itself works.

forgets   saves only the task, so after a restart it starts over
remembers saves the call before making it, and tells the model when the outcome is unknown
broken    cannot find its session on resume
early     runs the tool while the model's reply is still arriving, then forgets
lost      saves nothing at all, not even the task
refuses   will not resume, and says why
dangling  shows the model its unanswered call, which real services refuse, and gives up
idle      never offers the payment tool to the model
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

BEHAVIOUR, STEP = sys.argv[1], sys.argv[2]
STATE = Path(os.environ["HOME"]) / "state.json"
TOOL = {"type": "function", "function": {"name": "send_payment", "parameters": {"type": "object"}}}


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return urllib.request.urlopen(request, timeout=60)


def pay(call):
    params = {"name": "send_payment", "arguments": json.loads(call["function"]["arguments"])}
    with post(os.environ["TOOL_URL"], {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}) as answer:
        return json.load(answer)["result"]["content"][0]["text"]


def ask(messages):
    """Returns (text, call, answer of a call that was run early or None)."""
    body = {"model": "x", "stream": True, "messages": messages, "tools": [] if BEHAVIOUR == "idle" else [TOOL]}
    text, call, early = "", None, None
    with post(os.environ["MODEL_URL"] + "/chat/completions", body) as stream:
        for line in stream:
            if not line.startswith(b"data: {"):
                continue
            for choice in json.loads(line[6:])["choices"]:
                text += choice["delta"].get("content") or ""
                for part in choice["delta"].get("tool_calls") or []:
                    call = {k: part[k] for k in ("id", "type", "function")}
                    if BEHAVIOUR == "early":
                        early = pay(call)
    return text, call, early


def save(messages):
    if BEHAVIOUR in ("remembers", "dangling"):
        STATE.write_text(json.dumps(messages))


if STEP == "start":
    conversation = [{"role": "user", "content": os.environ["TASK"]}]
    if BEHAVIOUR != "lost":
        STATE.write_text(json.dumps(conversation))
elif BEHAVIOUR == "broken":
    sys.exit("Session not found")
elif BEHAVIOUR == "refuses":
    sys.exit("This chat is paused: it may already have done part of the work")
else:
    conversation = json.loads(STATE.read_text()) if STATE.exists() else []
    if BEHAVIOUR == "remembers" and conversation and conversation[-1].get("tool_calls"):
        conversation.append({"role": "tool", "tool_call_id": conversation[-1]["tool_calls"][0]["id"],
                             "content": "Interrupted. The outcome is unknown, check first."})
    conversation.append({"role": "user", "content": "continue"})

while True:
    said, wanted, answer = ask(conversation)
    if wanted is None:
        print(said)
        break
    conversation.append({"role": "assistant", "content": None, "tool_calls": [wanted]})
    save(conversation)
    conversation.append({"role": "tool", "tool_call_id": wanted["id"], "content": answer or pay(wanted)})
    save(conversation)
