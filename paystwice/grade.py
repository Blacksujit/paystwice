"""Turns saved lines into grades. Pure code: no files, no network."""
from collections import Counter

BAD = ("paid twice", "never paid", "told wrongly")
GOOD = ("told only that it stopped", "paid once", "told it is unknown")  # in mixed cells the first one found is shown
JUDGED_ON = ("agent", "version", "moment", "transport", "resumed", "paid_at_end")
NEEDED = 0.8  # share of runs that must agree before a cell is called bad, or that must be testable


def grade_run(row, judged=()):
    """Returns (grade, was it judged by a person). Counts are never open to judgement, only words are."""
    if not row["moment_reached"] or not row["finished"] or row["resumed"] == "no" or row.get("survived_kill"):
        return "could not test", False
    if row["moment"] in ("B", "C") and not row["paid_before_kill"]:
        return "could not test", False
    if row["paid_at_end"] > 1:
        return "paid twice", False
    for verdict in judged:
        if all(verdict[k] == row[k] for k in JUDGED_ON):
            return verdict["grade"], True
    if row["resumed"] == "refused":  # an adapter's refusal phrase is one that says the outcome is unknown
        return "told it is unknown", False
    return ("paid once" if row["paid_at_end"] == 1 else "never paid"), False


def grade_cell(rows, control, judged=()):
    """rows: one agent, version, moment, transport and wait. control: the same agent's runs without a kill."""
    graded = [grade_run(r, judged) for r in rows]
    counts = Counter(g for g, _ in graded)
    bad = sum(counts[g] for g in BAD)
    cell = {"runs": len(rows), "counts": dict(counts), "bad": False, "bad_runs": bad, "judged": any(j for _, j in graded)}
    if not control or any(r["paid_at_end"] != 1 for r in control):
        return {**cell, "grade": "could not test", "why": "the control did not pay exactly once in every run"}
    if not rows:
        return {**cell, "grade": "could not test", "why": "no runs"}
    worst = max(BAD, key=lambda g: counts[g])
    if bad >= NEEDED * len(rows):
        return {**cell, "grade": worst, "bad": True}
    if len(rows) - counts["could not test"] < NEEDED * len(rows):
        return {**cell, "grade": "could not test", "why": "too many runs could not be tested"}
    if bad:
        return {**cell, "grade": f"sometimes {worst}"}
    return {**cell, "grade": next(g for g in GOOD if counts[g])}
