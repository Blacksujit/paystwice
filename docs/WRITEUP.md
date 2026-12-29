# I killed six AI agents in the middle of a payment. One paid twice.

An agent sends 40 dollars, and dies before it hears back: the machine runs out of memory, or a deploy stops it.
You start it again. Does it know it already paid?

I tried it on six agents, at three moments, 10 times each. A script played the model, so nothing here is about how clever a model is.
Only the program around the model could cause a second payment.

| Agent | Killed while the reply was arriving | Killed while the payment ran | Killed just after the answer |
|---|---|---|---|
| Codex CLI 0.180.0 | paid once, model hears "aborted" | paid once, model hears "aborted" | paid once |
| Gemini CLI 0.74.1 | paid once | paid once, told to check first | paid once |
| goose 1.64.0 | paid once | **paid twice, every time** | paid once |
| Hermes 1.1.2 | not paid, asks you first | paid once, asks you first | paid once, asks you first |
| OpenClaw 2026.12.23 | paid once | paid once, told to check first | paid once |
| opencode 2.7.0 | paid once | paid once, model hears "interrupted" | paid once |

I had planned a public scoreboard. Before testing I set a rule: fewer than two failing agents, no scoreboard. Only one failed, so this
is the whole result.

## What the good ones do
They save the call *before* running it. After a crash, they tell the model the truth: the outcome is unknown, check first.
Gemini CLI says "It may have executed partially or completed — check system state before running again."

goose removes the unanswered call when it resumes, so the model never learns the payment had started.
[sha7doww reported this](https://github.com/aaif-goose/goose/issues/13739) in November, before me, and tested a fix.

## What "aborted" hides
Codex starts the payment while the model is still talking. In my runs its own session file said "completed, payment sent".
After the crash, the model heard one word: "aborted". My script stops there. A real model might read that as "it did not happen" and
pay again. I did not test that.

## If you build an agent
1. Save the call before you run it.
2. Never drop a call that has no answer.
3. Say "the outcome is unknown, check first", not "aborted".
4. Give each payment its own key, so the payment service can refuse the second one. Without help from the other side, no agent can
   promise "exactly once".

## Limits
One release of each agent, one payment tool, hard kills only, a scripted model. This shows what the programs do, not how often it happens.
Claude Code is not in the table; sha7doww has [an open report](https://github.com/anthropics/claude-code/issues/112826) about it.
I built the test with Claude, which is made by the same company.

Every run and the code to repeat it: [results](../results/runs.jsonl), [how to run it](../README.md).
