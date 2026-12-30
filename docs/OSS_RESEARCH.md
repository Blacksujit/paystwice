# README and first-screen comparison

Reviewed six popular developer tools on 2026-12-30. The goal was to compare their GitHub About line, README opening, install path, and proof of use.

## References

| Project | What its opening does well |
|---|---|
| [uv](https://github.com/astral-sh/uv) | Names the job in one line, then gives a short install command for each platform and shows real command output. |
| [Ruff](https://github.com/astral-sh/ruff) | Repeats a plain one-line pitch, uses a benchmark image as proof, and follows with short benefits and a clear install path. |
| [Gum](https://github.com/charmbracelet/gum) | Uses a memorable logo and short pitch, then shows an animated terminal demo before its platform-specific install options. |
| [lazygit](https://github.com/jesseduffield/lazygit) | Keeps the About line literal and demonstrates actual interactions with small focused recordings instead of describing every feature first. |
| [just](https://github.com/casey/just) | Gives the command runner a short, concrete description and leads into examples and installation guidance. |
| [pytest](https://github.com/pytest-dev/pytest) | Opens with one sentence, a tiny test, and the real command output so readers can see what success and failure look like. |

## Shared lessons

- Make the job clear in one sentence near the top.
- Put an install command and a real example early. The example can be a terminal capture, GIF, or short code sample.
- Use badges for facts readers need to decide whether they can use the tool. Avoid empty or decorative counters.
- Keep the README opening focused; use docs for details and platform alternatives.
- Use repository topics and the About line for terms that describe the tool's current capabilities.

## PaysTwice decisions

- Keep `docs/images/hero.png`: it explains the crash and duplicate payment at a glance and uses the project's own robot illustration.
- Keep the quick start and terminal demo near the top, then show the command for testing a user's own agent.
- Keep the 1280×640 social preview and square logo assets. GitHub's custom preview setting still needs a separate check.
- Remove the star-history chart until it shows useful data.
- Describe the current product as a crash test for agent payments. Do not tag it as MCP yet; stdio support is planned, not shipped.
- Suggested GitHub About line: `Crash-test an AI agent during a payment. Restart it and see if it pays twice.`
