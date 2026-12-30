# Learning ledger
One line of what happened, one line of what we do now. Newest first.

- **2026-12-30. Our own crash would have accused the agent.** Python ends with code 1 after an error, and 1 is our "paid twice". A wrong path for
  `--json` was enough. → Our failures end with 2, and a test makes the runner fail on purpose.
- **2026-12-30. "No cost" was not guaranteed.** Only the OpenAI key was replaced. An agent that ignored our address could have called Anthropic or
  Google with a real key. → All three are replaced, and a test looks for a real key in the agent's environment.

- **2026-12-30. The command hung on macOS, and all tests on Linux were green.** Python's web server looks up the machine's name when it
  starts: 35 seconds on the macOS test machine, 0.11 on Linux. → Our servers skip the lookup, and every push is tested on both systems.

- **2026-12-30. The same double payment has two causes with different fixes.** The model asks again, or the program runs the saved call again
  by itself. → Record who asked, and print the fix for the cause that was seen.
- **2026-12-30. "Could not test" was a finding for a real user.** An outside agent showed the model a call without an answer, which real
  services refuse, so its conversation is stuck after a crash. → The report says that in words, not only "could not test".

- **2026-12-30. The stop rule ended the board: 1 of 6.** 1 of 3 looked like it could be a pattern, and PRD, architecture and
  five specs were written on it. → Test the cheapest version of "is this common?" before writing specs for a product.
- **2026-12-30. The source forecast for moment B was right for all three agents** (opencode, Codex, Gemini).
  → Read how an agent handles an unanswered call first. Use runs to confirm, and to find what reading missed: Codex paying at moment A.
- **2026-12-29. A borderline case came up after the rule was fixed.** Codex had the answer on disk and still said "aborted". Calling it bad
  would have saved the board. → The rule stayed. Doubts go to the founder with both readings, not into the grade.

- **2026-12-29. Our model was kinder than a real service, and could have accused an agent falsely.** It accepted a tool call without an
  answer and asked for the payment again, which came out as "paid twice". Users of the real services report error 400 for that.
  → The model refuses such a conversation too, and a pretend agent proves it comes out as "could not test".
- **2026-12-29. A control with 0 payments was our gap, not the agent's.** opencode offers MCP tools through a script tool, so our model
  never saw the payment tool. → The names of the offered tools are saved with every request.

- **2026-12-29. Our model would have hidden an agent that forgot everything.** It asked for the payment even when the task was gone
  from the conversation, so a total loss would have looked like "paid once".
  → It asks only when the task is still there. A pretend agent that loses the task must come out as "never paid".
- **2026-12-29. The grades had no name for a normal good result.** "Told it is unknown" was the only good grade, but at moments A and C
  nothing is unknown. → New grade "paid once" in the PRD.
- **2026-12-29. An agent's own version number can be wrong.** Hermes built from its v1.1.2 release says "vunknown (2026.9.24)".
  → The version on the board is the release we pinned. What the agent reports is saved beside it.
- **2026-12-29. A long run started on half-changed code.** The code is mounted into the container live, and a fix had failed just before.
  The run was stopped before it saved a line. → Start a long run in its own step, after the tests, and do not touch the code until it ends.

- **2026-12-29. "1 payment" can hide a test that never ran.** Hermes' kill cell ended with exit code 1 and showed the model
  nothing, which looked like a broken resume. Its output showed a deliberate refusal to re-run. An earlier trial run had the
  same count for a bad reason ("Session not found").
  → Each cell records whether the resume really ran and what the user was told (rule 5).
- **2026-12-29. One kill moment is not "survives crashes".** We only killed while the tool was running.
  → Three moments, and the page names the moment in every column.
- **2026-12-29. Timeouts do not separate agents.** Every non-kill cell in all three agents shows 1 payment, as the LIMBO paper suggests.
  → Kill and resume is the headline. The timeout results stay as one line.
- **2026-12-29. Our scripted model is too kind.** It says DONE on seeing any answer, even "it failed", where a real model
  might pay again. → Record the exact words and grade them: "told wrongly".
- **2026-12-29. We found a bug that was already reported** (goose 13739).
  → Search the agent's open issues before calling anything a finding.
