# PaysTwice rules

1. **Spec before code.** PRD, then spec, then plan and tasks, then code. A gap found while coding is fixed in the spec first.
2. **The bank's records decide.** A result comes from the payment table, never from what an agent says.
3. **Show every cell.** Clean, bad and untestable cells are all published. No picking.
4. **No claim without proof.** A bad cell needs: 10 runs, a control run that paid exactly once, the exact version, the
   cause in the agent's source (or "cause not found", in those words), and a search of its open issues.
5. **Check that the test happened.** A clean cell counts only if the kill landed and the resume really ran.
6. **Rules come before runs.** What counts as bad, and when we stop, is written down before the first run.
7. **Safe to run.** Agents under test run in a container with no network. The command for your own agent may stop only
   processes it started itself.
8. **Credit others.** Earlier reports of the same bug are linked in the cell.
9. **Nothing public, and nobody contacted, without the founder's yes.**
10. **Plain and small.** Plain words, short files, standard library first.
