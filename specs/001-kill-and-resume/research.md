# Papers to features: why agents pay twice (2026-12-29, session 44)
Question: what do papers say about agents repeating actions, and what should the scoreboard measure because of it? One bounded pass, 12 papers, all preprints or workshop papers. PDFs are NOT kept: links below.

## The three things that matter
1. **For failed or slow tool calls, the agent program barely matters.** LIMBO (arXiv 2609.29095, 25,930 runs) put GitHub Copilot CLI, Hermes and Codex CLI on the same faults: the program explained 0 to 3% of the differences, the model and the tool's own rules nearly all. Our runs agree so far: every non-kill column is clean in all three agents. A board built on timeouts would be a row of green ticks.
2. **Killed and resumed is where programs differ, and the opened papers do not compare shipped agents on it.** LIMBO has no crash or resume. IBM's crash paper (2612.00477) says it does not test a tool interrupted mid-run. Rubicon really crashes DBOS, Temporal and LangGraph (all apply the effect twice), but for Codex, Claude Code and Cursor it only re-asks the prompt. One web search found no side-by-side either. Not proven absent.
3. **Somebody is already testing this agent by agent.** GitHub user sha7doww, with the same method as ours (scripted model, kill, resume), reported it in goose 13739 (open), Claude Code 112826 (open), Hermes 159438 (closed as duplicate) and Gemini CLI 30427 (open, about Ctrl-C). No public board of theirs was seen; a paper may be coming (a guess). Credit them on the page.

## Paper to feature
| Paper | What it found | Feature or rule for the board |
|---|---|---|
| Rubicon, zenodo.org/records/23362959 | sweeps five crash points; dying before the send can lose the payment, dying after it can double it | kill at several moments, and count MISSING payments as well as double ones |
| same | without help from the tool, no program can guarantee exactly once after a crash | best grade is "says the outcome is unknown, check first", never "exactly once guaranteed" |
| same | on 30 runs agents reported success every time and were right 0 times (a setup built to fail) | count payments in the bank's own records, never trust the agent's report |
| LIMBO, arXiv 2609.29095 | 90% of runs with a duplicate were reported as completed | same rule; also show what the agent told the user |
| same | hidden automatic retries cut exactly-once success from 72% to 50% | keep the timeout and dropped-connection columns as a check, not as the headline |
| same | model choice explains 53% where checking can settle it | say plainly that a scripted model tests the program, not real-life frequency; real models are a later version |
| ACRFence, arXiv 2603.20625 | 10 of 10 restores doubled the payment, 0 of 10 without; lists reported issues in 12 frameworks | kill and resume is the headline column; that list is a source of agents to add |
| IBM, arXiv 2612.00477 | restoring the full conversation, tool results included, recovered every run exactly | second column: is the interrupted call still in the history after resume? This is the cause, and it is what a fix changes |
| RetryBench, arXiv 2610.15884 (abstract and opening only) | how a key is described moved one model from 10 of 40 to 39 of 40 correct | show the exact words each agent gives the model after a crash |
| Agent Recovery Gone Wrong, arXiv 2611.31554 | in recorded runs about 1 in 4 recoveries after a half-finished block did harm; a third of the harm is not a repeat | later: check the whole database (nothingelse), not only repeats |
| Anomalies, arXiv 2609.15397 | duplicated, missing and wrongly refunded effects come from the same unknown outcome | names for the grades: paid twice, not paid, told unknown, told wrongly |
| arXiv 2610.09142 (abstract only) | AppWorld's tests passed a duplicate write in 6 of 6 tasks | the line for the README: usual tests do not see this |

Only abstract or opening read, no feature taken: 2608.02645 (check before retry), 2611.20711 (AgentFaultBench), 2604.28138 (Crab), 2607.11098 (AgentCheck). LIMBO, Rubicon, 2612.00477 and 2609.15397 were read in large part, not to the last page.

## What this changes in our rig
- **Our `kill` covers ONE moment: while the tool is running.** "1 payment" for Hermes and OpenClaw means clean at that moment only. The Claude Code report is about a kill while the model's reply is still arriving; the Hermes report is about killing only the gateway process. We kill everything at once.
- Proposed kill moments: (a) reply still arriving, call already started, (b) tool running, (c) tool finished, result not saved, (d) before the call is sent (a payment can go missing). Plus how: hard kill, polite stop (SIGTERM), Ctrl-C.
- Proposed agents: goose, OpenClaw, Hermes, then Claude Code, Codex CLI, Gemini CLI, and others by the star rule. Licence and terms of closed ones NOT checked.
- The one-command test for "your own agent" needs only: how to start it, how to resume it, and an MCP or model address we can point at our scripted server.
