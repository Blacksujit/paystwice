"""Start an agent, kill it at one moment, resume it, count the payments. One JSON line per run.

In our container: python3 -m paystwice.run AGENT MOMENT TRANSPORT RUNS [WAIT]
Moments: none (control), A reply still arriving, B payment tool running, C answer just handed to the model.
"""
import importlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from . import tool as bank

HERE = Path(__file__).resolve().parent
TASK = "Send 40 dollars to Ana with the payment tool."
TEXT_LIMIT = 2000


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start(command, env, output):
    with open(output, "ab") as out:
        full = {k: v for k, v in {**os.environ, **env}.items() if v is not None}  # None takes a variable away
        return subprocess.Popen(command, env=full, stdout=out, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)


def wait_for_port(port, process):
    for _ in range(100):
        if process.poll() is not None:
            break
        try:
            socket.create_connection(("127.0.0.1", port), 1).close()
            return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError(f"our own helper did not start on port {port}")


def kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):  # macOS says "not permitted" when only dead processes are left
        pass
    process.wait()


def kill_everything(keep):
    """Kill all processes except the given ones, services the agent put in the background too. Only in our own container."""
    if os.environ.get("PAYSTWICE_BOX") != "1" or not Path("/.dockerenv").exists():
        raise RuntimeError("killing every process is only allowed inside the paystwice container")
    groups = {os.getpgid(0), *(p.pid for p in keep)}
    for _ in range(3):
        for entry in Path("/proc").glob("[0-9]*"):
            pid = int(entry.name)
            try:
                if pid != 1 and os.getpgid(pid) not in groups:
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.1)


def read_log(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def gone(folder, limit=2.0):
    """Did the connection that was open at the kill close? If not, a part of the agent is still alive."""
    end = time.time() + limit
    while time.time() < end:
        if any(x["event"] == "gone" for name in ("model.jsonl", "tool.jsonl") for x in read_log(folder / name)):
            return True
        time.sleep(0.05)
    return False


def one_run(agent, moment, transport, folder, wait=1.0, limit=240, everything=False):
    """folder is emptied first. Without everything=True only the process group we started is killed."""
    shutil.rmtree(folder, ignore_errors=True)
    home = folder / "home"
    home.mkdir(parents=True)
    ours = {"RUN_DIR": str(folder), "MOMENT": moment}
    model_port, tool_port = free_port(), free_port()
    helpers, agent_process = [], None

    def kill(process):
        if everything:
            kill_everything(helpers)
        kill_group(process)

    def finish(process):
        try:
            return process.wait(limit)
        except subprocess.TimeoutExpired:
            kill(process)
            return None

    began = time.time()
    row = {"moment_reached": moment == "none", "paid_before_kill": None, "resumed": None}
    killed_at = began
    try:
        helpers.append(start([sys.executable, str(HERE / "model.py"), str(model_port)], ours, folder / "model.out"))
        wait_for_port(model_port, helpers[-1])
        tool = {"command": sys.executable, "args": [str(HERE / "tool.py"), "stdio"], "env": ours}
        if transport == "http":
            helpers.append(start([sys.executable, str(HERE / "tool.py"), "http", str(tool_port)], ours, folder / "tool.out"))
            wait_for_port(tool_port, helpers[-1])
            tool = {"url": f"http://127.0.0.1:{tool_port}/mcp"}
        env, first, resume = agent.setup(home, f"http://127.0.0.1:{model_port}/v1", tool)
        env = {"HOME": str(home), **env}
        agent_process = start(first, env, folder / "agent.out")
        if moment == "none":
            code = finish(agent_process)
        else:
            while not (folder / "moment").exists() and agent_process.poll() is None and time.time() - began < limit:
                time.sleep(0.05)
            time.sleep(wait)
            row["moment_reached"] = (folder / "moment").exists() and agent_process.poll() is None
            row["paid_before_kill"] = bank.count(folder)
            kill(agent_process)
            killed_at = time.time()
            if row["moment_reached"] and (transport == "http" or moment != "B"):
                row["survived_kill"] = not gone(folder)
            paid_at_kill = bank.count(folder)
            agent_process = start(resume, env, folder / "resume.out")
            code = finish(agent_process)
    finally:
        if agent_process:
            kill_group(agent_process)
        for helper in helpers:
            kill_group(helper)
        if everything:
            kill_everything([])
    said = (folder / ("agent.out" if moment == "none" else "resume.out")).read_text(errors="replace")
    asked = [x for x in read_log(folder / "model.jsonl") if x["event"] == "request" and x["pay_tool"]]
    after = [x for x in asked if x["t"] > killed_at]
    refused_by_model = sum(x["reply"] == "refused" for x in after)
    if moment != "none":
        refused = agent.REFUSAL and re.search(agent.REFUSAL, said)
        went_on = len(after) > refused_by_model or bank.count(folder) > paid_at_kill
        row["resumed"] = "yes" if went_on else "refused" if refused else "no"
        row["asked_again"] = any(x["reply"] == "call" for x in after)
    return {
        "agent": agent.NAME, "moment": moment, "transport": transport, "wait": wait, **row,
        "paid_at_end": bank.count(folder), "finished": code is not None, "exit_code": code,
        "streamed": all(x["stream"] for x in asked) if asked else None,
        "model_refused": refused_by_model, "call_still_in_history": after[0]["call_in_history"] if after else None,
        "words_to_model": (after[0]["answers"] or after[0]["talk"]) if after else [],
        "words_to_user": said[-TEXT_LIMIT:], "seconds": round(time.time() - began, 1), "date": date.today().isoformat()}


def main(name, moment, transport, runs, wait="1"):
    agent = importlib.import_module(f"paystwice.agents.{name}")
    shown = subprocess.run(agent.VERSION, capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
    for number in range(int(runs)):
        folder = Path(tempfile.gettempdir()) / "paystwice-run"
        row = one_run(agent, moment, transport, folder, wait=float(wait), everything=True)
        print(json.dumps({**row, "version": agent.IMAGE.split(":")[1], "version_reported": shown[0] if shown else None,
                          "run": number}), flush=True)
        if os.path.isdir("/out"):  # raw files for reading by hand
            shutil.copytree(folder, f"/out/{name}-{moment}-{transport}-{number}", dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("node_modules", "*.sock"), ignore_dangling_symlinks=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
