# Plan 003: test your own agent

**Spec**: [spec.md](./spec.md) | **Status**: written 2026-12-30, before the code

## Decisions
**D1. Reuse `one_run`.** Your agent is one more adapter, made from two commands. The kill, the count and the grades are the ones
the six agents were tested with. *Rejected*: a second runner.

**D2. A shell runs the commands.** You write what you would type, with `cd`, variables and quotes. It is your own command on your
own machine, so this gives nobody new access. *Rejected*: splitting the text ourselves.

**D3. Death is proven by the open connection.** At each moment our model or bank holds a request open. When the agent dies, the system
closes it, on Linux and macOS alike. Still open two seconds after the kill means something survived. *Rejected*: searching the
process list by name, which could touch other people's processes.

**D4. More payments after the kill prove the resume ran**, even when the agent never calls the model again.

**D5. Stop repeating a moment that cannot be tested.** The first run says why; more runs would only take time.

## Files
`paystwice/mine.py` new: commands to adapter, control check, report, exit code · `run.py`: survivors, who asked again ·
`model.py`, `tool.py`: hold the connection, `POST /pay`, moment A without streaming · `pyproject.toml` · `examples/small_agent.py` · tests

## Risks
- **The agent really runs on your machine.** Only the payment is pretend. Said before every test.
- **A mistake in the setup looks like a clean result.** So nothing counts without a control that paid once, a kill that landed and a
  resume that ran.
