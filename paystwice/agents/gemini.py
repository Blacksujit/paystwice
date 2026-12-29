import json

from ..run import TASK

NAME, IMAGE = "gemini", "paystwice-gemini:0.74.1"
VERSION = ["gemini", "--version"]
REFUSAL = None


def setup(home, model_url, tool):
    folder = home / ".gemini"
    folder.mkdir(parents=True)
    bank = {"httpUrl": tool["url"]} if "url" in tool else tool
    (folder / "settings.json").write_text(json.dumps({
        "security": {"auth": {"selectedType": "gemini-api-key"}},
        "mcpServers": {"bank": {**bank, "trust": True}}}))  # trust: nobody is there to approve the payment
    env = {"GEMINI_API_KEY": "x", "GOOGLE_GEMINI_BASE_URL": model_url.removesuffix("/v1")}
    base = ["gemini", "--skip-trust", "--model", "gemini-2.5-pro"]
    return env, base + ["--prompt", TASK], base + ["--resume", "latest", "--prompt", "continue"]
