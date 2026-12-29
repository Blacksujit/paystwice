# PaysTwice

Which AI agents pay twice when they crash, and one command to test yours.

**Status: tested six agents, stopped on 2026-12-30, not released.** Only one of six (goose) paid twice; the plan needed two, so there is no
board. [Results](specs/002-three-more-agents/tasks.md) · [Write-up draft](docs/WRITEUP.md). "PaysTwice" is a working name.

Repeat one cell of the board, in a container without network (needs Docker and Python 3.10 or newer, on Linux, macOS or WSL):
```
python3 -m paystwice repeat goose B
```
Moments: `A` the model's reply is still arriving, `B` the payment tool is running, `C` the answer was just handed to the model.
Tests: `python3 -m unittest discover -s tests -t .`

Read in this order:
1. [PRD](docs/PRD.md): the problem, what we build, how we know it worked, when we stop
2. [Roadmap](docs/ROADMAP.md): what comes first, on one page
3. [Spec 001](specs/001-kill-and-resume/spec.md): the first piece of work, with its [plan](specs/001-kill-and-resume/plan.md), [tasks](specs/001-kill-and-resume/tasks.md) and [research notes](specs/001-kill-and-resume/research.md)
4. [Architecture](docs/ARCHITECTURE.md), and the specs for [more agents](specs/002-three-more-agents/spec.md), [your own agent](specs/003-test-your-own-agent/spec.md), [the page](specs/004-results-page/spec.md) and [the launch](specs/005-launch/spec.md)
5. [Project rules](.specify/memory/constitution.md)
6. [Learning ledger](docs/LEARNING.md): mistakes and what we changed because of them
