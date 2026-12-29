# PaysTwice roadmap (one page)

Updated 2026-12-29. This is the only roadmap. Specs live in `specs/0NN-*`. When an item is done, strike it.

| # | Item | Done when | State |
|---|---|---|---|
| R0 | PRD, roadmap, rules | founder says yes | approved 2026-12-29 |
| R1 | Three moments of death on goose, OpenClaw, Hermes (spec 001) | 9 cells, 10 runs each, every bad cell explained in source | spec, plan and tasks written; code next |
| R2 | Results page and README for those three | every cell opens its proof; readable on a phone | |
| R3 | One command to test your own agent | it reproduces the goose result, and tests one agent we did not prepare | |
| R4 | Three more agents: opencode, Codex CLI, Gemini CLI | same rules as R1 | |
| Gate | Stop rule: at least 2 of 6 agents with a bad cell | otherwise a short write-up, and stop | |
| R5 | Grow to 8 to 10 agents | only if the gate passed | |
| R6 | Publish: GitHub, PyPI, the page | founder's separate yes; affected maintainers handled as the founder decides | |

## Why these three next
All three have an open licence (MIT, Apache-2.0, Apache-2.0) and more than 100,000 stars. opencode comes first because
it should work with the scripted model we already have; the other two speak different model protocols, so each needs
an adapter. None has been run yet.

Claude Code waits: its repository shows no open licence, so its terms must be read first.

## Later, only if people ask
Real models, other kinds of stop (Ctrl-C, polite shutdown), checking the whole database instead of one payment.
