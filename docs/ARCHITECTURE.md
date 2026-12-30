# Architecture

**Status**: 2026-12-29, for review. One idea holds it together: **we own both ends, the model and the bank, so anything that goes
wrong in between was done by the agent.**

```
            scripted model  <------>  the agent under test  <------>  payment tool --> bank table (SQLite)
                  |                           ^                              |
                  +---- "moment reached" ---->|<---- "moment reached" -------+
                                              |
                                  runner: start, kill, resume
                                              |
                                  one JSON line per run --> grades --> page, terminal, exit code
```

## Parts
| Part | Job | Knows nothing about |
|---|---|---|
| `model.py` | plays a model: asks for one payment, says DONE once it has seen any answer. Speaks OpenAI chat, OpenAI Responses, Anthropic Messages and Gemini; each language only reads and writes, the rule is there once | which agent is calling |
| `tool.py` | the bank: saves the payment, then answers. MCP over HTTP or stdio, plus plain `POST /pay` | agents, grades |
| `run.py` | fresh folder, start, wait for the moment, kill, resume, count, write one line | grades, the page |
| `agents/*.py` | one per agent: config, start, resume, how a refusal looks | everything else |
| `grade.py` | turns saved lines into grades. Pure code, no files or network | how runs were made |
| `mine.py` | your own agent: two commands become an adapter, then the control check, the report and the exit code. Also `demo` | the six agents |
| `__main__.py` | the command line: `demo`, `test`, `repeat`, `board`, `table` | |

## The record: one line per run
`agent, version, moment, transport, run, paid_before_kill, paid_at_end, resumed (yes / refused / no), call_still_in_history,
words_to_model, words_to_user, exit_code, seconds, date`, and `paystwice` (our version) for your own agent

Grades and the page are always worked out from these lines, so a changed rule never needs new runs.

## Two ways to run
| | Our board | Your own agent |
|---|---|---|
| Where | container, no network, fixed versions | your machine, a temporary folder |
| What is killed | everything in the container | only the process group we started |
| Result | saved line, page | terminal report and exit code |

## Decisions
| Decision | Why | Rejected |
|---|---|---|
| Scripted model | same result every time, free, points at the program | real models: cost, noise, blames the model |
| Moments set off by our own model and tool | exact on any machine | timers |
| Python, standard library only | installs anywhere, small to audit | a test framework |
| One static page made from the saved lines | free to host, nothing to break, history in git | a web app with a database |
| Results stored in the repo | anyone can check or correct them with a pull request | a private store |

## Safety
- Agents and their output are untrusted. Board runs have no network and no keys. All agent text is escaped on the page.
- The command for your own agent never kills by name, only the group it started. It prints both commands before running them.
- It warns before running: the agent really runs on your machine, with whatever access you gave it.
- Saved text is cut to 2,000 characters and shown to you before you share it, because agents can print secrets.

- OpenAI, Anthropic and Gemini keys in the environment are replaced, so an agent that ignores our address cannot spend real money there.
- A failure of our own ends with exit code 2, never 1: 1 accuses the agent.

## Known limits
A scripted model shows what the program does, not how often it happens. Hard kill only. An agent that moves itself into the
background escapes our kill and is reported as "could not test". Windows works through WSL only in the first version.
