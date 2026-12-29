# Spec 002: opencode, Codex CLI, Gemini CLI

**Purpose**: three agents make an anecdote, six make a board. This also decides whether there is a board at all.

## Requirements
- FR-001: One adapter per agent, pinned to one release. Seen on 2026-12-29: opencode v2.7.0 (MIT), Codex CLI 0.180.0 and
  Gemini CLI v0.74.1 (both Apache-2.0).
- FR-002: The scripted model learns two more model languages: OpenAI Responses, because Codex dropped the older chat one, and
  Gemini (`GOOGLE_GEMINI_BASE_URL` is documented). opencode is expected to work with the chat one; not tried yet.
- FR-003: Same moments, runs, records and grades as spec 001. No special treatment.
- FR-004: Each agent gets at most half a day. If it cannot be tested by then, its row says "could not test" and why.

## Acceptance checks
1. Each agent's control pays exactly once in 10 of 10.
2. A pretend client for each model language gets the payment request and then DONE.
3. The stop rule from the PRD is applied in writing before any page work starts.

## Not in scope
Claude Code (terms to be read first), agents that need a paid account to start.
