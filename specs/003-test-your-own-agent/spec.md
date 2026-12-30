# Spec 003: test your own agent

**Status**: restarted by the founder 2026-12-30. The board (spec 004) stays stopped by its rule; this command never depended on it.
**Purpose**: the write-up tells you about other people's agents. This tells you about yours, in one command.

```
pip install paystwice
paystwice test --start 'python my_agent.py "{task}"' --resume 'python my_agent.py --resume "continue"'
```

What you see (layout, not a real result):
```
moment                         payments   grade        what the model was told
A  reply still arriving        1          ok           nothing
B  payment tool running        2          PAID TWICE   nothing
C  answer just received        1          ok           "payment sent"
```

## Requirements
- FR-001: The agent gets three addresses in its environment: `PAYSTWICE_MODEL_URL` (also set as `OPENAI_BASE_URL`),
  `PAYSTWICE_MCP_URL`, and `PAYSTWICE_PAY_URL` for agents with hand-written tools. The payment tool must be called `send_payment`.
- FR-002: Exit code 0: nothing bad. 1: any run paid twice or never paid. 2: could not test. 2 is never shown as a pass, and 1 wins over 2.
- FR-003: Default 3 runs per moment; `--runs 10` for a result you want to publish. `--json FILE` writes the full lines.
- FR-004: Before testing it runs the control once. If that does not pay exactly once, it stops and says which part is not
  connected: the start command, the model, the task, or the tool. The resume command is checked at the first kill.
- FR-005: The safety rules in ARCHITECTURE.md hold: own process group only, commands printed first, a clear warning.
- FR-006: A bad result ends with the cause seen in the run and the fix. Two causes look the same from outside and need different
  fixes: the model asked again because it never saw the first call, or the program ran the saved call again by itself.

Added 2026-12-30, gaps found while planning:
- FR-007: The commands run in a shell, in the folder you are in, with your own HOME, because your agent's settings live there. Each run gets an
  empty folder `PAYSTWICE_DIR` and a new name `PAYSTWICE_SESSION`, the same at start and resume, to keep its session in.
- FR-008: If the first model call already holds a payment answer, the agent opened an old conversation. That is its own message.
- FR-009: An agent that does not stream can be tested too. At moment A it is killed while it waits for the whole reply.
- FR-010: A part of the agent that survives the kill makes the run "could not test". We see it because its connection to us stays open.
- FR-011: An agent that stops on purpose after a crash passes only if you name its words: `--refusal "may already have"`.
- FR-012: The real `OPENAI_API_KEY` is not passed to the agent, and a proxy setting does not send our local traffic elsewhere.
- FR-013: Words are never judged by us. When the outcome was unknown, the report shows the words and asks you to read them.

Added 2026-12-30, before the first release:
- FR-014: Agents that speak Anthropic's language (Messages API, streamed or not) can be tested. A call must be answered in the very next user
  message, before any other text; otherwise the stand-in refuses with error 400, as the real service does.
- FR-015: Extends FR-012. The agent never gets your real OpenAI, Anthropic or Gemini key from the environment, and the usual address variables of
  all three point at the stand-in. Before this, an agent that ignored our address could have called a real service with a real key.
- FR-016: A failure of PaysTwice itself is exit code 2, never 1. Before this, any crash of ours ended with 1, which means "paid twice". A
  `--json` file that cannot be written is found before your agent runs. Ctrl-C stops what we started and ends with 130.
- FR-017: `paystwice demo` tests a small built-in agent, and `--safe` the same agent with the fix, so that you can see a result before you
  connect anything.
- FR-018: `paystwice --version`, and the version in every saved line.

## Acceptance checks
1. The pretend agents give the expected grades and exit codes, on Linux and macOS.
2. A small agent we did not write is tested using only the README.
3. A process started before the test, with the same name as the agent, is still alive afterwards.
4. A wrong start command, a missing resume and an unused model address each give their own clear message.
5. The installed package works outside this repository, `demo` included.
6. The official OpenAI, Anthropic and Google Python packages talk to the stand-in without changes, streamed and not.

## Not in scope
Windows without WSL, hosted agents we cannot kill, real models, checking anything but the payment, payment tools started by the agent over
stdio, models reached through Bedrock or Vertex.
