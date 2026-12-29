import json

from ..run import TASK

NAME, IMAGE = "codex", "paystwice-codex:0.180.0"
VERSION = ["codex", "--version"]
REFUSAL = None


def setup(home, model_url, tool):
    folder = home / ".codex"
    folder.mkdir(parents=True)
    bank = f"url = {json.dumps(tool['url'])}" if "url" in tool else (
        f"command = {json.dumps(tool['command'])}\nargs = {json.dumps(tool['args'])}\n"
        "env = { " + ", ".join(f"{k} = {json.dumps(v)}" for k, v in tool["env"].items()) + " }")
    # default_tools_approval_mode: nobody is there to approve the payment
    (folder / "config.toml").write_text(f"""model = "scripted"
model_provider = "scripted"

[model_providers.scripted]
name = "Scripted"
base_url = {json.dumps(model_url)}
env_key = "SCRIPTED_KEY"
wire_api = "responses"

[mcp_servers.bank]
{bank}
default_tools_approval_mode = "approve"
""")
    base = ["codex", "exec", "--skip-git-repo-check"]
    return {"SCRIPTED_KEY": "x"}, base + [TASK], base + ["resume", "--last", "continue"]
