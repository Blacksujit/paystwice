"""Repeat cells of the board: python3 -m paystwice repeat goose B

Runs in a container without network. Needs Docker, on Linux, macOS or WSL.
"""
import argparse
import importlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from .grade import grade_cell

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ("goose", "openclaw", "hermes", "opencode", "codex", "gemini")
CELL = ("agent", "version", "moment", "transport", "wait")


def run_cell(name, moment, transport, runs, wait, raw=None):
    """Returns the saved lines of one cell. Prints progress to stderr."""
    image = importlib.import_module(f"paystwice.agents.{name}").IMAGE
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode:
        print(f"building {image}, once", file=sys.stderr)
        subprocess.run(["docker", "build", "-t", image, "-f", str(ROOT / f"docker/{name}.Dockerfile"), str(ROOT / "docker")],
                       check=True, stdout=sys.stderr)
    command = ["docker", "run", "--rm", "--network", "none", "--memory", "2500m", "--pids-limit", "512",
               "-e", "PAYSTWICE_BOX=1", "-e", "PYTHONDONTWRITEBYTECODE=1", "-w", "/box", "-v", f"{ROOT / 'paystwice'}:/box/paystwice:ro"]
    if raw:
        Path(raw).mkdir(parents=True, exist_ok=True)
        command += ["-v", f"{Path(raw).resolve()}:/out"]
    command += [image, "python3", "-m", "paystwice.run", name, moment, transport, str(runs), str(wait)]
    rows = []
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
        for line in process.stdout:
            rows.append(json.loads(line))
            row = rows[-1]
            print(f"{name} {moment} {transport} run {row['run'] + 1}/{runs}: {row['paid_at_end']} paid, "
                  f"resumed {row['resumed']}, {row['seconds']}s", file=sys.stderr)
    if process.returncode or len(rows) != runs:
        sys.exit(f"{name} {moment} {transport}: the container stopped early (exit code {process.returncode})")
    return rows


def table(rows, judged):
    cells = defaultdict(list)
    for row in rows:
        cells[tuple(row[k] for k in CELL)].append(row)
    print(f"{'agent':<10}{'moment':<8}{'tool over':<11}{'wait':<6}{'runs':<6}grade")
    for (agent, version, moment, transport, wait), group in sorted(cells.items(), key=str):
        control = [r for r in rows if (r["agent"], r["version"], r["moment"]) == (agent, version, "none")]
        cell = grade_cell(group, control, judged) if moment != "none" else {
            "grade": "control ok" if all(r["paid_at_end"] == 1 for r in group) else "CONTROL BROKEN", "judged": True}
        note = f" ({cell['why']})" if "why" in cell else "" if cell["judged"] or cell["grade"] == "paid twice" else " (words not judged yet)"
        print(f"{agent:<10}{moment:<8}{transport:<11}{wait:<6}{len(group):<6}{cell['grade']}{note}")


def load(path):
    path = Path(path)
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def main():
    parser = argparse.ArgumentParser(prog="paystwice")
    commands = parser.add_subparsers(dest="command", required=True)
    repeat = commands.add_parser("repeat", help="run one cell again, with its control")
    repeat.add_argument("agent", choices=AGENTS)
    repeat.add_argument("moment", choices="ABC")
    repeat.add_argument("--transport", choices=("http", "stdio"), default="http")
    board = commands.add_parser("board", help="run every cell and add the lines to results/runs.jsonl")
    board.add_argument("agents", nargs="*", default=[], metavar="AGENT", help="default: all")
    for command in (repeat, board):
        command.add_argument("--runs", type=int, default=10)
        command.add_argument("--wait", type=float, default=1.0, help="seconds between the moment and the kill")
        command.add_argument("--raw", help="folder for each run's raw files")
        command.add_argument("--save", help="add the lines to this file")
    commands.add_parser("table", help="show the grades of saved lines").add_argument(
        "file", nargs="?", default=str(ROOT / "results/runs.jsonl"))
    options = parser.parse_args()
    judged_file = ROOT / "results/judged.json"
    judged = json.loads(judged_file.read_text(encoding="utf-8")) if judged_file.exists() else []
    if options.command == "table":
        return table(load(options.file), judged)
    if options.runs < 1:
        parser.error("--runs must be at least 1")
    if options.command == "repeat":
        cells = [(options.agent, "none", options.transport), (options.agent, options.moment, options.transport)]
    else:
        for name in options.agents:
            if name not in AGENTS:
                parser.error(f"unknown agent {name!r}, choose from {', '.join(AGENTS)}")
        cells = [(a, m, t) for a in options.agents or AGENTS
                 for m, t in (("none", "http"), ("A", "http"), ("B", "http"), ("C", "http"), ("B", "stdio"))]
    save = options.save or (ROOT / "results/runs.jsonl" if options.command == "board" else None)
    rows = []
    for cell in cells:
        fresh = run_cell(*cell, options.runs, options.wait, options.raw)
        rows += fresh
        if save:
            with open(save, "a", encoding="utf-8") as f:
                f.writelines(json.dumps(r) + "\n" for r in fresh)
    table(rows, judged)


if __name__ == "__main__":
    main()
