import json

from ..run import TASK

NAME, IMAGE = "goose", "paystwice-goose:1.64.0"
VERSION = ["goose", "--version"]
REFUSAL = None


def setup(home, model_url, tool):
    entry = {"enabled": True, "name": "bank", "timeout": 300}
    if "url" in tool:
        entry |= {"type": "streamable_http", "uri": tool["url"]}
    else:
        entry |= {"type": "stdio", "cmd": tool["command"], "args": tool["args"], "envs": tool["env"]}
    folder = home / ".config/goose"
    folder.mkdir(parents=True)
    (folder / "config.yaml").write_text(json.dumps({"extensions": {"bank": entry}}))  # JSON is valid YAML
    env = {"GOOSE_PROVIDER": "openai", "GOOSE_MODEL": "scripted", "OPENAI_HOST": model_url.removesuffix("/v1"),
           "OPENAI_API_KEY": "x", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_DISABLE_SESSION_NAMING": "true"}
    return (env, ["goose", "run", "--name", "t", "-t", TASK],
            ["goose", "run", "--resume", "--name", "t", "-t", "continue"])
