# Tasks 003

- [x] Spec gaps written down first (FR-007 to FR-013), then the plan
- [x] Runner: survivors, who asked again, moment A without streaming, `POST /pay`
- [x] `paystwice test`: control check, report, exit codes
- [x] Package, example, README, workflow for Linux and macOS
- [x] Check 1 on Linux: 11 tests through the real command line
- [x] Check 1 on macOS: passes on Python 3.10 and 3.14 since 2026-12-30. The first try hung, see the learning ledger
- [x] Check 2: `llm` 0.38, a command-line tool we did not write, connected with the README's four steps, no code of ours changed
- [x] Check 3: a process we did not start survives (test_run.py)
- [x] Check 4: each setup mistake has its own message
- [x] Check 5: installed in a clean Python 3.10 container, run from another folder
- [x] The board still gives its old results on the changed code: goose B paid twice, OpenClaw A paid once
- [x] FR-014 to FR-018: Anthropic's language, no real keys, our failures are exit code 2, `demo`, `--version`
- [x] Check 6: official packages openai 3.76.1, anthropic 2.25.0 and google-genai 2.33.0 talk to the stand-in unchanged
- [x] README, usage guide, contributing, security, changelog, issue forms, release workflow, image
- [ ] The founder tries it
- [ ] Publish on PyPI, with the founder's yes. The README already says `pip install paystwice`: push and publish together
