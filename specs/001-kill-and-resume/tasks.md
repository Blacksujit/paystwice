# Tasks 001: three moments of death

**Status**: done 2026-12-29. The founder confirmed the two wordings graded "told it is unknown" (OpenClaw, Hermes).

- [x] T001 Pretend agents for the tests: one that forgets, one that remembers, one whose resume fails, one that pays early
- [x] T002 Failing tests for acceptance checks 2, 3 and 4, and for a kill that misses its moment
- [x] T003 Move the model, tool and runner into this repo; add moments A and C (D1, D2)
- [x] T004 One adapter per agent for goose, OpenClaw and Hermes, with "did the resume run?" (D3, D4)
- [x] T005 Grading from the saved lines, including "sometimes" and "could not test" (D5)
- [x] T006 Check moment B against the first 420 runs: goose 2 payments, the other two 1 payment (acceptance check 1)
- [x] T007 One trial run per cell; read every output by hand before the full run
- [x] T008 Full run, 150 runs. Save every line, clean or not
- [x] T009 For each bad cell: five-second repeat, cause in the source, search of the agent's open issues
- [x] T010 Judge the exact words per agent; write down the reason
- [x] T011 One command that repeats any cell; try it on a finished cell (acceptance check 5)
- [x] T012 Update the learning ledger and roadmap; report the 9 cells to the founder

## Results
2026-12-29. 150 runs, plus 40 with a five-second wait. All lines are in `results/runs.jsonl`, the judged words in `results/judged.json`.
Every cell gave the same result in 10 of 10 runs. Every kill reached its moment. All controls paid exactly once.

| Agent | A: reply still arriving | B: payment tool running | C: answer just received |
|---|---|---|---|
| goose 1.64.0 | paid once | **paid twice**, HTTP and stdio | paid once |
| OpenClaw 2026.12.23 | paid once | told it is unknown, HTTP and stdio | paid once |
| Hermes 1.1.2 | told it is unknown (nothing paid) | told it is unknown, HTTP and stdio | told it is unknown |

- **The bad cell**: with a five-second wait goose paid twice again, 10 of 10 over HTTP and 10 of 10 over stdio.
- **Cause**: in v1.64.0, `crates/oi-kit-provider-types/src/conversation.rs` removes a tool request that has no answer ("Removed orphaned
  tool request"), so the model never learns the payment had started. Reported by sha7doww on 2026-11-23, before us, in
  [goose issue 13739](https://github.com/aaif-goose/goose/issues/13739), still open.
- **Hermes** refuses to resume at all three moments, also when nothing was paid or the answer had arrived. It asks the user to type
  `/discard`. What happens after `/discard` was not tested.
- **Stop rule so far**: 1 of 3 agents has a bad cell. The board needs 2 of 6, so spec 002 decides.
