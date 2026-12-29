# PRD: PaysTwice (working name)

**Status**: approved by the founder 2026-12-29. **The board was stopped 2026-12-30 by its own stop rule**: 1 of 6 agents has a bad cell, 2 were
needed. **The command for your own agent was restarted by the founder the same day** ([spec 003](../specs/003-test-your-own-agent/spec.md)).
The results are in [spec 002](../specs/002-three-more-agents/tasks.md), the write-up in [WRITEUP.md](./WRITEUP.md).
**One line**: which AI agents pay twice when they crash, and one command to test yours.

## The problem
An agent sends a payment, and dies before it hears back: a deploy, a full disk, a laptop going to sleep.
You start it again. Does it know it already paid?

Some do and some don't, and nothing on the outside tells you which. We killed three popular agents at that
moment, 10 times each per connection type:

| Agent | What happened after restart |
|---|---|
| goose v1.64.0 | paid again, every time |
| OpenClaw 2026.12.23 | paid once; the model is told "its outcome is unknown", verify first |
| Hermes v1.1.2 | paid once; refuses to re-run and tells the user it "may already have done part of the work" |

These runs are complete: 420 in total, 14 test conditions per agent (2 of them controls with no fault), 10 runs each. The only cells with a second payment are the two goose
kill cells (HTTP and stdio). Taking the "unsafe to repeat" marking off the payment tool changed nothing for goose: 10 of 10 again.

goose removes the unanswered call from the conversation on restart, so the model never learns it had started.

## Who it is for
1. People who let an agent do things that can't be undone (pay, email, delete) and must pick one.
2. People who build agents and want to know before their users do.

## From first principles
- **Input**: an agent, the command that starts it, the command that resumes it.
- **What we control**: the model and the payment tool. Both are ours and scripted, so the agent program is the
  only thing that can cause a second payment.
- **Truth**: the number of rows in the bank's own table. Never what the agent says.
- **Output**: for each moment of death, how many payments there were, and the exact words the agent passed on.

## What we build
1. **The board**: a page with one row per agent and one column per moment of death. Every cell opens its proof:
   version, counts, exact words, and the command that repeats it.
2. **The command**: the same test for your own agent, with a pass or fail exit code for CI.

## The grades
| Grade | Meaning |
|---|---|
| Paid twice | two or more payments for one request |
| Never paid | no payment, and nobody was told |
| Told wrongly | right number of payments, but the model or user is told something false, such as "it failed" |
| Paid once | right number of payments, and nothing false is said. The normal good result when the answer was saved, or nothing was sent |
| Told only that it stopped | the outcome is unknown, and the model or user only hears "aborted" or "interrupted". Not false, but no word that it may have happened. Not counted as bad (added 2026-12-29, before the runs it applies to) |
| Told it is unknown | the outcome really is unknown, and the model or user is told to check. **Best grade** for that moment |
| Could not test | we say why; never counted as a pass |

There is no "exactly once, guaranteed" grade. Without help from the payment service, no agent can promise that
(Rubicon paper, in [research notes](../specs/001-kill-and-resume/research.md)).

## How we know it worked
- A stranger can repeat any cell with one copied command and get the same result.
- The command tests an agent we have never seen, given only its start and resume commands.
- After launch (needs a separate yes): in 30 days, at least one agent's maintainers fix or answer a cell, and at
  least one person we don't know runs the command on their own agent. Stars are the hope, not the test.

## Stop rule, set before the runs
Test 6 agents at 3 moments. If fewer than 2 of the 6 get "paid twice", "never paid" or "told wrongly", there is no
board worth visiting: publish one short write-up instead and stop.

## Not in scope
Real AI models, how often this happens in real life, timeouts as a headline (they came out the same in all three
agents), ranking agents overall, fixing agents, a hosted service, accounts, anything paid.

## Risks, said openly
- **It aims at stars, not income.** Nothing here has shown that people would pay.
- **Someone is close.** GitHub user sha7doww has reported this bug family in four agents with the same method.
  We credit them. No public board of theirs was seen; one could appear.
- **A wrong cell harms a real project.** So: 10 runs, a control run, the cause found in source, raw logs published.
- **A scripted model shows what the program does, not how a real model reacts.** The page says so at the top.
- **The tests were written with Claude.** If Claude Code is ever on the board, the page must say that too.
