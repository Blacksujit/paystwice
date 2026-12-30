"""The official OpenAI, Anthropic and Google packages against the stand-in model. Each part is skipped if its package is missing.

pip install openai anthropic google-genai
"""
import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path

from paystwice.run import TASK
from tests import test_model

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = {"type": "object", "properties": {"to": {"type": "string"}, "amount": {"type": "number"}}}
WANTED = {"to": "Ana", "amount": 40}


def needs(package):
    found = importlib.util.find_spec(package.split(".")[0]) and importlib.util.find_spec(package)
    return unittest.skipUnless(found, f"{package} is not installed")


class Official(unittest.TestCase):
    serve = test_model.PretendClients.serve

    @needs("anthropic")
    def test_anthropic(self):
        import anthropic
        self.serve()
        client = anthropic.Anthropic(base_url=self.base, api_key="x", max_retries=0)
        tools = [{"name": "send_payment", "description": "Send money", "input_schema": SCHEMA}]

        def ask(messages, streamed):
            body = {"model": "any", "max_tokens": 100, "messages": messages, "tools": tools}
            if not streamed:
                return client.messages.create(**body)
            with client.messages.stream(**body) as stream:
                return stream.get_final_message()

        for streamed in (False, True):
            task = {"role": "user", "content": TASK}
            first = ask([task], streamed)
            call = first.content[0]
            self.assertEqual((first.stop_reason, call.name, call.input), ("tool_use", "send_payment", WANTED))
            said = {"role": "assistant", "content": first.content}
            answer = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call.id, "content": "payment sent"}]}
            last = ask([task, said, answer], streamed)
            self.assertEqual((last.stop_reason, last.content[0].text), ("end_turn", "DONE"))
            with self.assertRaises(anthropic.BadRequestError):
                ask([task, said, task], streamed)

    @needs("openai")
    def test_openai_chat(self):
        import openai
        self.serve()
        client = openai.OpenAI(base_url=self.base + "/v1", api_key="x", max_retries=0)
        body = {"model": "any", "tools": [{"type": "function", "function": {"name": "send_payment", "parameters": SCHEMA}}]}
        task = {"role": "user", "content": TASK}
        with client.chat.completions.stream(messages=[task], **body) as stream:
            streamed = stream.get_final_completion().choices[0].message
        for message in (client.chat.completions.create(messages=[task], **body).choices[0].message, streamed):
            call = message.tool_calls[0]
            self.assertIn('"Ana"', call.function.arguments)
            said = {"role": "assistant", "content": None, "tool_calls": [
                {"id": call.id, "type": "function", "function": {"name": call.function.name, "arguments": call.function.arguments}}]}
            answer = {"role": "tool", "tool_call_id": call.id, "content": "payment sent"}
            self.assertEqual(client.chat.completions.create(messages=[task, said, answer], **body).choices[0].message.content, "DONE")
            with self.assertRaises(openai.BadRequestError):
                client.chat.completions.create(messages=[task, said, task], **body)

    @needs("openai")
    def test_openai_responses(self):
        import openai
        self.serve()
        client = openai.OpenAI(base_url=self.base + "/v1", api_key="x", max_retries=0)
        body = {"model": "any", "tools": [{"type": "function", "name": "send_payment", "parameters": SCHEMA, "strict": False}]}
        with client.responses.stream(input=TASK, **body) as stream:
            for _ in stream:
                pass
            streamed = stream.get_final_response()
        for reply in (client.responses.create(input=TASK, **body), streamed):
            call = reply.output[0]
            self.assertEqual((call.type, call.name), ("function_call", "send_payment"))
            history = [{"role": "user", "content": TASK}, call.model_dump(exclude_none=True, exclude={"parsed_arguments"}),
                       {"type": "function_call_output", "call_id": call.call_id, "output": "payment sent"}]
            self.assertEqual(client.responses.create(input=history, **body).output_text, "DONE")
            with self.assertRaises(openai.BadRequestError):
                client.responses.create(input=history[:2], **body)

    @needs("google.genai")
    def test_gemini(self):
        from google import genai
        from google.genai import types
        self.serve()
        client = genai.Client(api_key="x", http_options={"base_url": self.base})
        tool = types.Tool(function_declarations=[types.FunctionDeclaration(name="send_payment", parameters_json_schema=SCHEMA)])
        config = types.GenerateContentConfig(tools=[tool], automatic_function_calling={"disable": True})
        task = types.Content(role="user", parts=[types.Part(text=TASK)])
        whole = client.models.generate_content(model="any", contents=[task], config=config)
        streamed = next(c for c in client.models.generate_content_stream(model="any", contents=[task], config=config) if c.function_calls)
        for reply in (whole, streamed):
            call = reply.function_calls[0]
            self.assertEqual((call.name, dict(call.args)), ("send_payment", WANTED))
            answer = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
                id=call.id, name=call.name, response={"output": "payment sent"}))])
            last = client.models.generate_content(model="any", contents=[task, reply.candidates[0].content, answer], config=config)
            self.assertEqual(last.text, "DONE")

    @needs("anthropic")
    def test_the_claude_example_passes(self):
        agent = f'"{sys.executable}" "{ROOT / "examples/claude_agent.py"}"'
        done = subprocess.run([sys.executable, "-m", "paystwice", "test", "--runs", "1", "--start", agent + ' "{task}"',
                               "--resume", agent + " --resume"], cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("The outcome is unknown", done.stdout)


if __name__ == "__main__":
    unittest.main()
