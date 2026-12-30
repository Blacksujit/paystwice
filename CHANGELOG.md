# Changelog

## 0.1.0 (not released yet)

First release.

- `paystwice test`: kill your own agent at three moments, resume it, count the payments, and see the cause and the fix.
- `paystwice demo`: the same on a small built-in agent, and with the fix (`--safe`).
- Speaks OpenAI chat completions, OpenAI Responses, Anthropic Messages and Gemini, streamed or not.
- Exit codes for CI: 0 nothing bad, 1 paid twice or never paid, 2 could not test.
- Results of six known agents, and `paystwice repeat` to check one of them in a container (needs the repository and Docker).
