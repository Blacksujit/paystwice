# Tasks 002: opencode, Codex CLI, Gemini CLI

**Status**: started 2026-12-29

- [x] T001 New grade "told only that it stopped": PRD, failing test, code (D1)
- [x] T002 The model refuses a call without an answer; failing test, code (D2)
- [x] T003 opencode: image, adapter, one trial run per cell, read every output by hand
- [x] T004 opencode: full run, 50 runs
- [ ] T005 OpenAI Responses in the model, with a pretend client (acceptance check 2)
- [ ] T006 Codex: image, adapter, trial runs, full run
- [ ] T007 Gemini in the model, with a pretend client (acceptance check 2)
- [ ] T008 Gemini CLI: image, adapter, trial runs, full run
- [ ] T009 For each bad cell: five-second repeat, cause in the source, search of the open issues
- [ ] T010 Judge the exact words by D1; write down the reason
- [ ] T011 Apply the stop rule in writing, before any page work (acceptance check 3)
- [ ] T012 Update the learning ledger and roadmap; report to the founder

## Results so far
| Agent | A: reply still arriving | B: payment tool running | C: answer just received |
|---|---|---|---|
| opencode 2.7.0 | paid once | told only that it stopped, HTTP and stdio | paid once |

2026-12-29, 50 runs, each cell the same in 10 of 10. The control paid exactly once in 10 of 10.

- opencode hides MCP tools behind its `execute` tool by default ("Code Mode"), and we tested that default. At moment B the model hears
  "Tool execution interrupted: execute". The call itself, with the payment in it, stays in the conversation.
- The three agents of spec 001 were repeated once at moment B after the model program changed: same grades.
- **Stop rule so far**: 1 of 4 agents has a bad cell. Codex or Gemini must have one, or there is no board.
