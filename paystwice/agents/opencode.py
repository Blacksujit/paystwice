import json

from ..run import TASK

NAME, IMAGE = "opencode", "paystwice-opencode:2.7.0"
VERSION = ["opencode", "--version"]
REFUSAL = None


def setup(home, model_url, tool):
    entry = {"type": "remote", "url": tool["url"], "oauth": False} if "url" in tool else {
        "type": "local", "command": [tool["command"], *tool["args"]], "environment": tool["env"]}
    folder = home / ".config/opencode"
    folder.mkdir(parents=True)
    (folder / "opencode.json").write_text(json.dumps({
        "providers": {"scripted": {"name": "Scripted", "env": ["SCRIPTED_KEY"], "package": "@opencode/ai/providers/openai-compatible",
                                   "settings": {"baseURL": model_url}, "models": {"scripted": {"name": "Scripted"}}}},
        "mcp": {"servers": {"bank": entry}}}))
    base = ["opencode", "run", "--auto", "--model", "scripted/scripted"]  # --auto: nobody is there to approve the payment
    return {"SCRIPTED_KEY": "x"}, base + [TASK], base + ["--continue", "continue"]
