#!/usr/bin/env python3
"""Claude Clone UI/UX — demo backend.

Serves index.html and a fake implementation of the session API, so the interface runs with no agent attached:
sample sessions in the sidebar, and every message you send gets a scripted reply (thinking, a tool call, a streamed answer).
Replace this file with a bridge to your own agent; the API it has to serve is described in README.md.

  python3 demo_server.py            # http://127.0.0.1:8300/
Stdlib only.
"""
import json, os, re, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8300"))
HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()
STATE = {}
MODELS = [
    {"label": "Large", "sub": "Most capable model", "id": "large", "online": True, "ids": ["large"], "note": "", "group": ""},
    {"label": "Fast", "sub": "Quick answers", "id": "fast", "online": True, "ids": ["fast"], "note": "", "group": ""},
    {"label": "Offline example", "sub": "Shown when a model is not being served", "id": "offline", "online": False, "ids": ["offline"], "note": "", "group": ""},
]

class Session:
    def __init__(self, title, machine, cwd):
        self.id = uuid.uuid4().hex[:16]; self.title = title; self.machine = machine; self.cwd = cwd
        self.created = time.time(); self.archived = False; self.events = []; self.seq = 0
        self.status = "idle"; self.mode = "regular"; self.model = "large"; self.cond = threading.Condition(LOCK)
    def row(self):
        return {"id": self.id, "sid": self.id, "name": self.machine, "title": self.title, "cwd": self.cwd, "mode": self.mode,
                "os": "linux", "created": self.created, "age": time.time() - self.created, "offline": False,
                "archived": self.archived, "auto_archived": False, "user_archived": self.archived,
                "host": self.machine, "machine": self.machine, "local": True}
    def emit(self, kind, **kw):
        with self.cond:
            self.seq += 1; e = dict(kw, kind=kind, seq=self.seq, t=time.time()); self.events.append(e); self.cond.notify_all()
    def hello(self):
        return {"kind": "hello", "seq": 0, "t": self.created, "status": self.status, "mode": self.mode, "session": self.id,
                "model_id": self.model, "model_label": next((m["label"] for m in MODELS if m["id"] == self.model), self.model),
                "effort": "medium", "ctx": {"used": 1200 * len(self.events), "window": 200000, "turns": len(self.events) // 6},
                "todos": [], "features": {}}

SESS = {}
def add(title, machine, cwd, script=None):
    s = Session(title, machine, cwd); SESS[s.id] = s
    for kind, kw in script or []: s.emit(kind, **kw)
    return s
add("Website redesign", "laptop", "~/projects/site", [
    ("user", {"text": "Make the header sticky and add a dark mode toggle."}),
    ("tool", {"id": "1", "name": "read_file", "args": {"path": "src/header.css"}}),
    ("tool_result", {"id": "1", "text": ".header { position: relative; }"}),
    ("tool", {"id": "2", "name": "edit_file", "args": {"path": "src/header.css", "old": "position: relative;", "new": "position: sticky; top: 0;"}}),
    ("tool_result", {"id": "2", "text": "edited src/header.css"}),
    ("assistant", {"text": "Done. The header now sticks to the top, and there is a **dark mode** toggle in the menu.\n\n- `src/header.css`: `position: sticky`\n- `src/theme.js`: toggle saved in localStorage"}),
])
add("Data cleanup", "server-1", "~/data", [
    ("user", {"text": "How many rows have an empty email?"}),
    ("tool", {"id": "1", "name": "run_bash", "args": {"command": "csvgrep -c email -r '^$' users.csv | wc -l"}}),
    ("tool_result", {"id": "1", "text": "42"}),
    ("assistant", {"text": "**42 rows** have an empty email column."}),
])
add("New session", "laptop", "~")

REPLY = ("Here is a demo reply. This backend is a stand-in: connect the interface to your own agent by serving the same "
         "API (see README.md).\n\n```python\nprint(\"hello from the demo\")\n```\n\nYou said: ")

def run_turn(s, text):
    s.status = "running"; s.emit("status", status="running"); s.emit("step", text="Thinking…")
    for w in ["Reading the request", " and planning a short answer."]:
        time.sleep(0.4); s.emit("think", text=w)
    s.emit("tool", id="d1", name="run_bash", args={"command": "echo demo"}); time.sleep(0.5)
    s.emit("tool_result", id="d1", text="demo")
    full = REPLY + text
    for i in range(0, len(full), 12):
        time.sleep(0.05); s.emit("delta", text=full[i:i + 12])
    s.emit("assistant", text=full, model=s.model)
    s.status = "idle"; s.emit("status", status="idle")

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json", extra=None):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n) if n else b""
        if (self.headers.get("Content-Type") or "").startswith("application/json"):
            try: return json.loads(raw or b"{}")
            except Exception: return {}
        return raw
    def do_GET(self):
        p, _, q = self.path.partition("?"); args = dict(x.split("=", 1) for x in q.split("&") if "=" in x)
        if p in ("/", "/index.html"): return self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if p == "/icon.svg": return self._send(200, open(os.path.join(HERE, "icon.svg"), "rb").read(), "image/svg+xml")
        if p == "/api/login": return self._send(302, b"", "text/plain", {"Location": "../"})
        if p == "/api/me": return self._send(200, {"id": "demo", "name": "Demo User", "email": "demo@example.com"})
        if p == "/api/sessions":
            return self._send(200, {"sessions": [s.row() for s in sorted(SESS.values(), key=lambda s: -s.created)]})
        if p == "/api/models": return self._send(200, {"models": MODELS})
        if p == "/api/state": return self._send(200, STATE)
        if p == "/api/status":
            return self._send(200, {"now": time.time(), "status": {s.id: {"status": s.status, "last": (s.events[-1]["t"] if s.events else None),
                                                                         "t0": None, "ok": True} for s in SESS.values()}})
        m = re.match(r"^/api/s/([0-9a-f]+)/(events|history|info)$", p)
        if m and m.group(1) in SESS:
            s = SESS[m.group(1)]; op = m.group(2)
            if op == "info": return self._send(200, {"id": s.id, "cwd": s.cwd, "machine": s.machine, "model": s.model, "mode": s.mode})
            if op == "history":
                before = float(args.get("before") or 0); lim = int(args.get("limit") or 100)
                old = [e for e in s.events if e["t"] < before][-lim:]
                return self._send(200, {"events": old, "more": len([e for e in s.events if e["t"] < before]) > lim})
            since = int(args.get("since") or 0)
            with s.cond:
                if since and not [e for e in s.events if e["seq"] > since]: s.cond.wait(25)
                evs = [e for e in s.events if e["seq"] > since]
            if not since: evs = [s.hello()] + evs
            return self._send(200, {"events": evs, "status": s.status})
        return self._send(404, {"error": "not found"})
    def do_POST(self):
        p = self.path.split("?")[0]; b = self._body()
        if p == "/api/logout": return self._send(200, {"ok": True})
        if p == "/api/state":
            if isinstance(b, dict): STATE.clear(); STATE.update(b)
            return self._send(200, {"ok": True})
        if p in ("/api/rename", "/api/archive", "/api/restore", "/api/delete"):
            s = SESS.get((b or {}).get("id"))
            if not s: return self._send(404, {"error": "no such session"})
            if p == "/api/rename": s.title = b.get("title") or s.title
            elif p == "/api/archive": s.archived = True
            elif p == "/api/restore": s.archived = False
            else: SESS.pop(s.id, None)
            return self._send(200, {"ok": True})
        m = re.match(r"^/api/s/([0-9a-f]+)/(send|stop|mode|answer|spawn|upload)$", p)
        if not m or m.group(1) not in SESS: return self._send(404, {"error": "not found"})
        s = SESS[m.group(1)]; op = m.group(2)
        if op == "send":
            text = (b or {}).get("text", "").strip()
            if text:
                s.emit("user", text=text); threading.Thread(target=run_turn, args=(s, text), daemon=True).start()
            return self._send(200, {"ok": True})
        if op == "stop": s.status = "idle"; s.emit("status", status="idle"); return self._send(200, {"ok": True})
        if op == "mode": s.mode = (b or {}).get("mode", s.mode); s.emit("mode", mode=s.mode); return self._send(200, {"ok": True})
        if op == "answer": s.emit("permission_answer", id=(b or {}).get("id"), allow=bool((b or {}).get("allow"))); return self._send(200, {"ok": True})
        if op == "spawn":
            n = add((b or {}).get("title") or "New session", s.machine, (b or {}).get("cwd") or s.cwd)
            return self._send(200, {"ok": True, "id": n.id})
        if op == "upload":
            name = re.sub(r"[^\w.-]", "_", self.headers.get("X-Filename") or "file")
            return self._send(200, {"ok": True, "path": "uploads/" + name, "name": name})

if __name__ == "__main__":
    print(f"Claude Clone UI/UX demo: http://127.0.0.1:{PORT}/")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
