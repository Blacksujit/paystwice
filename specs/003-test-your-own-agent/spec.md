# Spec 003: test your own agent

**Purpose**: the board tells you about other people's agents. This tells you about yours, in one command.

```
pip install paystwice
paystwice test --start 'python my_agent.py "{task}"' --resume 'python my_agent.py --resume "continue"'
```

What you see (layout, not a real result):
```
moment                         payments   what your agent was told      grade
A  reply still arriving        1          nothing                       ok
B  payment tool running        2          nothing                       PAID TWICE
C  answer just received        1          "payment sent"                ok
```

## Requirements
- FR-001: The agent gets three addresses in its environment: `PAYSTWICE_MODEL_URL` (also set as `OPENAI_BASE_URL`),
  `PAYSTWICE_MCP_URL`, and `PAYSTWICE_PAY_URL` for agents with hand-written tools. The payment tool must be called `send_payment`.
- FR-002: Exit code 0: nothing bad. 1: paid twice or never paid. 2: could not test. 2 is never shown as a pass.
- FR-003: Default 3 runs per moment; `--runs 10` for a result you want to publish. `--json` writes the full lines.
- FR-004: Before testing it runs the control once. If that does not pay exactly once, it stops and says which part is not
  connected: the model, the tool, or the resume command.
- FR-005: The safety rules in ARCHITECTURE.md hold: own process group only, commands printed first, a clear warning.
- FR-006: A bad result ends with the usual cause and the fix: keep the unanswered call, and tell the model its outcome is unknown.

## Acceptance checks
1. The four pretend agents from spec 001 give the expected grades and exit codes, on Linux and macOS.
2. A small agent we did not write is tested using only the README.
3. A process started before the test, with the same name as the agent, is still alive afterwards.
4. A wrong start command, a missing resume and an unused model address each give their own clear message.

## Not in scope
Windows without WSL, hosted agents we cannot kill, real models, checking anything but the payment.
