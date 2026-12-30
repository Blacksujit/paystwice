# Security

Please report security problems privately: on GitHub, open the **Security** tab and choose **Report a vulnerability**.
Do not open a public issue for them. Only the latest version gets fixes.

## What to know before you run it
- **Your agent really runs**, on your machine, with the access you gave it. Only the model and the payment are pretend. Test an agent you
  do not trust in a container.
- `--start` and `--resume` run in a shell. Never build them from text that other people control.
- The pretend model and the bank listen on 127.0.0.1 only, on random ports, while a test runs. They have no password, so other users of the same
  machine could reach them. They hold no real data.
- OpenAI, Anthropic and Gemini keys in the environment are replaced. **All other variables are passed on**, and so are keys in your files.
- We kill only the process group we started, never by name.
- `--json` files hold your agent's own words, which can include secrets. Read them before you share them.
