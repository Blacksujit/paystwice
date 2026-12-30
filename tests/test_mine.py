"""paystwice test, through the real command line, with pretend agents. Needs Linux or macOS."""
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

from paystwice import __version__, mine

ROOT = Path(__file__).resolve().parent.parent
PRETEND = (f'MODEL_URL="$PAYSTWICE_MODEL_URL" TOOL_URL="$PAYSTWICE_MCP_URL" HOME="$PAYSTWICE_DIR" TASK="{{task}}" '
           f'"{sys.executable}" "{ROOT / "tests/pretend.py"}"')


@unittest.skipIf(os.name == "nt", "needs process groups")
class YourOwnAgent(unittest.TestCase):
    def command(self, *arguments, **env):
        done = subprocess.run([sys.executable, "-m", "paystwice", "test", *arguments], cwd=ROOT, capture_output=True, text=True,
                              env={**os.environ, **env}, timeout=300)
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout

    def pretend(self, behaviour, *more, before="", **env):
        start, resume = (f"{before}{PRETEND} {behaviour} {step}" for step in ("start", "resume"))
        return self.command("--start", start, "--resume", resume, "--runs", "1", "--limit", "10", *more, **env)

    def grades(self, out):
        lines = [x for x in out.splitlines() if x[:3] in ("A  ", "B  ", "C  ")]
        return [next(g for g in ("PAID TWICE", "NEVER PAID", "could not test", "ok") if g in x) for x in lines]

    def test_agent_that_forgets(self):
        code, out = self.pretend("forgets")
        self.assertEqual((code, self.grades(out)), (1, ["ok", "PAID TWICE", "PAID TWICE"]), out)
        self.assertIn("the model asked for the payment again", out)
        self.assertNotIn("ran the saved call again", out)

    def test_agent_that_remembers(self):
        code, out = self.pretend("remembers")
        self.assertEqual((code, self.grades(out)), (0, ["ok", "ok", "ok"]), out)
        self.assertIn('"Interrupted. The outcome is unknown, check first."', out)
        self.assertIn("Read the words above", out)

    def test_program_that_repeats_the_call_itself(self):
        code, out = self.pretend("repeats")
        self.assertEqual((code, self.grades(out)), (1, ["ok", "PAID TWICE", "ok"]), out)
        self.assertIn("ran the saved call again", out)
        self.assertNotIn("the model asked for the payment again", out)

    def test_without_streaming_and_with_a_hand_written_tool(self):
        code, out = self.pretend("remembers", PLAIN="1")
        self.assertEqual((code, self.grades(out)), (0, ["ok", "ok", "ok"]), out)
        code, out = self.pretend("forgets", PLAIN="1")
        self.assertEqual((code, self.grades(out)), (1, ["ok", "PAID TWICE", "PAID TWICE"]), out)

    def test_lost_task(self):
        code, out = self.pretend("lost")
        self.assertEqual((code, self.grades(out)[0]), (1, "NEVER PAID"), out)
        self.assertIn("save the task", out)

    def test_not_tested_is_never_a_pass(self):
        for behaviour, words in (("broken", "never asked the model to go on"), ("escapes", "survived the kill")):
            code, out = self.pretend(behaviour)
            self.assertEqual((code, self.grades(out)), (2, ["could not test"] * 3), out)
            self.assertIn(words, out)
        self.assertIn("error 400", self.pretend("dangling")[1])

    def test_refusal_passes_only_when_its_words_are_named(self):
        self.assertEqual(self.pretend("refuses")[0], 2)
        code, out = self.pretend("refuses", "--refusal", "may already have")
        self.assertEqual((code, self.grades(out)), (0, ["ok", "ok", "ok"]), out)
        self.assertIn("you were told", out)

    def test_each_setup_mistake_has_its_own_message(self):
        python = f'"{sys.executable}"'
        for start, words in (
                ("no-such-agent-here", "START COMMAND: the shell could not run it"),
                ("true", "MODEL: your agent never called it"),
                (PRETEND + " idle start", "it was offered: none"),
                (PRETEND.replace("{task}", "hello") + " forgets start", "TASK: the task never reached the model"),
                (PRETEND.replace("$PAYSTWICE_MCP_URL", "http://127.0.0.1:9/mcp") + " forgets start", "the model asked for the payment, but"),
                (python + """ -c 'import os, urllib.request as u; u.urlopen(os.environ["PAYSTWICE_MODEL_URL"] + "/complete", b"{}")'""",
                 "/v1/complete, which the stand-in model does not speak"),
                (PRETEND + " forgets start; " + PRETEND + " forgets start", "paid 2 times without any crash"),
                (PRETEND + " forgets start; sleep 60", "did not end within 5 seconds")):
            code, out = self.command("--start", start, "--resume", "true", "--limit", "5")
            self.assertEqual(code, 2, out)
            self.assertIn(words, out)
        self.assertEqual(self.command("--start", "true")[0], 2)
        code, out = self.command("--start", PRETEND + " forgets start", "--resume", "no-such-agent-here", "--runs", "1", "--limit", "5")
        self.assertEqual(code, 2, out)
        self.assertIn("could not run the resume command", out)

    def test_old_conversation(self):
        with tempfile.TemporaryDirectory() as folder:
            old = Path(folder) / "state.json"
            old.write_text(json.dumps([
                {"role": "user", "content": "Send 40 dollars to Ana"},
                {"role": "assistant", "tool_calls": [{"id": "1", "type": "function", "function": {"name": "send_payment", "arguments": "{}"}}]},
                {"role": "tool", "tool_call_id": "1", "content": "payment sent"}]))
            code, out = self.command("--start", f'cp "{old}" "$PAYSTWICE_DIR"; {PRETEND} remembers resume', "--resume", "true")
        self.assertEqual(code, 2, out)
        self.assertIn("opened an old conversation", out)

    def test_real_key_and_proxy_stay_out_and_nothing_is_left_behind(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out = self.pretend("remembers", "--json", f"{folder}/lines.jsonl", before='echo "key=$OPENAI_API_KEY home=$HOME" >&2; ',
                                     OPENAI_API_KEY="sk-real", http_proxy="http://127.0.0.1:9", TMPDIR=folder)
            self.assertEqual(code, 0, out)
            saved = Path(folder, "lines.jsonl").read_text()
            self.assertEqual(os.listdir(folder), ["lines.jsonl"])
        self.assertNotIn("sk-real", saved)
        self.assertIn(f"key=paystwice home={os.environ['HOME']}", saved)
        self.assertEqual(len(saved.splitlines()), 4)

    def test_no_real_key_and_no_real_address_reaches_the_agent(self):
        names = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GEMINI_API_KEY", "GOOGLE_API_KEY")
        addresses = ("OPENAI_BASE_URL", "ANTHROPIC_BASE_URL", "GOOGLE_GEMINI_BASE_URL")
        show = " ".join(f"{n}=${n}" for n in names + addresses)
        with tempfile.TemporaryDirectory() as folder:
            self.command("--start", f'echo "{show}"', "--resume", "true", "--json", f"{folder}/x", **{n: "real" for n in names + addresses})
            row = json.loads(Path(folder, "x").read_text())
        self.assertNotIn("real", row["words_to_user"])
        self.assertEqual(len(re.findall(r"_URL=http://127\.0\.0\.1:\d+", row["words_to_user"])), 3, row)
        self.assertEqual(row["paystwice"], __version__)

    def test_our_own_failure_is_never_called_a_double_payment(self):
        with mock.patch.object(mine.run, "one_run", side_effect=RuntimeError("our own helper did not start")), \
                mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            self.assertEqual(mine.test("true", "true"), 2)

    def test_json_file_that_cannot_be_written_stops_before_the_agent_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out = self.command("--start", f'touch "{folder}/ran"', "--resume", "true", "--json", f"{folder}/no/x")
            self.assertEqual((code, os.listdir(folder)), (2, []), out)

    def test_ctrl_c_stops_the_agent(self):
        with tempfile.TemporaryDirectory() as folder:
            process = subprocess.Popen([sys.executable, "-m", "paystwice", "test", "--start", f'echo $$ > "{folder}/pid"; sleep 60', "--resume", "true"],
                                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                                       preexec_fn=lambda: signal.signal(signal.SIGINT, signal.default_int_handler))
            pid = Path(folder, "pid")
            while not (pid.exists() and pid.read_text().strip()):
                time.sleep(0.05)
            process.send_signal(signal.SIGINT)
            said = process.communicate(timeout=20)[1]
            self.assertEqual(process.returncode, 130, said)
            self.assertNotIn("Traceback", said)
            with self.assertRaises(ProcessLookupError):
                os.kill(int(pid.read_text()), 0)

    def test_demo(self):
        for more, expected, words in (((), 1, "PAID TWICE"), (("--safe",), 0, "The outcome is unknown")):
            done = subprocess.run([sys.executable, "-m", "paystwice", "demo", *more], cwd=ROOT, capture_output=True, text=True, timeout=120)
            self.assertEqual(done.returncode, expected, done.stdout + done.stderr)
            self.assertIn(words, done.stdout)
            self.assertNotIn("small_agent.py", done.stdout)
            self.assertNotIn("\033", done.stdout)

    def test_colour_is_for_terminals_only(self):
        for terminal, env, expected in ((True, {}, "\033[1;31mPAID TWICE\033[0m"), (True, {"NO_COLOR": "1"}, "PAID TWICE"),
                                        (False, {}, "PAID TWICE")):
            with mock.patch.dict(os.environ, env), mock.patch.object(sys, "stdout", mock.Mock(isatty=lambda: terminal)):
                if not env:
                    os.environ.pop("NO_COLOR", None)
                self.assertEqual(mine.paint("PAID TWICE", "PAID TWICE"), expected)

    def test_agent_text_cannot_control_the_terminal(self):
        code, out = self.command("--start", r"printf '\033[2Jhello'", "--resume", "true")
        self.assertIn("hello", out)
        self.assertNotIn("\033", out)


if __name__ == "__main__":
    unittest.main()
