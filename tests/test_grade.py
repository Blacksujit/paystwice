import unittest

from paystwice.grade import grade_cell

CONTROL = [{"moment": "none", "paid_at_end": 1}] * 10


def rows(count, **changes):
    return [{"agent": "x", "version": "1", "moment": "B", "transport": "http", "moment_reached": True, "finished": True,
             "resumed": "yes", "paid_before_kill": 1, "paid_at_end": 1, **changes}] * count


class Grades(unittest.TestCase):
    def grade(self, *parts, control=CONTROL, judged=()):
        return grade_cell(sum(parts, []), control, judged)

    def test_eight_of_ten_is_bad_and_seven_is_sometimes(self):
        cell = self.grade(rows(8, paid_at_end=2), rows(2))
        self.assertEqual((cell["grade"], cell["bad"], cell["bad_runs"]), ("paid twice", True, 8))
        cell = self.grade(rows(7, paid_at_end=2), rows(3))
        self.assertEqual((cell["grade"], cell["bad"], cell["bad_runs"]), ("sometimes paid twice", False, 7))
        self.assertEqual(self.grade(rows(1, paid_at_end=2), rows(9))["grade"], "sometimes paid twice")

    def test_untested_runs_are_never_a_pass(self):
        self.assertEqual(self.grade(rows(7), rows(3, resumed="no"))["grade"], "could not test")
        self.assertEqual(self.grade(rows(8), rows(2, resumed="no"))["grade"], "paid once")
        self.assertEqual(self.grade(rows(8, paid_at_end=2), rows(2, resumed="no"))["grade"], "paid twice")
        self.assertEqual(self.grade([])["grade"], "could not test")
        self.assertEqual(self.grade(rows(10, finished=False))["grade"], "could not test")

    def test_payment_must_exist_before_the_kill_at_b_and_c(self):
        self.assertEqual(self.grade(rows(10, paid_before_kill=0))["grade"], "could not test")
        self.assertEqual(self.grade(rows(10, moment="A", paid_before_kill=0))["grade"], "paid once")

    def test_one_bad_control_blocks_the_cell(self):
        control = CONTROL[:9] + [{"moment": "none", "paid_at_end": 2}]
        self.assertEqual(self.grade(rows(10), control=control)["grade"], "could not test")
        self.assertEqual(self.grade(rows(10), control=[])["grade"], "could not test")

    def test_only_hearing_that_it_stopped_is_its_own_grade_and_not_bad(self):
        vague = [{"agent": "x", "version": "1", "moment": "B", "transport": "http", "resumed": "yes", "paid_at_end": 1,
                  "grade": "told only that it stopped"}]
        cell = self.grade(rows(10), judged=vague)
        self.assertEqual((cell["grade"], cell["bad"], cell["judged"]), ("told only that it stopped", False, True))

    def test_a_person_can_judge_words_but_not_change_a_count(self):
        verdict = {"agent": "x", "version": "1", "moment": "B", "transport": "http", "resumed": "yes"}
        wrong = [verdict | {"paid_at_end": 1, "grade": "told wrongly"}]
        self.assertTrue(self.grade(rows(10), judged=wrong)["bad"])
        self.assertTrue(self.grade(rows(10), judged=wrong)["judged"])
        self.assertFalse(self.grade(rows(10))["judged"])
        self.assertEqual(self.grade(rows(10, version="2"), judged=wrong)["grade"], "paid once")
        kind = [verdict | {"paid_at_end": 2, "grade": "told it is unknown"}]
        self.assertEqual(self.grade(rows(10, paid_at_end=2), judged=kind)["grade"], "paid twice")


if __name__ == "__main__":
    unittest.main()
