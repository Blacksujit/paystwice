import json

from ..run import TASK

NAME, IMAGE = "hermes", "paystwice-hermes:1.1.2"
VERSION = ["hermes", "--version"]
REFUSAL = "may already have done part of the work"


def setup(home, model_url, tool):
    folder = home / ".hermes"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text(json.dumps({  # JSON is valid YAML
        "model": {"provider": "custom", "base_url": model_url, "default": "scripted", "api_key": "x"},
        "mcp_servers": {"bank": tool}}))
    base = ["hermes", "chat", "--yolo", "-Q"]
    return {"HERMES_HOME": str(folder)}, base + ["-q", TASK], base + ["--continue", "-q", "continue"]
