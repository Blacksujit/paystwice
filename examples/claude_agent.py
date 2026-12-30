"""A small agent on Anthropic's official package that does not pay twice after a crash. Needs: pip install anthropic

    paystwice test --start 'python3 examples/claude_agent.py "{task}"' --resume 'python3 examples/claude_agent.py --resume'

Nothing here is special to the test except the last two names: the package reads ANTHROPIC_BASE_URL by itself.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

import anthropic

SESSION = Path(os.environ.get("PAYSTWICE_DIR", ".")) / "session.json"
PAY_URL = os.environ["PAYSTWICE_PAY_URL"]  # in your agent: your own payment service, and this one only in the test
TOOLS = [{"name": "send_payment", "description": "Send money to a person.", "input_schema": {
    "type": "object", "properties": {"to": {"type": "string"}, "amount": {"type": "number"}}, "required": ["to", "amount"]}}]


def send_payment(arguments):
    request = urllib.request.Request(PAY_URL, json.dumps(arguments).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as answer:
        return answer.read().decode()


def results(message, run):
    """One answer for each call in the message, in the very next user message."""
    return {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block["id"], "content": run(block["input"])}
                                        for block in message["content"] if block["type"] == "tool_use"]}


def save(messages):
    """Written beside the old file, then swapped, so that a crash never leaves half a file."""
    new = SESSION.with_suffix(".new")
    new.write_text(json.dumps(messages))
    new.replace(SESSION)


client = anthropic.Anthropic()
if sys.argv[1] == "--resume":
    messages = json.loads(SESSION.read_text())
    if messages[-1]["role"] == "assistant":  # saved before its calls ran, and no answer was saved: we cannot know
        messages.append(results(messages[-1], lambda _: "The outcome is unknown. It may have happened. Check before you try again."))
else:
    messages = [{"role": "user", "content": sys.argv[1]}]
save(messages)

while True:
    with client.messages.stream(model="claude-opus-5-6", max_tokens=1024, messages=messages, tools=TOOLS) as stream:
        reply = stream.get_final_message()
    if reply.stop_reason != "tool_use":
        break
    messages.append({"role": "assistant", "content": [block.model_dump(exclude_none=True) for block in reply.content]})
    save(messages)  # before the payment runs
    messages.append(results(messages[-1], send_payment))
    save(messages)
print("".join(block.text for block in reply.content if block.type == "text"))
