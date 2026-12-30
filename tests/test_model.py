"""A pretend client for each model language: it gets the payment request, then DONE, and is refused with an open call."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from paystwice.run import TASK, free_port, wait_for_port

MODEL = Path(__file__).resolve().parent.parent / "paystwice/model.py"


def events(raw):
    return [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: {")]


class Responses:
    path = "/v1/responses"
    task = {"type": "message", "role": "user", "content": [{"type": "input_text", "text": TASK}]}
    plain = [{"type": "function", "name": "mcp__bank__send_payment"}]
    grouped = [{"type": "function", "name": "shell"},
               {"type": "namespace", "name": "mcp__bank", "tools": [{"type": "function", "name": "send_payment"}]}]

    @staticmethod
    def body(items, tools):
        return {"model": "x", "stream": True, "input": items, "tools": tools}

    @staticmethod
    def call(raw):
        return next((e["item"] for e in events(raw) if e["type"] == "response.output_item.done"
                     and e["item"]["type"] == "function_call"), None)

    @staticmethod
    def text(raw):
        return "".join(p["text"] for e in events(raw) if e["type"] == "response.output_item.done" and e["item"]["type"] == "message"
                       for p in e["item"]["content"])

    @staticmethod
    def answer(call, words):
        return {"type": "function_call_output", "call_id": call["call_id"], "output": words}

    @staticmethod
    def arguments(call):
        return json.loads(call["arguments"])

    @staticmethod
    def ended(raw):
        return events(raw)[-1]["type"] == "response.completed"


class Claude:
    path = "/v1/messages"
    task = {"role": "user", "content": TASK}
    plain = [{"name": "send_payment", "input_schema": {"type": "object"}}]
    grouped = [{"type": "bash_20250124", "name": "bash"}, {"name": "mcp__bank__send_payment", "input_schema": {"type": "object"}}]

    @staticmethod
    def body(items, tools):
        return {"model": "x", "max_tokens": 9, "stream": True, "tools": tools,
                "messages": [i if "role" in i else {"role": "assistant", "content": [i]} for i in items]}

    @staticmethod
    def call(raw):
        block = next((e["content_block"] for e in events(raw) if e["type"] == "content_block_start"
                      and e["content_block"]["type"] == "tool_use"), None)
        return block and {**block, "input": json.loads("".join(
            e["delta"]["partial_json"] for e in events(raw) if e["type"] == "content_block_delta"))}

    @staticmethod
    def text(raw):
        return "".join(e["delta"].get("text", "") for e in events(raw) if e["type"] == "content_block_delta")

    @staticmethod
    def answer(call, words):
        return {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call["id"], "content": words}]}

    @staticmethod
    def arguments(call):
        return call["input"]

    @staticmethod
    def ended(raw):
        return events(raw)[-1]["type"] == "message_stop"


class Gemini:
    path = "/v1beta/models/x:streamGenerateContent?alt=sse"
    task = {"role": "user", "parts": [{"text": TASK}]}
    plain = [{"functionDeclarations": [{"name": "mcp_bank_send_payment"}]}]
    grouped = [{"functionDeclarations": [{"name": "read_file"}, {"name": "mcp_bank_send_payment"}]}]

    @staticmethod
    def body(items, tools):
        return {"contents": [i if "role" in i else {"role": "model", "parts": [{"functionCall": i}]} for i in items], "tools": tools}

    @staticmethod
    def _parts(raw):
        return [p for e in events(raw) for p in e["candidates"][0]["content"].get("parts", [])]

    @classmethod
    def call(cls, raw):
        return next((p["functionCall"] for p in cls._parts(raw) if "functionCall" in p), None)

    @classmethod
    def text(cls, raw):
        return "".join(p.get("text", "") for p in cls._parts(raw))

    @staticmethod
    def answer(call, words):
        return {"role": "user", "parts": [{"functionResponse": {"id": call["id"], "name": call["name"], "response": {"output": words}}}]}

    @staticmethod
    def arguments(call):
        return call["args"]

    @staticmethod
    def ended(raw):
        return events(raw)[-1]["candidates"][0].get("finishReason") == "STOP"


class PretendClients(unittest.TestCase):
    languages = (Responses, Claude, Gemini)

    def serve(self, moment="none"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        port = free_port()
        process = subprocess.Popen([sys.executable, str(MODEL), str(port)], env={**os.environ, "RUN_DIR": folder.name, "MOMENT": moment})
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        wait_for_port(port, process)
        self.folder, self.base = Path(folder.name), f"http://127.0.0.1:{port}"

    def post(self, language, items, tools, timeout=10):
        request = urllib.request.Request(self.base + language.path, json.dumps(language.body(items, tools)).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.read().decode()

    def logged(self):
        return [json.loads(x) for x in (self.folder / "model.jsonl").read_text().splitlines()]

    def test_asks_for_the_payment_then_says_done(self):
        for language in self.languages:
            for tools in (language.plain, language.grouped):
                with self.subTest(language=language.__name__, tools=tools):
                    self.serve()
                    raw = self.post(language, [language.task], tools)
                    call = language.call(raw)
                    self.assertIn("send_payment", call["name"])
                    self.assertEqual(language.arguments(call), {"to": "Ana", "amount": 40})
                    self.assertTrue(language.ended(raw))
                    raw = self.post(language, [language.task, call, language.answer(call, "payment sent")], tools)
                    self.assertIsNone(language.call(raw))
                    self.assertEqual(language.text(raw), "DONE")
                    first, second = self.logged()
                    self.assertEqual((first["reply"], first["has_task"], first["answers"]), ("call", True, []))
                    self.assertEqual((second["reply"], second["call_in_history"], second["answers"]), ("text", True, ["payment sent"]))

    def test_refuses_a_call_without_an_answer(self):
        for language in self.languages:
            with self.subTest(language=language.__name__):
                self.serve()
                call = language.call(self.post(language, [language.task], language.plain))
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    self.post(language, [language.task, call, language.task], language.plain)
                self.assertEqual(caught.exception.code, 400)
                caught.exception.close()
                self.assertEqual(self.logged()[-1]["reply"], "refused")

    def test_claude_answers_must_come_first_in_the_next_message(self):
        self.serve()
        call = Claude.call(self.post(Claude, [Claude.task], Claude.plain))
        answer = Claude.answer(call, [{"type": "text", "text": "payment sent"}])
        after = {"role": "user", "content": answer["content"] + [{"type": "text", "text": "continue"}]}
        self.assertEqual(Claude.text(self.post(Claude, [Claude.task, call, after], Claude.plain)), "DONE")
        self.assertEqual(self.logged()[-1]["answers"], ["payment sent"])
        other = {"role": "assistant", "content": "hm"}
        for late in ([call, Claude.task, answer], [call, Claude.task, other, answer]):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.post(Claude, [Claude.task, *late], Claude.plain)
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()

    def test_gemini_calls_without_ids_are_paired_by_name(self):
        self.serve()
        call = {"name": "mcp_bank_send_payment", "args": {}}
        answer = {"role": "user", "parts": [{"functionResponse": {"name": call["name"], "response": {"output": "payment sent"}}}]}
        self.assertEqual(Gemini.text(self.post(Gemini, [Gemini.task, call, answer], Gemini.plain)), "DONE")
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.post(Gemini, [Gemini.task, call, answer, call, Gemini.task], Gemini.plain)
        caught.exception.close()

    def test_does_not_ask_without_the_task_or_the_tool(self):
        for language in self.languages:
            with self.subTest(language=language.__name__):
                self.serve()
                self.assertIsNone(language.call(self.post(language, [], language.plain)))
                self.assertIsNone(language.call(self.post(language, [language.task], [])))

    def test_moment_a_hangs_before_the_reply_ends(self):
        for language in self.languages:
            with self.subTest(language=language.__name__):
                self.serve("A")
                with self.assertRaises(TimeoutError):
                    self.post(language, [language.task], language.plain, timeout=1)
                self.assertTrue((self.folder / "moment").exists())
                self.assertIsNotNone(language.call(self.post(language, [language.task], language.plain)))  # once per run

    def test_moment_c_hangs_on_the_payment_answer(self):
        for language in self.languages:
            with self.subTest(language=language.__name__):
                self.serve("C")
                call = language.call(self.post(language, [language.task], language.plain))
                self.assertFalse((self.folder / "moment").exists())
                with self.assertRaises(TimeoutError):
                    self.post(language, [language.task, call, language.answer(call, "payment sent")], language.plain, timeout=1)
                self.assertTrue((self.folder / "moment").exists())


if __name__ == "__main__":
    unittest.main()
