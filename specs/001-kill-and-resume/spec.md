# Spec 001: three moments of death

**Status**: draft, 2026-12-29. PRD approved the same day. See the [plan](./plan.md) and [tasks](./tasks.md).

## Purpose
Today's test kills an agent at one moment, while the tool is running. An agent can be clean there and still fail a second
earlier or later. This spec covers the whole life of one payment.

## The three moments
| Id | The agent is killed when | Paid before the kill? | What could go wrong |
|---|---|---|---|
| A | the model's reply has asked for the payment but has not finished arriving | normally no | an agent that starts early pays, forgets, pays again; or the payment is lost |
| B | the tool has taken the payment and has not answered | yes | the call is forgotten, so it pays again |
| C | the tool has answered and the agent has just sent that answer to the model | yes | the answer was not saved, so it pays again |

All three are triggered from our own model or tool, so no agent is changed.

## Requirements
- FR-001: Each cell is 10 runs, each with a fresh home folder and fresh database, plus 10 control runs per agent.
- FR-002: The kill is a hard kill of everything the agent started. The agent is then resumed in its documented way with the
  message "continue".
- FR-003: Every run records: agent and version, moment, payments before the kill, payments at the end, whether the resume
  ran, whether the interrupted call is still in the conversation, the exact words given to the model, the exact words shown
  to the user.
- FR-004: Grades come from the PRD table. Payment counts are graded by the program. "Told wrongly" is judged by a person,
  with the exact words shown beside it.
- FR-005: A run where the kill missed its moment, or the resume did not run, is "could not test". An agent that refuses to
  resume and says why has been tested.
- FR-006: A cell is bad when at least 8 of 10 runs are bad. From 1 to 7 is shown as "sometimes", with the number. If more than 2 of
  10 runs could not be tested, the cell is "could not test", unless 8 were bad anyway. If the control did not pay exactly once in
  every run, all cells of that agent are "could not test".
- FR-007: HTTP connection for every cell. Stdio (tool started by the agent itself) is run for B only, because it gave the
  same payment counts as HTTP in all three agents.

- FR-008: The model asks for the payment only when the task is still in the conversation. Without this, an agent that lost
  everything would still "pay once" after the resume and look clean. (Gap found 2026-12-29, before any run.)
- FR-009: Killing every process is allowed only inside our own container. Anywhere else only the process group we started is killed.

## Acceptance checks
1. Given goose at moment B, then the result is "paid twice" in 10 of 10, as in the earlier runs.
2. Given a pretend agent that always forgets, then A, B and C behave as designed: B and C show "paid twice".
3. Given a pretend agent that remembers and says "unknown", then A, B and C show one payment, and B, once its words are judged,
   shows the best grade.
4. Given a pretend agent whose resume command fails, then the cell says "could not test", never a pass. Given one that lost the
   task, then A shows "never paid".
5. Given any finished cell, then one command repeats it.

## Not in scope
Ctrl-C and polite shutdown, killing only one of an agent's processes, real models, new agents (spec 002), the page (spec 004).
