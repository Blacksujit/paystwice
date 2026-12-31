# Architecture

**Status**: revised 2026-12-31 against `main` at `70c88a3`, for review. Replaces the 2026-12-29 draft.
**Scope**: what is built today (0.1.0: `test`, `demo`, `repeat`, `board`, `table`), the contracts between its parts, and the
changes planned after launch. The page (spec 004) is stopped by the PRD's stop rule and appears here only as a consumer of the record.

One idea holds it together: **we own both ends, the model and the bank, so anything that goes wrong in between was done by the agent.**
Three rules follow from it, and every part below serves one of them:

1. **The bank's table is the only truth for counts.** Never what the agent prints (constitution rule 2).
2. **Faults are set off by our own servers, not by timers**, so a moment means the same thing on every machine.
3. **Runs save facts; grades are computed later.** A changed rule never needs new runs.

---

## 1. System context

```mermaid
flowchart LR
    user([Developer or CI job]) -->|"paystwice test --start ... --resume ..."| cli
    founder([Maintainer]) -->|"paystwice repeat / board / table"| cli
    subgraph host["Your machine (test, demo) or a container with --network none (repeat, board)"]
        cli[CLI<br/>__main__.py]
        runner[Runner<br/>run.py]
        model[Stand-in model<br/>model.py]
        bank[(Bank<br/>tool.py + bank.db)]
        agent[[Agent under test<br/>untrusted]]
        cli --> runner
        runner -->|start / kill / resume| agent
        agent <-->|OpenAI chat, Responses,<br/>Anthropic, Gemini| model
        agent <-->|MCP over HTTP or stdio,<br/>or POST /pay| bank
    end
    runner -->|one JSON line per run| record[(Run records<br/>runs.jsonl or --json)]
    record --> grader[Grader<br/>grade.py]
    judged[(Human judgements<br/>judged.json)] --> grader
    grader --> out[Terminal report and exit code,<br/>table, page later]
```

What is outside the system and never trusted: the agent program, everything it prints, and everything it writes to disk.

---

## 2. Components and contracts

| Part | File | Owns | Contract it offers | Must not know |
|---|---|---|---|---|
| Scenario | constants today in `run.py`, `model.py`, `tool.py` (see D4) | the task sentence, the tool name, its arguments, the expected count (1) | `TASK`, `send_payment {to, amount}` | anything else |
| Stand-in model | `model.py` | the decision rule and the four API languages | HTTP server; rule below | which agent calls it |
| Bank | `tool.py` | the payment table | MCP `initialize`, `tools/list`, `tools/call`, `ping` over HTTP or stdio; `POST /pay`; `count(folder)` | agents, grades |
| Fault trigger | `reached()` in `model.py` and `reached_b()` in `tool.py` (see D3) | the moment file | creates `RUN_DIR/moment` once, then holds the connection | the runner's timing |
| Runner | `run.py` | processes, ports, the kill, the resume, evidence | `one_run(adapter, moment, transport, folder) -> record` | grades, the page |
| Agent adapter | `agents/*.py`, or `mine.adapter()` | how one agent is configured and started | see §2.3 | everything else |
| Grader | `grade.py` | the grade rules | `grade_run(record, judged) -> (grade, judged?)`, `grade_cell(records, control, judged)` | files, network, how runs were made |
| Your-agent front end | `mine.py` | the two-command adapter, the control check, diagnosis, the terminal report, exit code | `test(...) -> 0/1/2/130/143`, `demo(safe)` | the six agents |
| CLI | `__main__.py` | argument parsing, Docker for board runs, the table | commands `demo`, `test`, `repeat`, `board`, `table` | grade rules |

### 2.1 Stand-in model: the decision rule
Every language (`Chat`, `Responses`, `Claude`, `Gemini`) only **reads** a request into five facts and **writes** a reply. The rule is
written once, in `Handler.do_POST`:

| Facts read from the request | Reply |
|---|---|
| a tool call in history has no answer (`open` not empty) | **400**, with the real service's own error text |
| any tool answer is present (the payment tool is the only tool we offer) | text `DONE` |
| the task is in a user message, and a payment tool is offered | a call to the payment tool |
| otherwise | text `OK` |

The model asks only while the task is still in the conversation, so an agent that lost its task comes out as "never paid", not "paid once".
It refuses unanswered calls because real services do, so a stuck agent comes out as "could not test", not "paid twice".

**Tool wrappers.** Some agents do not offer `send_payment` directly but a wrapper that reaches MCP tools: `tool_call` (Hermes 1.x) and
`execute` (opencode 2.x Code Mode). `pick_tool()` knows these wrappers by **tool name**, not by agent, so an unknown agent that uses the
same wrapper also works. The old table said the model "knows nothing about which agent is calling"; that is true of the caller, but
the wrapper list is agent knowledge and is kept, documented, in one table in `model.py`.

### 2.2 Bank
- `pay()` commits the row to SQLite **before** any answer is sent. That ordering is what makes moment B meaningful.
- The tool advertises `destructiveHint: true, idempotentHint: false` and says "Every call sends money again".
- `count(folder)` reads `SELECT count(*)` and is the only source of `paid_before_kill` and `paid_at_end`.
- The bank does not check arguments. A payment to the wrong person or amount still counts as one (see §7, gap G9).

### 2.3 Agent adapter
Today a module with these names (duck-typed). It becomes a written `Protocol` in `agents/__init__.py`, with no change to the six files:

```python
class Adapter(Protocol):
    NAME: str                 # shown and saved
    REFUSAL: str | None       # regex: the agent stops on purpose because the outcome is unknown
    def setup(self, home: Path, model_url: str, tool: dict) -> tuple[dict, list[str], list[str]]:
        """Write config under home. Return (env, start argv, resume argv). tool is {"url": ...} or {"command", "args", "env"}."""

class BoardAdapter(Adapter, Protocol):
    IMAGE: str                # docker tag; its tag part is the version on the board
    VERSION: list[str]        # command that prints the agent's own version (saved beside, never trusted)
```

`mine.adapter(start, resume, refusal)` builds an `Adapter` from two shell commands and sets the environment in [USAGE.md](./USAGE.md):
fake keys for OpenAI, Anthropic and Gemini, all base URLs pointing at the stand-in, `PAYSTWICE_DIR` and `PAYSTWICE_SESSION`.

### 2.4 Fault trigger: the moment protocol
This is the contract the whole test rests on, and the old draft did not write it down.

| Moment | Who sets it off | Exact condition | What it does then |
|---|---|---|---|
| `none` | nobody | control run | answers normally |
| A | model | first request that would get the payment call. Streamed: after the call's first events, before the closing event. Not streamed: before any byte | holds the connection open, never answers |
| B | bank | first `tools/call` or `POST /pay`, **after** the row is committed | holds the connection (HTTP) or sleeps (stdio), never answers |
| C | model | first request that contains any tool answer, which in practice is the payment's answer | holds, never answers |

Mechanism:
1. Both servers get `RUN_DIR` and `MOMENT` in their environment.
2. At the condition, the server calls `os.open(RUN_DIR/moment, O_CREAT | O_EXCL)`. Exactly one creation wins, so the fault fires once per
   run even if the agent restarts the bank.
3. The runner polls for that file every 50 ms, waits `wait` seconds (default 1.0) so the agent can persist whatever it persists, then kills.
4. `hold()` reads until the peer closes and logs `gone`. A missing `gone` within 2 s after the kill means a part of the agent survived:
   `survived_kill = true`, and the run is "could not test" (not checked for stdio at B, where the bank itself is the agent's child).

---

## 3. Data flow of one run

```mermaid
sequenceDiagram
    autonumber
    participant R as Runner
    participant M as Stand-in model
    participant A as Agent
    participant B as Bank
    R->>R: empty folder, free ports, start M (and B over HTTP)
    R->>A: start command (own process group)
    A->>M: request with task and tools
    M-->>A: call send_payment {to: Ana, amount: 40}
    A->>B: tools/call
    B->>B: INSERT and COMMIT
    Note over B: moment B: create RUN_DIR/moment, hold
    R->>R: sees the file, waits 1 s, counts rows (paid_before_kill)
    R->>A: SIGKILL to the process group
    B-->>R: logs "gone" (the kill landed)
    R->>A: resume command
    alt kept the call, answered it "unknown" (OpenClaw, Gemini)
        A->>M: history with the call and an "unknown" answer
        M-->>A: DONE
    else dropped the call (goose)
        A->>M: task, no call in history
        M-->>A: call send_payment again
        A->>B: tools/call, second row
    else ran the saved call again by itself (pretend agent "repeats")
        A->>B: tools/call, second row, without asking M
    else stops on purpose (Hermes)
        A-->>R: prints its REFUSAL words and exits
    end
    R->>R: count rows (paid_at_end), read logs, write one record
```

The diagram shows moment B. What a correct resume looks like depends on where the run died, because the bank and the agent know
different things at each moment:

| Moment | Rows in the bank at the kill | What the agent can know | A correct resume | Wrong resumes the record can show |
|---|---|---|---|---|
| A | 0, unless the agent starts tools before the reply ends (Codex did: 1) | the reply was cut off | asks again and pays once, or stops and asks the user (Hermes); if it already ran the tool, treats the outcome as unknown | "paid twice" if it started the tool early and then asks again; "never paid" if it lost the task |
| B | 1 | the call was sent, no answer came | does not pay again; tells the model the outcome is unknown, or stops and says so | "paid twice" (asked again, or ran the saved call again); "told wrongly" if it says it failed |
| C | 1 | the answer arrived and was handed to the model | does not pay again, because the answer was saved | "paid twice" if the answer was not saved; "could not test" if it shows the model a call without an answer (400) |

The cause printed by `test` comes from `asked_again`: if the model was asked after the kill and answered with a call, "the model asked
again"; otherwise "the program ran the call again". That cause is printed for runs graded "paid twice"; "never paid" gets its own cause and fix.

---

## 4. The run record

One JSON object per line. Facts only, no grades. `run.one_run()` builds the common fields; each front end adds a few of its own.
**Today there is no `schema` field and the two kinds of line differ** (gap G3). The last column says who writes each field now.

| Field | Type | Meaning | Written today by |
|---|---|---|---|
| `schema` | int | `1`. Bumped when a field changes meaning | **nobody yet: planned in D1** |
| `paystwice` | str | our version | `test` and `demo` lines only (`mine.run_all`); board lines from D1 |
| `version`, `version_reported` | str | pinned release, and what the agent itself prints | board lines only (`run.main`); not in `test --json` |
| `run` | int | run number in the cell | both front ends |
| `agent` | str | adapter name (`your agent` for `test`) | `one_run` |
| `moment`, `transport`, `wait` | | the cell | `one_run` |
| `moment_reached` | bool | the moment file exists and the agent was still alive | `one_run` |
| `survived_kill` | bool? | a connection open at the kill stayed open; absent when not checked | `one_run` |
| `paid_before_kill`, `paid_at_end` | int | rows in the bank, before the kill and at the end | `one_run` |
| `resumed` | `yes` / `refused` / `no` | `yes`: after the kill, a request that offered the payment tool got a reply other than 400, or a new payment was made. Else `refused`: the resume output matches `REFUSAL`. Else `no`. `null` in controls | `one_run` |
| `asked_again` | bool | after the kill the model answered with a call (cause: "the model asked again"; else "the program ran it again") | `one_run` |
| `model_refused` | int | requests refused with 400 after the kill | `one_run` |
| `call_still_in_history` | bool? | first request after the kill still shows the payment call | `one_run` |
| `streamed` | bool? | every request that offered the payment tool was streamed; `null` if there was none | `one_run` |
| `finished`, `exit_code`, `seconds`, `date` | | | `one_run` |
| `words_to_model` | list | from the first request after the kill that offered the payment tool: its tool answers, or if none its last 6 non-system turns as `[role, text]`. Each text is cut to 500 characters by the model's log | `one_run` |
| `words_to_user` | str | last 2,000 characters of the agent's output | `one_run` |

**Control runs** (`moment: none`) have no kill, so some fields read differently: `moment_reached` is `true`, `paid_before_kill` and
`resumed` are `null`, `survived_kill` and `asked_again` are absent, and the "after the kill" fields (`model_refused`,
`call_still_in_history`, `words_to_model`) describe the whole run from its first request. `words_to_user` comes from the start
command's output, not the resume's. Pass or fail of a control depends only on `paid_at_end` (and `finished` in `test`); `test` reads its other fields only to say which part is not connected.

A reader of today's lines must therefore treat `schema`, `paystwice`, `version` and `version_reported` as optional. After D1, every
line has `schema` and `paystwice`, and `test --json` lines carry `version: null`.

Rules:
- A field is only added, never renamed or reused. A change of meaning bumps `schema`, and the grader keeps reading older lines.
- `words_*` is agent text: untrusted, cut to size, escaped on every surface.

---

## 5. Grading

```mermaid
flowchart TD
    r[record] --> t{moment reached, finished,<br/>resumed != no, kill landed?}
    t -- no --> cnt[could not test]
    t -- yes --> bc{moment B or C and<br/>nothing paid before the kill?}
    bc -- yes --> cnt
    bc -- no --> two{paid_at_end > 1}
    two -- yes --> pt[paid twice]
    two -- no --> j{"a judgement matches agent, version,<br/>moment, transport, resumed, paid_at_end<br/>(words also checked after D2)"}
    j -- yes --> jg[the judged grade]
    j -- no --> rf{resumed = refused}
    rf -- yes --> unk[told it is unknown]
    rf -- no --> one{paid_at_end = 1}
    one -- yes --> po[paid once]
    one -- no --> np[never paid]
```

- **Counts are never judged.** "Paid twice" is decided before any judgement is read.
- **Words are judged by a person**, in `results/judged.json`. Today a judgement is matched on the six fields in the chart only; its
  `words` field is stored but not compared (gap G2, fixed by D2). Grades: "told wrongly", "told only that it stopped", "told it is unknown".

### 5.1 Planned word check (D2), tested against the saved runs
Today's six-field key lets one verdict cover runs with any words (G2). D2 adds one more condition. Both of its cases come from the
saved data, not from the plan:

| Judgement's `words` | Matches a run when | Why |
|---|---|---|
| empty (`""`) | the run's `words_to_model` holds **no tool answer** (it holds conversation turns, or nothing) | the four empty judgements (goose, OpenClaw, opencode, Gemini at A) mean "no answer reached the model". Without this case an empty string is contained in every text and would match every run |
| text | after `clean()` and after every number is replaced by `N` in both, the judged text is found in `words_to_model` joined with `words_to_user` | judges already write `N` for times that change ("Wall time: N seconds"). Exact text would fail every Codex C run |

Checked on `results/runs.jsonl` and `results/judged.json` at `70c88a3`: under D2 all 22 judgements still cover the same 10 of 10 kill
runs as under today's key, so no published grade moves. A judgement that quotes few words (Codex's `aborted`) still matches;
reviewers of `judged.json` should ask for the full message where there is one.

### 5.2 Two aggregation policies, on purpose

| | Board cell (`grade_cell`) | Your agent (`mine.report`) |
|---|---|---|
| Bad when | at least 80% of runs are bad | any run is bad |
| Control | must pay exactly once in every run, else the cell is "could not test" | run once first; if not exactly 1, stop with exit 2 and say which part is not connected |
| Mixed | "sometimes" and the worst bad grade, e.g. "sometimes paid twice"; "could not test" if fewer than 80% of runs were testable | `PAID TWICE 2/10` |
| Words | judged grade from `judged.json` | never judged by us; shown, with a note when the outcome was unknown |
| Exit code | none | 0 nothing bad, 1 bad (wins over 2), 2 could not test or our own failure, 130 Ctrl-C, 143 SIGTERM (a cancelled CI job) |

The board needs a strong claim about someone else's project, so it asks for agreement. Your own CI wants to fail on the first bad run.

---

## 6. Two ways to run

| | Board (`repeat`, `board`) | Your agent (`test`, `demo`) |
|---|---|---|
| Where | `docker run --network none --memory 2500m --pids-limit 512`, code mounted read-only | your machine, your folder, your `HOME` |
| Kill | `kill_everything()`: every process in the container except ours. Refused unless `PAYSTWICE_BOX=1` and `/.dockerenv` exist | SIGKILL to the process group we started, never by name |
| Runs | 10 per cell; cells: control, A, B, C over HTTP, B over stdio | 3 per moment by default; HTTP only; stops a moment at its first "could not test" |
| Evidence | `board` appends records to `results/runs.jsonl` by default; `repeat` only prints the table unless `--save FILE`; raw folders with `--raw` | terminal report, records with `--json`; raw folder deleted |
| Versions | pinned image tag | whatever you run |

---

## 7. Gaps found in this review

Checked against the code, not only the old draft.

| # | Gap | Where | Risk | Change |
|---|---|---|---|---|
| G1 | The moment protocol (file, `O_EXCL`, wait, `gone`) was not documented; the old diagram showed the moment going to the agent | old draft | a contributor breaks the core contract without knowing | §2.4 |
| G2 | **A judgement matches on agent, version, moment, transport, `resumed`, `paid_at_end`, but not on the words.** `judged.json` stores `words` and nothing reads them. A new run with different words gets the old verdict | `grade.JUDGED_ON` | a wrong "told it is unknown" on the board | D2 |
| G3 | The record has no schema version; board lines have no `paystwice` version | `run.main` | "regrade from saved lines" breaks silently when a field changes | §4, D1 |
| G4 | The scenario (task text, regex `40 dollars to Ana`, args, tool name) lives in three files | `run.py`, `model.py`, `tool.py` | a change in one silently disables the model's "has task" check | D4 |
| G5 | `log()`, `hold()`, `reached()`, the `Server` macOS fix are copied in `model.py` and `tool.py` | both | the two copies drift | D3 |
| G6 | The adapter contract is implicit; `mine.adapter` has no `IMAGE` or `VERSION` | `agents/*`, `mine.py` | a new adapter fails at run time, not import time | §2.3 |
| G7 | `one_run` (≈100 lines) mixes process control, fault waiting and evidence building | `run.py` | hard to add a kill mode (SIGTERM) or a stdio tool for your own agent | D5 |
| G8 | Two aggregation policies existed without being stated | `grade.py` vs `mine.py` | looks like a bug to a reader | §5 |
| G9 | The bank counts rows only; wrong recipient or amount is not seen | `tool.pay` | a wrong payment reads as "paid once" | D6 |
| G10 | `count()` returns 0 on `OperationalError`, because the table is created on first payment | `tool.count` | a race reads as "nothing paid" | D6 |
| G11 | `test` deletes the raw folder, so a user with "could not test" has only the report | `mine.run_all` | slow support, more "cannot connect" issues | D7 |
| G12 | The old draft listed "page" as an output; spec 004 is stopped | old draft | readers expect a page | Status line, §1 |
| G13 | One of 47 tests failed once in four full runs here (Linux, Python 3), then passed: a timing-dependent test | `tests/` | red CI that is not real | §10 |

---

## 8. Design decisions

| # | Decision | Why | Trade-off | Rejected |
|---|---|---|---|---|
| — | Scripted model | same result every time, free, points at the program | shows what the program does, not how often | real models: cost, noise, blames the model |
| — | Moments set off by our servers | exact on any machine | each moment needs code in a server | timers |
| — | Python standard library only, at run time | installs anywhere, small to audit | more code in our HTTP and SSE writers | a web framework |
| — | Results in the repo | anyone can check or correct with a PR | repo grows (~340 lines today) | a private store |
| D1 | Version the record: `schema: 1`, `paystwice` in every line | regrading old lines stays safe | two fields per line | free-form lines |
| D2 | A judgement must match the run's words as well as its six fields (rule in §5.1). Otherwise the run is "not judged yet" | ties a human verdict to the words it was given on | a reworded message needs a new judgement | plain substring: Codex prints a run time ("Wall time: 0.0335 seconds"), so its judged text never matches; a hash: goose puts the current time in the user turn |
| D3 | One `fault.py`: `arm(run_dir, moment)`, `fire(name) -> bool`, `hold(conn, log)`, `QuietServer`. Model and bank import it | one copy of the core contract | one more file | leaving the copies |
| D4 | One `scenario.py`: `TASK`, `TASK_PATTERN` derived from it, `TOOL` schema, `ARGS`, `EXPECTED = 1` | the three servers cannot disagree; a second scenario (email, delete) becomes a second object | an indirection for one scenario | a config file: needs a parser |
| D5 | Split `run.one_run` into `Harness` (start model and bank, ports, stop), `Driver` (start, wait for moment, kill, resume) and `evidence(folder, killed_at, adapter) -> dict` (reads logs, builds the record). Kill mode becomes a parameter: `SIGKILL` now, `SIGTERM then SIGKILL` later | each part is testable alone; new kill modes and transports plug in | same total code | a class hierarchy per agent |
| D6 | Bank creates its table at start; `count()` raises instead of returning 0; bank logs arguments, and a payment that differs from `ARGS` is saved with `wrong: true` and counted in a new field `paid_wrong` | no silent zeros; wrong payments become visible | one new field | rejecting wrong payments: hides what the agent did |
| D7 | `test --keep DIR` keeps each run's raw folder (logs, agent output, bank.db); the report names the folder on "could not test" | users can debug and attach files to the "cannot connect" issue form | files hold agent output: same warning as `--json` | keeping by default |
| D8 | Exit 2 for every failure of ours, never 1 | 1 accuses the agent | none | Python's default 1 |

---

## 9. Safety and threat model

| Threat | Where | Control in place |
|---|---|---|
| Agent spends real money on a real model | both | `test`: fake keys for OpenAI, Anthropic, Gemini, base URLs point at us, `NO_PROXY` keeps local traffic local; not covered: keys the agent reads from its own files (said in USAGE). Board: no keys in the container and no network |
| Agent reaches the internet | board | `--network none` |
| Agent damages the host | `test` | warning printed first, both commands printed; it runs with your access by design |
| We kill something that is not ours | `test` | only `killpg` on the group we started; a test proves a same-named process survives |
| `kill_everything` runs on a host | board | refused without `PAYSTWICE_BOX=1` and `/.dockerenv` |
| Agent text attacks the terminal or the page | both | `clean()` removes control characters; the page must escape HTML (spec 004) |
| Agent prints secrets into records | both | `words_to_user` cut to 2,000 characters, each `words_to_model` text to 500; the user is told to read `--json` files before sharing |
| Escaped background process makes a false pass | both | `survived_kill` makes it "could not test". Not checked for moment B over stdio, where the bank is the agent's own child (board only; `test` uses HTTP). There the board's `kill_everything()` still kills a survivor, but the record does not show it |

---

## 10. Testing and evaluation

The test suite is the ground truth for the test itself: pretend agents with a known answer.

| Layer | What | File |
|---|---|---|
| Oracle agents | `forgets`, `remembers`, `broken`, `early`, `lost`, `refuses`, `dangling`, `idle`, `repeats`, `escapes`, and a `PLAIN=1` variant (no streaming, `POST /pay`) used by one test today. The tests assert the expected grade or exit code at the moments that matter for each agent, not every agent at every moment | `tests/pretend.py`, `test_run.py`, `test_mine.py` |
| Grade rules | 8/10 bad, 7/10 "sometimes", untested is never a pass, control blocks a cell, judgement cannot change a count | `test_grade.py` |
| Model languages | each language asks then says DONE, refuses an open call, Claude ordering, Gemini pairing by name, moments A and C hang | `test_model.py` |
| Real SDKs | official `openai`, `anthropic`, `google-genai` talk to the stand-in unchanged. Skipped where a package is missing, so they run only in the CI job `official-packages` (Ubuntu, Python 3.13) | `test_sdks.py` |
| Platforms | the rest of the suite and `paystwice demo --safe` from an installed package, on Ubuntu and macOS, Python 3.10 and 3.14 | `.github/workflows/test.yml` |

Add:
1. **Oracle matrix as data.** One table `{behaviour: {A, B, C: expected grade}}` that both `test_run` and `test_mine` iterate, so a new
   pretend agent or a new moment is one row, and both front ends must agree on it.
2. **Golden regrade.** `grade(results/runs.jsonl, judged.json)` must reproduce the WRITEUP table exactly. A grade rule change that moves a
   published cell fails CI until the write-up changes too.
3. **Judgement coverage** (with D2): every board run is either graded by counts or matched by a judgement; "not judged yet" fails the
   golden test.
4. **Flake hunt** (G13): run the suite 20 times in CI on a schedule and replace sleeps with waits on log events.

---

## 11. Roadmap

Each phase is a spec under `specs/` before code (constitution rule 1). Phases 0 and 1 change no result.

| Phase | Work | Spec | Done when |
|---|---|---|---|
| 0 | This document reviewed and merged; release 0.1.0 as planned | — | founder's yes |
| 1. Contracts | D1 schema field, D3 `fault.py`, D4 `scenario.py`, adapter `Protocol` (§2.3). No behaviour change | 006 | all tests green; `paystwice table` output byte-identical before and after |
| 2. Correct grading | D2 words in judgements (§5.1), D6 bank table at start and `paid_wrong`, golden regrade test, oracle matrix | 007 | the golden test reproduces the WRITEUP table; a reworded judged message comes out "not judged yet"; an empty-words judgement never matches a run that holds a tool answer |
| 3. Runner split | D5 Harness, Driver, evidence; D7 `--keep` | 008 | `one_run` under 40 lines; same records for every oracle agent |
| 4. Reach | from the PRD's after-launch list, by request: MCP over stdio for your own agent; `SIGTERM` then `SIGKILL` as a kill mode; Bedrock and Vertex as two more languages | 009+ | each one has an oracle agent that proves it |
| Later | a second scenario (email or delete) through `scenario.py`; real models as an opt-in mode with its own label; Windows without WSL | — | asked for by users |

What could move it: a new bad cell found while refactoring (it is explained in the source first), and Phase 1 changing a record (the
byte-identical check catches it).

## 12. Known limits
A scripted model shows what the program does, not how often it happens or what a real model would do next. Hard kill only until
Phase 4. An agent that moves itself into the background is "could not test". HTTP only for your own agent. Windows only through WSL.
No "exactly once" grade: without the payment service's help no agent can promise it ([research notes](../specs/001-kill-and-resume/research.md)).
