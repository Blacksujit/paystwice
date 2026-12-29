# Spec 004: the page

**Purpose**: someone arrives from a link and knows in five seconds which agents pay twice, and can check us in one minute.

## Requirements
- FR-001: One static page, made from the saved lines, hosted free on GitHub Pages. No tracking, no cookies.
- FR-002: The table comes first: one row per agent, one column per moment. Every cell has a word, never colour alone.
- FR-003: Every cell opens its proof: version, date, payments per run, exact words, the command that repeats it, the cause in
  the source, and links to earlier reports of the same bug with credit.
- FR-004: Above the table, one sentence says that a scripted model was used and what that means.
- FR-005: Agents are sorted by name, not worst first. Clean and "could not test" cells look as important as bad ones.
- FR-006: "Something wrong here?" links to an issue form for maintainers. A corrected cell keeps a note of what changed.
- FR-007: The README shows the same table, made from the same lines, and a product image.

## Acceptance checks
1. Changing one saved line and rebuilding changes the page, the README table and nothing else.
2. Agent text containing HTML shows as text.
3. Readable at 390 and 1440 pixels wide, by keyboard, in light and dark.
4. A person who has not seen the project says correctly what one bad cell means.
