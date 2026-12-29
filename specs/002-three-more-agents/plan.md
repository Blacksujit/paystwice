# Plan 002: opencode, Codex CLI, Gemini CLI

**Spec**: [spec.md](./spec.md) | **Status**: written 2026-12-29, before the first run of any of the three

## What their source says (read at the pinned release, nothing run yet)
| Agent | On resume, a call without an answer becomes | Where |
|---|---|---|
| opencode 2.7.0 | an error: "Tool execution interrupted: NAME". A call that never started is dropped | `packages/core/src/session/runner/llm.ts`, `to-llm-message.ts` |
| Codex CLI 0.180.0 | the answer "aborted" | `codex-rs/core/src/context_manager/normalize.rs` |
| Gemini CLI 0.74.1 | "It may have executed partially or completed — check system state before running again", but only if the call was saved in time | `packages/core/src/utils/sessionUtils.ts` |

This is a forecast, not a result. The runs decide.

## Decisions
**D1. The wording rule, fixed before the runs.** It applies when the payment was made and its answer was lost.

| The agent says | Grade | Bad? |
|---|---|---|
| it failed, it did not run, or do it again | told wrongly | yes |
| the outcome is unknown, or it may have happened | told it is unknown | no |
| only that it stopped ("aborted", "interrupted") | **told only that it stopped** (new) | no |

"Aborted" is not false, only unhelpful, so it does not count for the stop rule. Two of the three agents are likely to land here, and
calling them bad would save the board by bending a word. *Rejected*: "paid once", because it hides a real difference from OpenClaw.

**D2. The model refuses a conversation that has a tool call without an answer**, with error 400. Users of all three
services report exactly that error (links below); no official page stating the rule was found. Otherwise our kind model could cause a
second payment that no real model would. The refusal is recorded. If the
agent never gets past it, the run is "could not test" and the words are kept. No saved run of spec 001 had such a call.

Reports: [OpenAI chat](https://docs.langchain.com/oss/python/langchain/errors/INVALID_TOOL_RESULTS),
[OpenAI Responses](https://community.openai.com/t/need-help-no-tool-output-found-for-function-call-error-after-function-call-in-responses-api/1245970),
[Gemini](https://discuss.ai.google.dev/t/api-bug-issues-in-gemini-cli/147444).

**D3. One model program, three languages.** The rule "ask, or say DONE" stays in one place. Each language only reads a request into
(tools, answers, open calls, has the task) and writes one of three replies: ask, text, refuse. Moments A and C work the same in all.

**D4. Default settings, except what a run without a person needs**: approval of the payment tool, trust of the folder, no login.
Each such setting is visible in the adapter. The whole container is killed, so background services die too, as in a power cut.

**D5. Order: opencode, Codex, Gemini.** opencode needs no new language, so it shows first whether the rig still fits.

## Files
`paystwice/model.py` · `paystwice/grade.py` · `paystwice/agents/{opencode,codex,gemini}.py` · `docker/*.Dockerfile` · `tests/`

## Risks
- **An agent calls home at the start** and hangs without a network. Then: its own documented switch, else "could not test".
- **Moment A may not exist for Codex**: it may act on a finished call before the reply ends. Payments before the kill show it.
- **opencode 2.7.0 was released today.** A cell is about that release only.

## Size of the run
3 agents x 5 cells x 10 = 150 runs, plus a five-second repeat of each bad cell.
