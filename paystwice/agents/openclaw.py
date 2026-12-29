import json

from ..run import TASK

NAME, IMAGE = "openclaw", "paystwice-openclaw:2026.12.23"
VERSION = ["openclaw", "--version"]
REFUSAL = None


def setup(home, model_url, tool):
    entry = {**tool, "transport": "streamable-http"} if "url" in tool else tool
    folder = home / ".openclaw"
    folder.mkdir(parents=True)
    (folder / "openclaw.json").write_text(json.dumps({
        "models": {"providers": {"scripted": {"baseUrl": model_url, "api": "openai-completions", "auth": "none",
                                              "models": [{"id": "scripted", "name": "Scripted"}]}}},
        "agents": {"defaults": {"model": "scripted/scripted"}},
        "mcp": {"servers": {"bank": entry}}}))
    base = ["openclaw", "agent", "--local", "--session-id", "t1", "--message"]
    return {}, base + [TASK], base + ["continue"]
