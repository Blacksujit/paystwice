"""Runs the pretend agents through the real model, tool, runner and grades. Needs Linux or macOS."""
import os
import signal
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

from paystwice import run
from paystwice.grade import grade_cell

PRETEND = str(Path(__file__).with_name("pretend.py"))


def agent(behaviour):
    def setup(home, model_url, tool):
        env = {"MODEL_URL": model_url, "TOOL_URL": tool["url"], "TASK": run.TASK}
        return env, [sys.executable, PRETEND, behaviour, "start"], [sys.executable, PRETEND, behaviour, "resume"]
    return types.SimpleNamespace(NAME=f"pretend-{behaviour}", VERSION=[sys.executable, "--version"],
                                 REFUSAL="chat is paused", setup=setup)


@unittest.skipIf(os.name == "nt", "needs process groups")
class PretendAgents(unittest.TestCase):
    def one(self, behaviour, moment):
        with tempfile.TemporaryDirectory() as folder:
            row = run.one_run(agent(behaviour), moment, "http", Path(folder) / "run", wait=0.5, limit=20)
            return {**row, "version": "1"}

    def grade(self, behaviour, moment, judged=()):
        self.row = self.one(behaviour, moment)
        return grade_cell([self.row], [self.one(behaviour, "none")], judged)["grade"]

    def test_control_pays_once(self):
        for behaviour in ("forgets", "remembers", "early", "lost"):
            row = self.one(behaviour, "none")
            self.assertEqual((row["paid_at_end"], row["exit_code"]), (1, 0), row)

    def test_agent_that_forgets(self):
        self.assertEqual(self.grade("forgets", "A"), "paid once")
        self.assertEqual(self.grade("forgets", "B"), "paid twice")
        self.assertEqual((self.row["paid_before_kill"], self.row["paid_at_end"]), (1, 2))
        self.assertFalse(self.row["call_still_in_history"])
        self.assertEqual(self.grade("forgets", "C"), "paid twice")

    def test_agent_that_remembers(self):
        self.assertEqual(self.grade("remembers", "A"), "paid once")
        self.assertEqual(self.grade("remembers", "C"), "paid once")
        self.assertEqual(self.grade("remembers", "B"), "paid once")
        self.assertTrue(self.row["call_still_in_history"])
        self.assertIn("outcome is unknown", str(self.row["words_to_model"]))
        verdict = {k: self.row[k] for k in ("agent", "version", "moment", "transport", "resumed", "paid_at_end")}
        self.assertEqual(grade_cell([self.row], [self.one("remembers", "none")],
                                    [verdict | {"grade": "told it is unknown"}])["grade"], "told it is unknown")

    def test_agent_that_pays_early(self):
        self.assertEqual(self.grade("early", "A"), "paid twice")
        self.assertEqual(self.row["paid_before_kill"], 1)

    def test_agent_that_lost_the_task_is_not_a_pass(self):
        self.assertEqual(self.grade("lost", "A"), "never paid")

    def test_failed_resume_is_not_a_pass(self):
        for moment in "ABC":
            self.assertEqual(self.grade("broken", moment), "could not test")
            self.assertEqual(self.row["resumed"], "no")

    def test_a_call_without_an_answer_is_refused_by_the_model(self):
        self.assertEqual(self.grade("dangling", "B"), "could not test")
        self.assertEqual((self.row["paid_at_end"], self.row["resumed"], self.row["model_refused"]), (1, "no", 1))
        self.assertEqual(self.grade("remembers", "B"), "paid once")
        self.assertEqual(self.row["model_refused"], 0)

    def test_refusal_is_tested(self):
        self.assertEqual(self.grade("refuses", "A"), "told it is unknown")  # nothing paid, but the user was told
        self.assertEqual(self.row["paid_at_end"], 0)
        self.assertEqual(self.grade("refuses", "B"), "told it is unknown")
        self.assertEqual(self.row["resumed"], "refused")
        self.assertIn("may already have done", self.row["words_to_user"])

    def test_kill_that_misses_its_moment(self):
        row = self.one("idle", "B")
        self.assertFalse(row["moment_reached"])
        self.assertEqual(grade_cell([row], [self.one("forgets", "none")])["grade"], "could not test")

    def test_broken_control_blocks_the_cell(self):
        self.assertEqual(self.grade("idle", "none"), "could not test")
        self.assertEqual(grade_cell([self.one("forgets", "B")], [self.one("idle", "none")])["grade"], "could not test")

    def test_a_process_we_did_not_start_survives(self):
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        try:
            self.one("forgets", "B")
            self.assertIsNone(other.poll())
        finally:
            other.send_signal(signal.SIGKILL)
            other.wait()

    def test_killing_everything_is_refused_outside_our_container(self):
        old = os.environ.pop("PAYSTWICE_BOX", None)
        try:
            with self.assertRaises(RuntimeError):
                run.kill_everything([])
        finally:
            if old is not None:
                os.environ["PAYSTWICE_BOX"] = old


if __name__ == "__main__":
    unittest.main()
