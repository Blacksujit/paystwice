# Releasing

Publishing needs the founder's yes each time. PyPI never lets a version be replaced, so check first.

This project uses the PyPI token stored in Bitwarden. Do not print the token; read it through `node ~/.claude/bin/secret env KEY -- cmd` only.

1. Set the version in `paystwice/__init__.py`, and the date in `CHANGELOG.md`.
2. Merge to `main`, push, and wait until all tests are green.
3. Build the package locally in a clean environment:
   ```bash
   python -m build
   ```
4. Publish to PyPI with the token from Bitwarden (replace `<TOKEN>` through the secret helper):
   ```bash
   python -m twine upload dist/*
   ```
   Or, if using the token directly via the Bitwarden helper:
   ```bash
   node ~/.claude/bin/secret env PYPI_TOKEN -- python -m twine upload dist/*
   ```
5. `git tag v0.1.0 && git push origin v0.1.0`. The `release.yml` workflow checks that tag and version agree, tests, and builds.
6. In a clean container: `pip install paystwice && paystwice demo`.
7. `gh release create v0.1.0 --notes-file` with that version's part of the changelog.
8. Turn on private vulnerability reporting on GitHub under **Settings > Security > Code security and analysis** if it is not already on.

A bad release is not deleted: yank it on PyPI and publish the next number.
