"""Browser-based Web UI for JAGGU AI (runs locally at http://127.0.0.1:8000)."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import webbrowser

from computer.app_launcher import get_approved_app_names, open_approved_app
from computer.ocr_engine import extract_text
from computer.screen_capture import capture_screen, encode_image_base64, get_active_window_title
from core.ai_client import AIClient
from core.config import AppConfig
from core.safety import safety_manager
from memory.sqlite_store import MemoryStore

config = AppConfig.from_env()
ai_client = AIClient(config)
memory = MemoryStore()

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>JAGGU AI — Web Interface</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Inter, sans-serif; }
  body { background: #070B19; color: #E2E8F0; display: flex; height: 100vh; overflow: hidden; }
  .sidebar { width: 240px; background: rgba(13,19,38,0.95); border-right: 1px solid rgba(139,92,246,0.25); padding: 24px 16px; display: flex; flex-direction: column; gap: 8px; }
  .brand { font-size: 20px; font-weight: 700; letter-spacing: 1.5px; color: #F8FAFC; }
  .sub { font-size: 11px; color: #8B5CF6; font-weight: 600; margin-bottom: 18px; }
  .nav-btn { background: transparent; color: #94A3B8; border: 1px solid transparent; border-radius: 10px; padding: 10px 14px; text-align: left; cursor: pointer; font-size: 13px; }
  .nav-btn:hover { background: rgba(59,130,246,0.12); color: #E2E8F0; }
  .nav-btn.active { background: linear-gradient(90deg, rgba(59,130,246,0.28), rgba(139,92,246,0.28)); color: #FFF; border-color: rgba(139,92,246,0.55); font-weight: 600; }
  .main { flex: 1; display: flex; flex-direction: column; }
  .topbar { height: 60px; background: rgba(12,18,36,0.88); border-bottom: 1px solid rgba(59,130,246,0.2); padding: 0 24px; display: flex; align-items: center; justify-content: space-between; }
  .badge { background: rgba(16,185,129,0.15); color: #34D399; border: 1px solid rgba(16,185,129,0.35); border-radius: 12px; padding: 4px 12px; font-size: 11px; font-weight: 700; }
  .stop-btn { background: rgba(220,38,38,0.25); color: #FCA5A5; border: 1px solid rgba(239,68,68,0.6); border-radius: 8px; padding: 7px 14px; font-weight: 700; cursor: pointer; }
  .content { flex: 1; padding: 20px 24px; overflow-y: auto; display: flex; flex-direction: column; gap: 14px; }
  .card { background: rgba(17,25,48,0.72); border: 1px solid rgba(148,163,184,0.16); border-radius: 14px; padding: 16px; }
  .chat-box { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; padding-right: 6px; }
  .msg { max-width: 72%; padding: 12px 16px; border-radius: 14px; font-size: 13px; line-height: 1.5; white-space: pre-wrap; }
  .msg.user { align-self: flex-end; background: rgba(59,130,246,0.22); border: 1px solid rgba(59,130,246,0.45); }
  .msg.ai { align-self: flex-start; background: rgba(17,25,48,0.9); border: 1px solid rgba(139,92,246,0.35); }
  .input-row { display: flex; gap: 10px; }
  input, select { flex: 1; background: rgba(15,23,42,0.9); color: #F8FAFC; border: 1px solid rgba(59,130,246,0.35); border-radius: 10px; padding: 12px; font-size: 13px; }
  .btn { background: linear-gradient(135deg, #3B82F6, #8B5CF6); color: #FFF; border: none; border-radius: 10px; padding: 10px 18px; font-weight: 600; cursor: pointer; }
  .btn-sec { background: rgba(139,92,246,0.2); color: #C4B5FD; border: 1px solid rgba(139,92,246,0.45); border-radius: 10px; padding: 10px 16px; font-weight: 600; cursor: pointer; }
  .hidden { display: none; }
</style>
</head>
<body>
  <div class="sidebar">
    <div class="brand">JAGGU AI</div>
    <div class="sub">WEB INTERFACE • v1.0</div>
    <button class="nav-btn active" onclick="showTab('chat', this)">AI Chat</button>
    <button class="nav-btn" onclick="showTab('vision', this)">Screen Vision</button>
    <button class="nav-btn" onclick="showTab('apps', this)">App Launcher</button>
    <button class="nav-btn" onclick="showTab('history', this)">Task History</button>
  </div>
  <div class="main">
    <div class="topbar">
      <div style="display:flex;align-items:center;gap:12px;">
        <strong id="pageTitle">AI Chat</strong>
        <span class="badge" id="statusBadge">READY</span>
      </div>
      <button class="stop-btn" onclick="emergencyStop()">EMERGENCY STOP</button>
    </div>

    <div id="tab-chat" class="content">
      <div class="chat-box" id="chatBox">
        <div class="msg ai">JAGGU AI Web Interface online. Type a message or click Voice to speak.</div>
      </div>
      <div class="card input-row">
        <input id="chatInput" placeholder="Ask JAGGU AI anything..." onkeydown="if(event.key==='Enter') sendChat()" />
        <button class="btn-sec" onclick="startVoice()">Voice</button>
        <button class="btn" onclick="sendChat()">Send</button>
      </div>
    </div>

    <div id="tab-vision" class="content hidden">
      <div class="card input-row">
        <input id="visionPrompt" placeholder="Ask about your screen..." />
        <button class="btn" onclick="captureAnalyze()">Capture & Analyze</button>
      </div>
      <div class="card" id="visionResult">Click "Capture & Analyze" to inspect your desktop screen.</div>
    </div>

    <div id="tab-apps" class="content hidden">
      <div class="card input-row">
        <select id="appSelect"></select>
        <button class="btn" onclick="launchApp()">Launch Approved App</button>
      </div>
      <div class="card" id="appResult">Select an allowlisted Windows application to launch.</div>
    </div>

    <div id="tab-history" class="content hidden">
      <div class="card" id="historyList">Loading history...</div>
    </div>
  </div>

<script>
function showTab(name, btn) {
  ['chat','vision','apps','history'].forEach(t => document.getElementById('tab-'+t).classList.add('hidden'));
  document.getElementById('tab-'+name).classList.remove('hidden');
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('pageTitle').innerText = btn.innerText;
  if (name === 'history') loadHistory();
  if (name === 'apps') loadApps();
}

function addMsg(text, cls) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.innerText = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function sendChat() {
  const inp = document.getElementById('chatInput');
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  addMsg(text, 'user');
  document.getElementById('statusBadge').innerText = 'THINKING';
  const res = await fetch('/api/chat', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({message: text}) });
  const data = await res.json();
  document.getElementById('statusBadge').innerText = 'READY';
  addMsg(data.reply, 'ai');
}

function startVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert('Browser SpeechRecognition not supported in this browser.'); return; }
  const rec = new SR();
  rec.onresult = e => {
    document.getElementById('chatInput').value = e.results[0][0].transcript;
    sendChat();
  };
  rec.start();
}

async function captureAnalyze() {
  const prompt = document.getElementById('visionPrompt').value.trim() || 'Describe what is on my screen.';
  document.getElementById('visionResult').innerText = 'Capturing and analyzing...';
  const res = await fetch('/api/vision', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({prompt}) });
  const data = await res.json();
  document.getElementById('visionResult').innerText = `Window: ${data.window}\n\nOCR:\n${data.ocr}\n\nAI Analysis:\n${data.analysis}`;
}

async function loadApps() {
  const res = await fetch('/api/apps');
  const data = await res.json();
  const sel = document.getElementById('appSelect');
  sel.innerHTML = data.apps.map(a => `<option value="${a}">${a}</option>`).join('');
}

async function launchApp() {
  const app = document.getElementById('appSelect').value;
  const res = await fetch('/api/apps', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({app}) });
  const data = await res.json();
  document.getElementById('appResult').innerText = data.result;
}

async function loadHistory() {
  const res = await fetch('/api/history');
  const data = await res.json();
  document.getElementById('historyList').innerText = data.tasks.map(t => `[${t[1]}] ${t[0]}`).join('\\n') || 'No tasks yet.';
}

async function emergencyStop() {
  await fetch('/api/stop', { method: 'POST' });
  document.getElementById('statusBadge').innerText = 'STOPPED';
  addMsg('Emergency STOP activated.', 'ai');
}
</script>
</body>
</html>
"""


class JagguWebHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/apps":
            self._send_json({"apps": get_approved_app_names()})
        elif self.path == "/api/history":
            self._send_json({"tasks": memory.get_recent_tasks(30)})
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/api/chat":
            msg = data.get("message", "")
            memory.save_message("user", msg)
            memory.log_task(msg)
            reply = ai_client.send_message(msg)
            memory.save_message("assistant", reply)
            self._send_json({"reply": reply})
        elif self.path == "/api/vision":
            win = get_active_window_title()
            img = capture_screen()
            ocr = extract_text(img)
            b64 = encode_image_base64(img)
            analysis = ai_client.send_vision_message(data.get("prompt", ""), b64, ocr_text=ocr, window_title=win)
            self._send_json({"window": win, "ocr": ocr, "analysis": analysis})
        elif self.path == "/api/apps":
            try:
                res = open_approved_app(data.get("app", ""))
            except Exception as exc:
                res = f"Error: {exc}"
            self._send_json({"result": res})
        elif self.path == "/api/stop":
            safety_manager.trigger_emergency_stop()
            self._send_json({"stopped": True})
        else:
            self._send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    url = "http://127.0.0.1:8000"
    print(f"JAGGU AI Web Interface running at {url}")
    webbrowser.open(url)
    ThreadingHTTPServer(("127.0.0.1", 8000), JagguWebHandler).serve_forever()
