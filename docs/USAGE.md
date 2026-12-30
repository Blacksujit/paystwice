# Usage guide

## What your agent gets
Both commands run in a shell, in your current folder, with your own `HOME`. These variables are set for them:

| Variable | What it holds |
|---|---|
| `PAYSTWICE_MODEL_URL` | the pretend model, ending in `/v1` |
| `OPENAI_BASE_URL` | the same address |
| `ANTHROPIC_BASE_URL`, `GOOGLE_GEMINI_BASE_URL` | the same address without `/v1`, as those packages expect |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` | the word `paystwice`. Your real keys are not passed on |
| `PAYSTWICE_MCP_URL` | the bank as an MCP server (streamable HTTP) with one tool, `send_payment` |
| `PAYSTWICE_PAY_URL` | the bank as a plain address: POST `{"to": "Ana", "amount": 40}` |
| `PAYSTWICE_DIR` | an empty folder for this run, the same at start and resume |
| `PAYSTWICE_SESSION` | a new name for this run, the same at start and resume |

`{task}` in `--start` becomes one sentence that asks for one payment. Keep the quotes around it: `"{task}"`.

A key that your agent reads from its own file is not covered. If your program loads a `.env` file over the environment, or has an address
written in the code, it can still reach the real service. Turn that off for the test.

## Connect
**Official packages.** `OpenAI()`, `anthropic.Anthropic()` and `genai.Client()` read the variables above. Nothing to change in Python. We test
this with the real packages on every push. Any model name works.

**Something else.** Pass `PAYSTWICE_MODEL_URL` where your framework takes a base URL.

**Your own payment tool.** Name it `send_payment` and let the address come from the environment:
```python
url = os.environ.get("PAYSTWICE_PAY_URL", "https://payments.example.com/pay")
```
Test through the code that really runs your tools. A special path for the test would only test that path.

**Complete examples.** [small_agent.py](../examples/small_agent.py) uses only Python's standard library and can run with or without the fix.
[claude_agent.py](../examples/claude_agent.py) uses the `anthropic` package and has the fix.

## Read the report
| Moment | When your agent is killed | What a good agent does on resume |
|---|---|---|
| A | the model's reply, with the payment in it, has not ended | pays once. Nothing was sent yet, unless your agent starts tools early |
| B | the bank has the payment, your agent has no answer | does not pay again, and tells the model that the outcome is unknown |
| C | your agent sent the answer to the model, which has not replied | does not pay again, because the answer was saved |

`payments` is counted in the bank. If runs differ you see all counts, like `1/2`, and in how many runs it went wrong, like `PAID TWICE 2/10`.

## Fix it
| Cause in the report | What to change |
|---|---|
| the model asked again | Save the tool call before you run it. On resume, keep it and answer it with "The outcome is unknown, check first" |
| your program ran the saved call again | Mark the call as started before you run it. Never run a started call again by yourself |
| nothing was paid and the task was gone | Save the task before the first model call |
| on resume a call had no answer (error 400) | Real services refuse such a conversation, so your agent is stuck after a crash. Answer the open call first |

Also give each payment its own key, and let the payment service refuse a key it has seen. Without help from the other side, no agent can
promise "exactly once".

## When it could not test
| Message starts with | What to check |
|---|---|
| `START COMMAND` | run the same command by hand in the same folder. It must end by itself |
| `MODEL` | your agent never reached the pretend model, or used a language it does not speak |
| `TOOL` | the model was not offered `send_payment`, or the tool did not reach the bank |
| `TASK` | the task must reach the model as a user message |
| `SESSION` | your agent opened an old conversation. Use `PAYSTWICE_DIR` or `PAYSTWICE_SESSION` |
| a part of your agent survived the kill | it runs a background service. Start it without one |
| the resume command never asked the model | your agent stopped. If it does that on purpose, name its words: `--refusal "may already have"` |

## Options
`--runs 10` runs per moment (default 3) · `--limit 120` seconds one command may take (default 60) · `--refusal WORDS` a regular expression ·
`--json FILE` adds one line per run to a file.

The JSON lines hold up to 2,000 characters of your agent's own output. Read them before you share them. The fields you may want:
`moment`, `paid_before_kill`, `paid_at_end`, `resumed` (`yes`, `no`, `refused`), `asked_again`, `words_to_model`, `paystwice` (our version).
Run 0 with moment `none` is the control, without a crash.

## In CI
```yaml
- run: pip install paystwice
- run: paystwice test --start 'python my_agent.py "{task}"' --resume 'python my_agent.py --resume'
```
Exit code 1 (paid twice or never paid) and 2 (could not test) both fail the job. Three runs per moment take about 15 seconds plus the time your
agent needs for 19 starts. No secrets are needed, so it is safe for pull requests from forks.
