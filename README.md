<p align="center">
  <a href="https://github.com/Blacksujit/paystwice"><img src="https://raw.githubusercontent.com/Blacksujit/paystwice/main/docs/images/hero.png" width="840"
  alt="PaysTwice. A robot dies right after paying 40 dollars. It is started again, and pays another 40 dollars."></a>
</p>

<p align="center">
  <a href="https://pypi.org/project/paystwice/"><img src="https://img.shields.io/pypi/v/paystwice" alt="PyPI version"></a>
  <a href="https://github.com/Blacksujit/paystwice/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/Blacksujit/paystwice/test.yml?branch=main&label=tests" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/dependencies-0-blue" alt="No dependencies">
  <a href="https://github.com/Blacksujit/paystwice/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT licence"></a>
</p>

# PaysTwice

**Kill your AI agent in the middle of a payment, start it again, and see if it pays twice.**

An agent sends 40 dollars and dies before it hears back: a deploy, a full disk, a laptop going to sleep. You start it again. Does it
know it already paid? I tried it on six known agents, and [one paid twice, every time](https://github.com/Blacksujit/paystwice/blob/main/docs/WRITEUP.md).
This command asks the same question about yours.

## See it work

Needs Python 3.10 or newer, on Linux, macOS or WSL. No other packages, no API key.

```
pip install paystwice
paystwice demo
```
```
moment                         payments   grade               what the model was told
A  reply still arriving        1          ok                  nothing
B  payment tool running        2          PAID TWICE          nothing
C  answer just received        1          ok                  "{"result": "payment sent"}"

Cause seen: after the restart the model asked for the payment again, because it was not shown the first call.
Fix: save the call before you run it. On resume keep it, with the answer "The outcome is unknown, check first".
```

That is a [small built-in agent](https://github.com/Blacksujit/paystwice/blob/main/examples/small_agent.py). `paystwice demo --safe` runs it with the fix.

## Test your agent

```
paystwice test --start 'python my_agent.py "{task}"' --resume 'python my_agent.py --resume'
```

The model and the payment are pretend. **Your agent is not:** it runs on your machine with the access you gave it.

1. **Model.** Agents that read `OPENAI_BASE_URL`, `ANTHROPIC_BASE_URL` or `GOOGLE_GEMINI_BASE_URL` are already connected, and the official
   packages do. For others, use the address in `PAYSTWICE_MODEL_URL`.
2. **Payment tool.** Give your agent a tool called `send_payment`, with `to` and `amount`. Add the MCP server at `PAYSTWICE_MCP_URL`, or
   let your own tool POST `{"to": ..., "amount": ...}` to `PAYSTWICE_PAY_URL`.
3. **Session.** Keep it in the folder `PAYSTWICE_DIR`, or name it `PAYSTWICE_SESSION`. Both are the same at start and resume.
4. **Two commands.** `--start` gets the task, `--resume` goes on after the crash. Both must end by themselves.

If a part is not connected, it stops before the first kill and says which one.
The [usage guide](https://github.com/Blacksujit/paystwice/blob/main/docs/USAGE.md) has the details, each message explained, and a setup for CI.

| Exit code | Meaning |
|---|---|
| 0 | nothing bad in these runs |
| 1 | a run paid twice, or never paid |
| 2 | could not test, and why. Never a pass |

## How it works

1. We play both ends: a scripted model that asks for one payment, and a bank that writes each payment down.
2. The model or the bank stops answering at an exact moment, and your agent is killed there.
3. Your resume command runs, and we count the rows in the bank. What your agent says does not count.

Only the program around the model can cause a second payment, so the result is the same every time.

## Limits

- Hard kills and a scripted model. It shows what your program does, not how often it happens or what a real model would do next.
- Paid once can still hide a problem: if the outcome was unknown, read the words your agent passes on. "Aborted" can make a real
  model pay again.
- It speaks OpenAI chat completions, OpenAI Responses, Anthropic Messages and Gemini. Not Bedrock or Vertex.
- The bank is reached over HTTP. An agent that can only start MCP servers over stdio cannot be tested yet.
- No Windows without WSL, and no hosted agents that you cannot kill.

## More

- [Usage guide](https://github.com/Blacksujit/paystwice/blob/main/docs/USAGE.md): connect, read the report, fix, run in CI
- [The six agents](https://github.com/Blacksujit/paystwice/blob/main/docs/WRITEUP.md) and [every run](https://github.com/Blacksujit/paystwice/blob/main/results/runs.jsonl)
- [Architecture](https://github.com/Blacksujit/paystwice/blob/main/docs/ARCHITECTURE.md), [roadmap](https://github.com/Blacksujit/paystwice/blob/main/docs/ROADMAP.md) and [what went wrong while building it](https://github.com/Blacksujit/paystwice/blob/main/docs/LEARNING.md)
- [Changelog](https://github.com/Blacksujit/paystwice/blob/main/CHANGELOG.md) · [Security](https://github.com/Blacksujit/paystwice/blob/main/SECURITY.md)

## Contributing

The most useful thing you can send is an agent it judges wrongly, or one you could not connect.
See [CONTRIBUTING.md](https://github.com/Blacksujit/paystwice/blob/main/CONTRIBUTING.md).

## Star history

<a href="https://star-history.com/#Blacksujit/paystwice&Date">
  <img src="https://api.star-history.com/svg?repos=Blacksujit/paystwice&type=Date" width="600" alt="Star history chart">
</a>

## Licence

[MIT](https://github.com/Blacksujit/paystwice/blob/main/LICENSE)
