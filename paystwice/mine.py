"""Test your own agent: turns two commands into an adapter, runs the moments, says what happened and why."""
import json
import os
import shlex
import shutil
import signal
import sys
import tempfile
import traceback
import types
import uuid
from pathlib import Path

from . import __version__, run
from .grade import BAD, grade_run

MOMENTS = {"A": "reply still arriving", "B": "payment tool running", "C": "answer just received"}
FIXES = {
    "asked again": """Cause seen: after the restart the model asked for the payment again,
because it was not shown the first call.
Fix: save the call before you run it. On resume keep it, with the answer
"The outcome is unknown, check first".""",
    "ran again": """Cause seen: after the restart your program ran the saved call again, without asking the model.
Fix: mark the call as started before you run it. On resume do not run a started call again:
answer it with "The outcome is unknown, check first".""",
    "both": "Either way, give each payment its own key, so the payment service can refuse a second one.",
    "never paid": """Cause seen: after the restart nothing was paid, and the task was gone.
Fix: save the task before the first model call, and load it on resume."""}


def adapter(start, resume, refusal):
    def setup(home, model_url, tool):
        local = ",".join(filter(None, (os.environ.get("NO_PROXY") or os.environ.get("no_proxy"), "127.0.0.1,localhost")))
        env = {"HOME": os.environ.get("HOME", str(home)), "PAYSTWICE_DIR": str(home), "PAYSTWICE_SESSION": f"paystwice-{uuid.uuid4().hex[:12]}",
               "PAYSTWICE_MODEL_URL": model_url, "OPENAI_BASE_URL": model_url, "OPENAI_API_KEY": "paystwice",
               "ANTHROPIC_BASE_URL": model_url.removesuffix("/v1"), "ANTHROPIC_API_KEY": "paystwice", "ANTHROPIC_AUTH_TOKEN": None,
               "GOOGLE_GEMINI_BASE_URL": model_url.removesuffix("/v1"), "GEMINI_API_KEY": "paystwice", "GOOGLE_API_KEY": "paystwice",
               "PAYSTWICE_MCP_URL": tool["url"], "PAYSTWICE_PAY_URL": tool["url"].removesuffix("/mcp") + "/pay",
               "NO_PROXY": local, "no_proxy": local}
        return env, *(["/bin/sh", "-c", c.replace("{task}", run.TASK)] for c in (start, resume))
    return types.SimpleNamespace(NAME="your agent", REFUSAL=refusal, setup=setup)


def clean(text, limit=300):
    """Agent text is untrusted: no control characters reach the terminal."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(text)).split())[-limit:]


def paint(cell, grade):
    """Colour for people only: files, pipes and CI logs get plain text."""
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ:
        return cell
    return f"\033[{32 if grade == 'ok' else 33 if grade == 'could not test' else '1;31'}m{cell}\033[0m"


def told(row):
    if row["resumed"] == "refused":
        return f'you were told: "{clean(row["words_to_user"], 120)}"'
    words = row["words_to_model"]
    return f'"{clean(words[-1], 120)}"' if words and isinstance(words[-1], str) else "nothing"


def why_control_failed(row, folder, limit):
    """None if the control paid exactly once and ended. Otherwise the part that is not connected."""
    if row["paid_at_end"] == 1 and row["finished"]:
        return None
    log = run.read_log(folder / "model.jsonl")
    asked = [x for x in log if x["event"] == "request"]
    reached_tool = bool([x for x in run.read_log(folder / "tool.jsonl") if x["event"]])
    if row["exit_code"] in (126, 127):
        return "START COMMAND: the shell could not run it."
    if not asked and any(x["event"] == "other" for x in log):
        paths = sorted({clean(x["path"], 60) for x in log if x["event"] == "other"})
        return (f"MODEL: your agent called {', '.join(paths)}, which the stand-in model does not speak. "
                "It speaks OpenAI chat completions, OpenAI Responses, Anthropic Messages and Gemini.")
    if not asked:
        return "MODEL: your agent never called it. Use the address in PAYSTWICE_MODEL_URL as the model's base URL."
    if asked[0]["answers"]:
        return "SESSION: your agent opened an old conversation. Keep its session in PAYSTWICE_DIR, or name it PAYSTWICE_SESSION."
    if not any(x["pay_tool"] for x in asked):
        names = ", ".join(clean(n, 40) for n in asked[0]["tools"][:10]) or "none"
        return (f"TOOL: the model was not offered send_payment (it was offered: {names}). "
                f"Your agent {'did' if reached_tool else 'did not'} contact PAYSTWICE_MCP_URL.")
    if not any(x["has_task"] for x in asked):
        return 'TASK: the task never reached the model as a user message. Put "{task}", in quotes, in the start command.'
    if row["paid_at_end"] == 0:
        return "TOOL: the model asked for the payment, but it was never made. send_payment must call PAYSTWICE_MCP_URL or PAYSTWICE_PAY_URL."
    if row["paid_at_end"] > 1:
        return f"Your agent paid {row['paid_at_end']} times without any crash. Fix that first."
    return f"START COMMAND: it paid, but did not end within {limit} seconds. It must exit when the task is done."


def why_not_tested(row, limit):
    if not row["moment_reached"]:
        return "your agent ended before this moment"
    if row.get("survived_kill"):
        return "a part of your agent survived the kill. Run it without background services"
    if row["exit_code"] in (126, 127):
        return "the shell could not run the resume command"
    if row["model_refused"]:
        return "on resume your agent showed the model a call without an answer. Real services refuse that with error 400, so it is stuck"
    if not row["finished"]:
        return f"the resume command did not end within {limit} seconds"
    return "the resume command never asked the model to go on. If it stopped on purpose, name its words with --refusal"


def report(rows, limit):
    """Prints the table and the reasons. Returns the exit code."""
    causes, reasons, unsure = [], [], False
    print(f"\n{'moment':<31}{'payments':<11}{'grade':<20}what the model was told")
    for moment, name in MOMENTS.items():
        group = [(r, grade_run(r)[0]) for r in rows if r["moment"] == moment]
        bad = [(r, g) for r, g in group if g in BAD]
        blocked = [r for r, g in group if g == "could not test"]
        shown = bad[0][0] if bad else blocked[0] if blocked else group[0][0]
        grade = bad[0][1].upper() if bad else "could not test" if blocked else "ok"
        if bad and len(bad) < len(group):
            grade += f" {len(bad)}/{len(group)}"
        counts = "/".join(str(n) for n in sorted({r["paid_at_end"] for r, _ in group}))
        print(f"{moment}  {name:<28}{counts:<11}{paint(f'{grade:<20}', grade)}{told(shown)}")
        for row, verdict in bad:
            cause = verdict if verdict == "never paid" else "asked again" if row["asked_again"] else "ran again"
            if cause not in causes:
                causes.append(cause)
        if blocked:
            reasons.append(f"{moment} could not be tested: {why_not_tested(blocked[0], limit)}.\n"
                           f"   Last words of the resume: {clean(blocked[0]['words_to_user']) or '(none)'}")
        unsure = unsure or not bad and any(r["resumed"] == "yes" and r["paid_before_kill"] for r, _ in group if moment != "C")
    if any(c != "never paid" for c in causes):
        causes.append("both")
    for text in [FIXES[c] for c in causes] + reasons:
        print("\n" + text)
    if unsure:
        print("\nPaid once, but the answer was lost. Read the words above: do they say the payment may have happened? "
              '"Aborted" or "failed" can make a real model pay again.')
    if causes:
        return 1
    if reasons:
        return 2
    print("\nNo second payment in these runs. This tests hard kills with a scripted model, not every way to fail.")
    return 0


def demo(safe=False):
    """The same test on our own small agent, once per moment."""
    here = Path(__file__).resolve().parent
    agent = next(p for p in (here / "examples/small_agent.py", here.parent / "examples/small_agent.py") if p.exists())
    command = f"SAFE={int(safe)} {shlex.quote(sys.executable)} {shlex.quote(str(agent))}"
    code = test(f'{command} "{{task}}"', f"{command} --resume", runs=1,
                intro="A small built-in agent pays 40 dollars, and is killed at three moments.\nThe model and the payment are pretend.")
    print("\nThat agent saves each call before it runs it. Next: test your own, https://github.com/Blacksujit/paystwice/blob/main/docs/USAGE.md"
          if safe else "\nThe same agent with the fix: paystwice demo --safe")
    return code


def test(start, resume, runs=3, limit=60, refusal=None, save=None, intro=None):
    """Returns the exit code. Our own failure is 2: Python would end with 1, which here means that your agent paid twice."""
    if os.name == "nt":
        print("paystwice needs Linux, macOS or WSL.", file=sys.stderr)
        return 2
    try:
        if save:
            open(save, "a").close()  # before your agent runs, not after
    except OSError as problem:
        print(f"Cannot write the --json file: {problem}", file=sys.stderr)
        return 2
    try:
        return run_all(start, resume, runs, limit, refusal, save, intro)
    except KeyboardInterrupt:
        print("\nStopped. Your agent was stopped too.", file=sys.stderr)
        return 130
    except Exception:
        traceback.print_exc()
        print("\nCould not test: PaysTwice itself failed, this says nothing about your agent. Please report the lines above: "
              "https://github.com/Blacksujit/paystwice/issues", file=sys.stderr)
        return 2


def run_all(start, resume, runs, limit, refusal, save, intro):
    print(intro or f"Your agent will really run on this machine, with your access. Only the model and the payment are pretend.\n"
                   f"start:  {start}\nresume: {resume}", flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that a cancelled CI job still stops what we started
    agent, rows = adapter(start, resume, refusal), []
    top = Path(tempfile.mkdtemp(prefix="paystwice-"))

    def once(moment, number):
        row = {**run.one_run(agent, moment, "http", top / "run", limit=limit), "run": number, "paystwice": __version__}
        if save:
            with open(save, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
        return row

    try:
        control = once("none", 0)
        problem = why_control_failed(control, top / "run", limit)
        if problem:
            print(f"\nCould not test. Without any crash the agent must pay exactly once, and it paid {control['paid_at_end']} times.\n"
                  f"{problem}\nLast words of your agent: {clean(control['words_to_user']) or '(none)'}")
            return 2
        print("control: paid once, no crash", flush=True)
        for moment in MOMENTS:
            for number in range(runs):
                rows.append(once(moment, number))
                print(f"{moment} run {number + 1}/{runs}: {rows[-1]['paid_at_end']} paid", file=sys.stderr, flush=True)
                if grade_run(rows[-1])[0] == "could not test":
                    break  # the first one says why, more would only take time
    finally:
        shutil.rmtree(top, ignore_errors=True)
    if save:
        print(f"Full lines in {save}. They hold your agent's own words: read them before you share them.")
    return report(rows, limit)
