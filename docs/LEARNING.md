# Learning ledger
One line of what happened, one line of what we do now. Newest first.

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
