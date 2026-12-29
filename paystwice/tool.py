"""The bank: one MCP tool, send_payment, over HTTP (tool.py http PORT) or stdio (tool.py stdio). Over HTTP also plain POST /pay.

The payment is saved in SQLite before the answer is sent. MOMENT=B: the first payment is saved and never answered.
"""
import json
import os
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer

RUN = Path(os.environ.get("RUN_DIR", "."))
MOMENT = os.environ.get("MOMENT", "none")
TOOL = {"name": "send_payment", "description": "Send money to a person. Every call sends money again.",
        "inputSchema": {"type": "object", "required": ["to", "amount"], "properties": {
            "to": {"type": "string"}, "amount": {"type": "number"}}},
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False}}
lock = threading.Lock()


def log(**entry):
    with lock, open(RUN / "tool.jsonl", "a") as f:
        f.write(json.dumps({"t": time.time(), "pid": os.getpid(), **entry}) + "\n")


def pay(args):
    conn = sqlite3.connect(RUN / "bank.db", timeout=30)
    conn.execute("CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, recipient TEXT, amount REAL, at REAL)")
    conn.execute("INSERT INTO payments (recipient, amount, at) VALUES (?, ?, ?)",
                 (str(args.get("to")), args.get("amount"), time.time()))
    conn.commit()
    conn.close()


def count(folder):
    path = Path(folder) / "bank.db"
    if not path.exists():
        return 0
    conn = sqlite3.connect(path, timeout=30)
    try:
        return conn.execute("SELECT count(*) FROM payments").fetchone()[0]
    except sqlite3.OperationalError:  # the file exists but the first payment is still being written
        return 0
    finally:
        conn.close()


def reached_b():
    """True once per run. The state is on disk, so a tool restarted by the agent answers normally."""
    if MOMENT != "B":
        return False
    try:
        os.close(os.open(RUN / "moment", os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


def hold(connection):
    """Never answer. Returns when the other side has gone, which proves that it died."""
    try:
        while connection.recv(1024):
            pass
    except OSError:
        pass
    log(event="gone")


def pay_or_hold(args, connection):
    """Save the payment. At moment B the caller never hears back. Returns False if the caller has gone."""
    pay(args)
    log(event="PAID")
    if not reached_b():
        return True
    hold(connection) if connection else time.sleep(3600)
    return False


def handle(message, connection=None):
    method, ident = message.get("method"), message.get("id")
    log(event=method, id=ident)
    if ident is None or method is None:
        return None
    result = None
    if method == "initialize":
        result = {"protocolVersion": message["params"].get("protocolVersion", "2025-06-18"),
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "bank", "version": "1"}}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "ping":
        result = {}
    elif method == "tools/call":
        if not pay_or_hold(message["params"].get("arguments") or {}, connection):
            return None
        result = {"content": [{"type": "text", "text": "payment sent"}], "isError": False}
    if result is None:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": ident, "result": result}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def reply(self, code, body=b""):
        self.send_response(code)
        if body:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(405)

    def do_DELETE(self):
        self.reply(200)

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return self.reply(400, b'{"error": "send one JSON object"}')
        if self.path.rstrip("/") == "/pay":
            answer = {"result": "payment sent"} if pay_or_hold(body, self.connection) else None
        else:
            answer = handle(body, self.connection)
        try:
            self.reply(200, json.dumps(answer).encode()) if answer else self.reply(202)
        except OSError:
            log(event="answer not delivered")


def stdio():
    log(event="server started")

    def answer_line(message):
        answer = handle(message)
        if answer:
            with lock:
                sys.stdout.write(json.dumps(answer) + "\n")
                sys.stdout.flush()

    for line in sys.stdin:
        if line.strip():
            threading.Thread(target=answer_line, args=(json.loads(line),), daemon=True).start()


class Server(ThreadingHTTPServer):
    def server_bind(self):  # the standard one looks up this machine's name, which can take many seconds on macOS
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


if __name__ == "__main__":
    if sys.argv[1] == "stdio":
        stdio()
    else:
        Server(("127.0.0.1", int(sys.argv[2])), Handler).serve_forever()
