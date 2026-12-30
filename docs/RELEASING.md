# Releasing

Publishing needs the founder's yes each time. PyPI never lets a version be replaced, so check first.

**Once:** on pypi.org, under Publishing, add a pending publisher: project `paystwice`, owner `Blacksujit`, repository `paystwice`, workflow
`release.yml`, environment `pypi`. After that no token is needed. On GitHub, turn on private vulnerability reporting.

1. Set the version in `paystwice/__init__.py`, and the date in `CHANGELOG.md`.
2. Push to `main` and wait until all tests are green.
3. `git tag v0.1.0 && git push origin v0.1.0`. The workflow checks that tag and version agree, tests, builds, tries the built package, publishes.
4. In a clean container: `pip install paystwice && paystwice demo`.
5. `gh release create v0.1.0 --notes-file` with that version's part of the changelog.

A bad release is not deleted: yank it on PyPI and publish the next number.
