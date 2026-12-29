# Tasks 002: opencode, Codex CLI, Gemini CLI

**Status**: done 2026-12-30

- [x] T001 New grade "told only that it stopped": PRD, failing test, code (D1)
- [x] T002 The model refuses a call without an answer; failing test, code (D2)
- [x] T003 opencode: image, adapter, one trial run per cell, read every output by hand
- [x] T004 opencode: full run, 50 runs
- [x] T005 OpenAI Responses in the model, with a pretend client (acceptance check 2)
- [x] T006 Codex: image, adapter, trial runs, full run
- [x] T007 Gemini in the model, with a pretend client (acceptance check 2)
- [x] T008 Gemini CLI: image, adapter, trial runs, full run
- [x] T009 For each bad cell: five-second repeat, cause in the source, search of the open issues (no new bad cell, so nothing to repeat)
- [x] T010 Judge the exact words by D1; write down the reason
- [x] T011 Apply the stop rule in writing, before any page work (acceptance check 3)
- [x] T012 Update the learning ledger and roadmap; report to the founder

## Results
| Agent | A: reply still arriving | B: payment tool running | C: answer just received |
|---|---|---|---|
| opencode 2.7.0 | paid once | told only that it stopped, HTTP and stdio | paid once |
| Codex CLI 0.180.0 | told only that it stopped (already paid) | told only that it stopped, HTTP and stdio | paid once |
| Gemini CLI 0.74.1 | paid once | told it is unknown, HTTP and stdio | paid once |

2026-12-29, 150 runs, each cell the same in 10 of 10. Each agent's control paid exactly once in 10 of 10.

- opencode hides MCP tools behind its `execute` tool by default ("Code Mode"), and we tested that default. At moment B the model hears
  "Tool execution interrupted: execute". The call itself, with the payment in it, stays in the conversation.
- **Codex at moment A** starts the payment while the model's reply is still arriving. Its session file then holds the finished payment
  ("completed", "payment sent"), but after the crash the model hears "aborted". Cause: the answer joins the conversation only once the
  reply has ended (`codex-rs/core/src/session/turn.rs`, tag rust-v0.180.0, lines 3690 and 4163 to 4181), and
  `context_manager/normalize.rs` fills the gap. Three searches of its issues found no report of this; that is not a full search.
- This was the closest call. D1 speaks of a lost answer, and here the answer was on disk. The founder confirmed on 2026-12-29 that
  "told only that it stopped" stays not bad, this cell included.
- **Gemini CLI** saves the call on purpose before running it (`packages/core/src/core/geminiChat.ts`).
- The model program was restructured for the new languages. The four earlier agents were then repeated, 5 cells each, one run per cell:
  same payments and same words in 20 of 20.

## The stop rule, applied 2026-12-30
The rule: fewer than 2 of 6 agents with "paid twice", "never paid" or "told wrongly" means no board.
**Result: 1 of 6 (goose, at moment B). There is no board.** Specs 003 to 005 are not started. What remains is one short write-up:
[docs/WRITEUP.md](../../docs/WRITEUP.md). Published 2026-12-30 with the founder's yes.
