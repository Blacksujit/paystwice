# Contributing

Thanks for looking. The most useful things you can send:
1. An agent that PaysTwice **judges wrongly**, in either direction. This comes before everything else.
2. An agent you **could not connect**, with the message you got.

## Run the tests
Linux, macOS or WSL, Python 3.10 or newer. Nothing to install:
```
git clone https://github.com/Blacksujit/paystwice
cd paystwice
python3 -m paystwice demo
python3 -m unittest discover -s tests -t .
```
That takes about two minutes. One test: `python3 -m unittest tests.test_mine.YourOwnAgent.test_demo`.

The check against the official packages is skipped until you install them, in a virtual environment:
`pip install openai anthropic google-genai`, then `python -m unittest tests.test_sdks`.

## Where things are
| File | Job |
|---|---|
| `paystwice/mine.py` | `test` and `demo`: the setup check, the report, the exit code |
| `paystwice/run.py` | start, wait for the moment, kill, resume, count |
| `paystwice/model.py` | the pretend model, one class per language |
| `paystwice/tool.py` | the bank |
| `paystwice/grade.py` | saved lines to grades |
| `tests/pretend.py` | pretend agents with a known answer, which prove that the test itself works |

[ARCHITECTURE.md](docs/ARCHITECTURE.md) explains why it is built this way.

## Rules for a change
- For anything bigger than a fix, open an issue first. The tool is small on purpose, and that saves you wasted work.
- Add a test that fails without your change. A new way to fail needs a pretend agent that fails that way.
- **A wrong "paid twice" harms a real project, and a wrong "ok" harms a real user.** If a grade or exit code can change, say so.
- "Could not test" is never a pass.
- Python's standard library only. Kill only processes we started ourselves.
- A new model language needs a source for its format, and a test with the official package if there is one.
- Plain words in messages: what went wrong, and what to do next.

Results about a named agent need more: ten runs, a control, the exact version, the cause in its source, and a search of its open issues.
The full list is in the [project rules](.specify/memory/constitution.md).

Be kind and stick to the code. Unkind behaviour gets removed.
