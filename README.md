# PaysTwice

Kill your AI agent in the middle of a payment, start it again, and see if it pays twice.

An agent sends 40 dollars and dies before it hears back. You start it again. Does it know it already paid? I tried it on six known
agents, and [one paid twice, every time](docs/WRITEUP.md). This command asks the same question about yours.

## Test your agent
Needs Python 3.10 or newer, on Linux, macOS or WSL. No other packages, no API key, no cost: the model and the payment are pretend.
**Your agent is not pretend.** It runs on your machine with the access you gave it.

```
git clone https://github.com/Blacksujit/paystwice && pip install ./paystwice && cd paystwice
paystwice test --start 'python3 examples/small_agent.py "{task}"' --resume 'python3 examples/small_agent.py --resume'
```
```
moment                         payments   grade               what the model was told
A  reply still arriving        1          ok                  nothing
B  payment tool running        2          PAID TWICE          nothing
C  answer just received        1          ok                  "{"result": "payment sent"}"

Cause seen: after the restart the model asked for the payment again, because it was not shown the first call.
Fix: save the call before you run it. On resume keep it, with the answer "The outcome is unknown, check first".
```
Put `SAFE=1` in front of both commands to see the [same small agent](examples/small_agent.py) with the fix.

### Connect your own
1. **Model.** Point your agent at `PAYSTWICE_MODEL_URL`. If it reads `OPENAI_BASE_URL`, that is already done. The stand-in speaks OpenAI chat
   completions, OpenAI Responses and Gemini, not Anthropic's language yet.
2. **Payment tool.** Give your agent a tool called `send_payment`, with `to` and `amount`. Either add the MCP server at `PAYSTWICE_MCP_URL`, or
   let your own tool send `{"to": ..., "amount": ...}` with POST to `PAYSTWICE_PAY_URL`.
3. **Session.** Keep it in the folder `PAYSTWICE_DIR`, or name it `PAYSTWICE_SESSION`. Both are new for each run, and the same at start and resume.
4. **Two commands.** `--start` holds `"{task}"`, `--resume` goes on after the crash. Both run in a shell, in your current folder, and must end by
   themselves.

If a part is not connected, it stops before the first kill and says which one.

| Exit code | Meaning |
|---|---|
| 0 | nothing bad in these runs |
| 1 | a run paid twice, or never paid |
| 2 | could not test, and why. Never a pass |

Useful options: `--runs 10`, `--json FILE`, `--limit SECONDS`, and `--refusal WORDS` if your agent stops on purpose after a crash.

### What it does not tell you
It tests hard kills with a scripted model. It shows what your program does, not how often it happens or what a real model would do next.
If the outcome was unknown, read the words your agent passes on: "aborted" can make a real model pay again.

## The six agents
[Write-up](docs/WRITEUP.md) · [all results](specs/002-three-more-agents/tasks.md). There is no scoreboard: only one of six paid twice, and the plan needed two.
Repeat one result in a container without network (needs this repository and Docker): `python3 -m paystwice repeat goose B`

## How it is built
[PRD](docs/PRD.md) · [roadmap](docs/ROADMAP.md) · [architecture](docs/ARCHITECTURE.md) · [this command's spec](specs/003-test-your-own-agent/spec.md) ·
[project rules](.specify/memory/constitution.md) · [learning ledger](docs/LEARNING.md)

Tests: `python3 -m unittest discover -s tests -t .` · MIT licence
