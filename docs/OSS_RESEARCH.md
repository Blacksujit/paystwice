# OSS README/Brand Research for PaysTwice

Studied four comparable, popular Python CLI/developer tools to see what their first screens share.

## References

### 1. uv (Astral)
- URL: https://github.com/astral-sh/uv
- README: https://raw.githubusercontent.com/astral-sh/uv/main/README.md
- What stands out:
  - Title + one-line description immediately.
  - Badges first row: PyPI version, Python versions, Discord.
  - Centered hero image with dark/light `picture` source sets.
  - Caption under the hero.
  - "Highlights" section with bullets.
  - Installation section with multiple install paths (curl, pip, pipx).
  - Feature sections with real console output.
  - Footer with company logo.

### 2. Ruff (Astral)
- URL: https://github.com/astral-sh/ruff
- README: https://raw.githubusercontent.com/astral-sh/ruff/main/README.md
- What stands out:
  - Badges: custom endpoint badge, PyPI, license, Python, CI, Discord.
  - One-line pitch.
  - Centered benchmark image with dark/light mode.
  - Bullet highlights with emojis (⚡, 🐍, 🛠️, 🤝, etc.).
  - "Used by major open-source projects" social proof.
  - Testimonials block.
  - Table of contents.
  - Getting Started > Installation > Usage > Configuration flow.
  - Editor/CI integration examples.

### 3. HTTPie
- URL: https://github.com/httpie/cli
- README: https://raw.githubusercontent.com/httpie/httpie/master/README.md
- What stands out:
  - Centered logo (100 px height) + tagline as the hero.
  - Two rows of badges: product links, then PyPI/build/coverage/downloads.
  - Short paragraph explaining the goal.
  - Animated GIF front and center.
  - "Getting started" links.
  - Features list with examples.
  - Community & support section.

### 4. pre-commit
- URL: https://github.com/pre-commit/pre-commit
- README: https://raw.githubusercontent.com/pre-commit/pre-commit/main/README.md
- What stands out:
  - CI badges at the very top.
  - Title + one-line description.
  - Link to external documentation.
  - Extremely minimal; relies on docs site for detail.

## Common patterns

1. **Hero above the fold.** Either a centered logo, a banner image, or an screenshot/GIF showing the tool in action. Most use `<p align="center">`.
2. **One-line pitch right after the title.** No scrolling required.
3. **Badges row(s).** PyPI version, Python version, CI status, license. Social badges (Discord/Twitter) only if the project actively uses them.
4. **Install command is one line.** Usually `pip install <name>` or `pipx install <name>`.
5. **Demo media.** Animated GIF or terminal recording within the first two screens.
6. **Features as short bullets.** Emojis help scan-ability.
7. **Clear link to full docs.** README is a teaser, docs handle depth.
8. **Contributing and License links.** Standard footer content.
9. **GitHub social preview (1280x640).** Not in the README, but in repo settings. Shows when the link is shared.

## What PaysTwice will adopt

- Keep the existing hero banner (`docs/images/hero.png`) — it already explains the concept visually.
- Add a GitHub social preview image (`docs/images/social-preview.png`, 1280x640).
- Add a square logo/favicon (`docs/images/logo.png`, 512x512).
- Restructure README with: centered hero, badges, one-line pitch, install + demo, features, quick usage, docs link, contributing, license.
- Keep badges minimal: PyPI version, tests workflow, Python version, no dependencies, license.
- Embed the recorded demo GIF below the install line.
- Use emoji bullets for features.
- Add Table of Contents.
