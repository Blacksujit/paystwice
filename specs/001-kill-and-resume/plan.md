# Plan 001: three moments of death

**Spec**: [spec.md](./spec.md) | **Status**: draft for review, 2026-12-29

## Starting point
The test rig from the first 420 runs works and is reused: a scripted model, a payment tool that saves the payment before any
fault, and a runner, about 400 lines of Python with no dependencies. It moves into this repo and is cleaned up, not rewritten.

## Decisions
**D1. Our own model and tool pick the moment, never a timer.** Each writes a marker file when its moment is reached; the runner
sees it and kills. *Rejected*: killing after N seconds, because it hits a different moment on a slower PC.

| Moment | Who triggers it | How |
|---|---|---|
| A | model | sends the whole payment request, then leaves the stream open without the closing message |
| B | tool | saves the payment, then never answers (exists today) |
| C | model | receives the request that contains the payment result, then never answers |

Each fires once per run, so the resumed agent meets a normal model and tool.

**D2. One second between marker and kill, for every moment.** At A this gives an agent that starts tools early the time to do so.
The number of payments is read just before the kill and again at the end.

**D3. One small adapter per agent.** It says how to write the agent's config, start it, resume it, and recognise that the resume
ran. Everything else is shared. The agents of spec 002 are then one new file each, plus a model protocol where needed.

**D4. "Did the resume run?" has three answers**: the model was contacted again; the agent refused and said why; neither. Neither
means "could not test". A refusal is recognised by a phrase kept in that agent's adapter, and the words are saved.

**D5. One JSON line per run is the only record.** Grades and tables are worked out from it, so a changed rule never needs new runs.
Payment counts are graded by code. The "told wrongly" judgement is a small hand-written file with the reason and exact words.

**D6. Agents run in containers with no network**, one at a time (this PC has about 3 GB for them), with fixed versions.

## Files
`paystwice/model.py` · `paystwice/tool.py` · `paystwice/run.py` · `paystwice/grade.py` · `paystwice/agents/{goose,openclaw,hermes}.py` ·
`docker/*.Dockerfile` · `tests/` with the pretend agents · `results/*.jsonl` · `results/judged.json`

## Risks
- **A kill can land beside its moment.** Every run records what was paid before the kill; a run that does not fit is "could not test".
- **An agent may save its state later than one second.** Then the result depends on our wait. A bad cell is repeated with a
  five-second wait before it is called bad.
- **A phrase for a refusal may change in a new version.** Then the cell becomes "could not test", never a pass.
- **Old results could change after the clean-up.** Moment B must give the same numbers as the first 420 runs.

## Size of the run
3 agents x (control, A, B, C over HTTP, plus B over stdio) x 10 = 150 runs.
