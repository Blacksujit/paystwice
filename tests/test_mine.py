"""paystwice test, through the real command line, with pretend agents. Needs Linux or macOS."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
                (python + """ -c 'import os, urllib.request as u; u.urlopen(os.environ["PAYSTWICE_MODEL_URL"] + "/messages", b"{}")'""",
                 "/v1/messages, which the stand-in model does not speak"),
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

    def test_agent_text_cannot_control_the_terminal(self):
        code, out = self.command("--start", r"printf '\033[2Jhello'", "--resume", "true")
        self.assertIn("hello", out)
        self.assertNotIn("\033", out)


if __name__ == "__main__":
    unittest.main()
