# PaysTwice roadmap (one page)

**Now: release 0.1.0 of the command for your own agent (spec 003). Built, tested and documented 2026-12-30; publishing needs the founder's
yes ([steps](./RELEASING.md)). The board and its page (004) stay stopped.**

**2026-12-30: no board. 1 of 6 agents has a bad cell, 2 were needed. Days 3 and 4 are replaced by one short write-up.**

Updated 2026-12-30. The only roadmap. Founder's rule: no beta, launch the complete first version in 3 to 4 days, then ship, break, iterate.

| Day | Work | Spec | Done when |
|---|---|---|---|
| 0 | PRD, architecture, specs, roadmap | all | ~~PRD approved~~; the rest pushed 2026-12-29 for review |
| 1 | Three moments on goose, OpenClaw, Hermes | [001](../specs/001-kill-and-resume/spec.md) | ~~150 runs saved, bad cells explained~~ done 2026-12-29: 1 of 3 agents has a bad cell |
| 2 | opencode, Codex CLI, Gemini CLI | [002](../specs/002-three-more-agents/spec.md) | ~~six rows, stop rule applied~~ done 2026-12-30: 1 of 6 |
| 3 | One command for your own agent, and the page | [003](../specs/003-test-your-own-agent/spec.md), [004](../specs/004-results-page/spec.md) | a stranger's agent tested from the README |
| 4 | Clean-machine check, image, release files, launch 0.1.0 | [005](../specs/005-launch/spec.md) | public, with the founder's yes |

**Stop rule, end of day 2**: fewer than 2 of 6 agents with a bad cell means no board. Publish a short write-up instead.

The agents now come before the page, a change from the first roadmap: it puts the stop rule before the page is built, not after.

## What could make it longer
1. **The three new agents.** None has been run yet, and two need a new model language. Limit: half a day each, then "could not test".
2. **A new bad cell.** It has to be explained in the source before it is published.
3. **Waiting for maintainers**, if we tell them first.

Machine time is small: the 150 runs of day 1 should take about half an hour, going by the first 420.

## After launch, by request
MCP over stdio for your own agent, tested recipes for the big frameworks, Bedrock and Vertex. More agents (Claude Code once its terms are read), Ctrl-C and polite stops, Windows without WSL, real models, checking the whole
database with [nothingelse](https://github.com/Blacksujit/nothingelse).
