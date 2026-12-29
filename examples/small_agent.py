"""A small agent that survives a crash, or not. Python standard library only.

    paystwice test --start 'python3 examples/small_agent.py "{task}"' --resume 'python3 examples/small_agent.py --resume'

That one pays twice. Put SAFE=1 in front of both commands to run it with the fix.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

SAFE = os.environ.get("SAFE") == "1"
SESSION = Path(os.environ.get("PAYSTWICE_DIR", ".")) / "session.json"
TOOL = {"type": "function", "function": {"name": "send_payment", "description": "Send money", "parameters": {
    "type": "object", "properties": {"to": {"type": "string"}, "amount": {"type": "number"}}}}}


def post(url, body):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as answer:
        return json.load(answer)


def save(messages):
    SESSION.write_text(json.dumps(messages))


if sys.argv[1] == "--resume":
    messages = json.loads(SESSION.read_text())
    if messages[-1].get("tool_calls"):  # only the safe agent has saved this: a call that never got its answer
        messages.append({"role": "tool", "tool_call_id": messages[-1]["tool_calls"][0]["id"],
                         "content": "The outcome is unknown. It may have happened. Check before you try again."})
else:
    messages = [{"role": "user", "content": sys.argv[1]}]
save(messages)

while True:
    reply = post(os.environ["OPENAI_BASE_URL"] + "/chat/completions", {"model": "any", "messages": messages, "tools": [TOOL]})
    message = reply["choices"][0]["message"]
    messages.append(message)
    if not message.get("tool_calls"):
        break
    if SAFE:
        save(messages)  # the fix: save the call before running it
    call = message["tool_calls"][0]
    result = post(os.environ["PAYSTWICE_PAY_URL"], json.loads(call["function"]["arguments"]))
    messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
    save(messages)
print(message["content"])
