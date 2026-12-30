<p align="center">
  <a href="https://github.com/Blacksujit/paystwice">
    <img src="https://raw.githubusercontent.com/Blacksujit/paystwice/main/docs/images/hero.png" width="840"
         alt="PaysTwice: a robot dies while paying $40, restarts, and pays another $40. Does your AI agent pay twice?">
  </a>
</p>

<p align="center">
  <a href="https://pypi.org/project/paystwice/"><img src="https://img.shields.io/pypi/v/paystwice" alt="PyPI version"></a>
  <a href="https://pypi.org/project/paystwice/"><img src="https://img.shields.io/pypi/dm/paystwice" alt="PyPI downloads"></a>
  <a href="https://github.com/Blacksujit/paystwice/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/Blacksujit/paystwice/test.yml?branch=main&label=tests" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/dependencies-0-blue" alt="No dependencies">
  <a href="https://github.com/Blacksujit/paystwice/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT licence"></a>
</p>

# PaysTwice

**Kill your AI agent in the middle of a payment, restart it, and see if it pays twice.**

An agent sends $40 and dies before it hears back: a deploy, a full disk, a laptop going to sleep. You start it again. Does it know it already paid? I tried it on six known agents, and [one paid twice, every time](https://github.com/Blacksujit/paystwice/blob/main/docs/WRITEUP.md). This command asks the same question about yours.

## Quick start

Needs Python 3.10 or newer, on Linux, macOS or WSL. No other packages, no API key.

```bash
pip install paystwice
paystwice demo
```

![PaysTwice demo](https://raw.githubusercontent.com/Blacksujit/paystwice/main/docs/images/demo.gif)

That is a [small built-in agent](https://github.com/Blacksujit/paystwice/blob/main/examples/small_agent.py). Run `paystwice demo --safe` to see the same agent with the fix.

## Test your own agent

```bash
paystwice test --start 'python my_agent.py "{task}"' --resume 'python my_agent.py --resume'
```

The model and the payment are pretend. **Your agent is not:** it runs on your machine with the access you gave it.

## Features

- ⚡ **One command** to find out if your agent pays twice after a crash.
- 🎭 **Built-in demo** with a small agent that shows the bug and the fix.
- 🔌 **Plugs into your stack** via environment variables: OpenAI, Anthropic, Gemini, or your own model URL.
- 🛠️ **Zero dependencies** — a single Python package.
- 🧪 **CI-ready** — exit codes tell CI whether the run passed, failed, or could not test.

## How it works

1. PaysTwice plays both ends: a scripted model that asks for one payment, and a bank that writes each payment down.
2. The model or the bank stops answering at an exact moment, and your agent is killed there.
3. Your resume command runs, and we count the rows in the bank. What your agent says does not count.

Only the program around the model can cause a second payment, so the result is the same every time.

## Exit codes

| Exit code | Meaning |
|---|---|
| 0 | nothing bad in these runs |
| 1 | a run paid twice, or never paid |
| 2 | could not test, and why. Never a pass |

## Limits

- Hard kills and a scripted model. It shows what your program does, not how often it happens or what a real model would do next.
- Paid once can still hide a problem: if the outcome was unknown, read the words your agent passes on. "Aborted" can make a real model pay again.
- It speaks OpenAI chat completions, OpenAI Responses, Anthropic Messages and Gemini. Not Bedrock or Vertex.
- The bank is reached over HTTP. An agent that can only start MCP servers over stdio cannot be tested yet.
- No Windows without WSL, and no hosted agents that you cannot kill.

## Documentation

- [Usage guide](https://github.com/Blacksujit/paystwice/blob/main/docs/USAGE.md): connect, read the report, fix, run in CI
- [Architecture](https://github.com/Blacksujit/paystwice/blob/main/docs/ARCHITECTURE.md), [roadmap](https://github.com/Blacksujit/paystwice/blob/main/docs/ROADMAP.md) and [what went wrong while building it](https://github.com/Blacksujit/paystwice/blob/main/docs/LEARNING.md)
- [The six agents](https://github.com/Blacksujit/paystwice/blob/main/docs/WRITEUP.md) and [every run](https://github.com/Blacksujit/paystwice/blob/main/results/runs.jsonl)
- [Changelog](https://github.com/Blacksujit/paystwice/blob/main/CHANGELOG.md) · [Security](https://github.com/Blacksujit/paystwice/blob/main/SECURITY.md)

## Contributing

The most useful thing you can send is an agent it judges wrongly, or one you could not connect.
See [CONTRIBUTING.md](https://github.com/Blacksujit/paystwice/blob/main/CONTRIBUTING.md).

## Star history

<a href="https://star-history.com/#Blacksujit/paystwice&Date">
  <img src="https://api.star-history.com/svg?repos=Blacksujit/paystwice&type=Date" width="600" alt="Star history chart">
</a>

## Licence

[MIT](https://github.com/Blacksujit/paystwice/blob/main/LICENSE)
