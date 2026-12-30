# Releasing

Publishing needs the founder's yes each time. PyPI never lets a version be replaced, so check first.

Use the PyPI token in Bitwarden through `node ~/.claude/bin/secret`; never print or save its value. The previous CLI release (`nothingelse` 0.1.0) used the `UV_PUBLISH_TOKEN` key and `uv publish`.

1. Set the version in `paystwice/__init__.py`, and the date in `CHANGELOG.md`.
2. Merge to `main`, push, and wait until all tests are green.
3. Build both distributions locally:
   ```bash
   uv build
   ```
4. Check that the Bitwarden key is available, then publish the built distributions:
   ```bash
   node ~/.claude/bin/secret check UV_PUBLISH_TOKEN
   node ~/.claude/bin/secret env UV_PUBLISH_TOKEN -- uv publish dist/*
   ```
   A project-scoped token may only permit publishing `nothingelse`; if PyPI returns 403, stop and ask the founder to update or replace the token. Never retry by exposing the token.
5. `git tag v0.1.0 && git push origin v0.1.0`. The `release.yml` workflow checks that tag and version agree, tests, and builds.
6. In a clean container: `pip install paystwice && paystwice demo`.
7. `gh release create v0.1.0 --notes-file` with that version's part of the changelog.
8. Turn on private vulnerability reporting on GitHub under **Settings > Security > Code security and analysis** if it is not already on.

A bad release is not deleted: yank it on PyPI and publish the next number.
