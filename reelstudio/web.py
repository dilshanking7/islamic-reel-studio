from __future__ import annotations
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from .config import DATA_DIR, ROOT, DRAFT_DIR
from .db import init_db, connect
from .sequence import next_day, publication_history
from .config import ROOT

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Islamic Reel Studio</title><style>
:root{color-scheme:dark;font:16px system-ui;background:#08111f;color:#edf5fa}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 20% 0,#163c49,#08111f 55%);min-height:100vh}.wrap{max-width:1100px;margin:auto;padding:32px 18px}.top{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}.brand{font-size:25px;font-weight:800;letter-spacing:.3px}.muted{color:#9cb2c2}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:24px 0}.card,.panel{background:#101e30;border:1px solid #263c51;border-radius:18px;padding:20px;box-shadow:0 12px 35px #0003}.label{color:#a6bdcc;font-size:13px}.value{font-size:38px;font-weight:800;margin-top:7px}.panel{margin:16px 0}button{background:#58d6c2;color:#061b22;border:0;border-radius:10px;padding:12px 18px;font-weight:750;cursor:pointer}button:disabled{opacity:.5}input,textarea{width:100%;background:#081522;color:#fff;border:1px solid #38536b;border-radius:10px;padding:12px;margin:7px 0 14px}textarea{min-height:100px}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #2a4054}a{color:#73e2d0}.status{padding:8px 12px;border-radius:30px;background:#163c49;color:#a7f2e4}pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#b8d4e4}@media(max-width:600px){.value{font-size:30px}td,th{font-size:13px;padding:7px}}</style></head><body><main class="wrap">
<div class="top"><div><div class="brand">✦ Islamic Reel Studio</div><div class="muted">Cinematic vertical video workspace</div></div><span class="status" id="status">Local workspace</span></div>
<section class="grid"><div class="card"><div class="label">NEXT REEL</div><div class="value" id="day">Day 44</div><div class="muted">Advances after verified publish</div></div><div class="card"><div class="label">PUBLISHED REELS</div><div class="value" id="count">0</div><div class="muted">Persistent SQLite ledger</div></div><div class="card"><div class="label">RENDER ENGINE</div><div class="value">9:16</div><div class="muted">1080 × 1920 cinematic composition</div></div></section>
<section class="panel"><h2>Create a script</h2><p class="muted">Add scenes as JSON. Human review is required before Instagram publishing.</p><label>Topic</label><input id="topic" maxlength="160" value="Sabr aur umeed"><label>Scenes JSON</label><textarea id="scenes">[{"title":"Sabr ka matlab","visual":"Peaceful dawn over a modern city skyline","narration":"Sabr ka matlab mushkil waqt mein bhi sahi raaste par qayam rehna hai.","duration":5},{"title":"Umeed zinda rakho","visual":"Warm light through a geometric arch","narration":"Allah ki rehmat se umeed rakhna ek khoobsurat yaad-dihani hai.","duration":6},{"title":"Chhota sa amal","visual":"A peaceful desk with a book and warm light","narration":"Aaj ek chhota nek kaam ikhlas ke saath karein.","duration":6}]</textarea><button id="render">Render video</button><pre id="result"></pre><div id="preview"></div></section>
<section class="panel"><h2>Publication history</h2><div id="history" class="muted">Loading…</div></section>
<p class="muted">Dashboard binds to localhost only. Keep your .env and database private. Rendering requires FFmpeg.</p></main><script>
async function refresh(){let r=await fetch('/api/state');let j=await r.json();document.querySelector('#day').textContent='Day '+j.next_day;document.querySelector('#count').textContent=j.publications.length;document.querySelector('#history').innerHTML=j.publications.length?'<table><tr><th>Day</th><th>Platform</th><th>Published</th><th>Link</th></tr>'+j.publications.map(x=>'<tr><td>'+x.day+'</td><td>'+x.platform+'</td><td>'+x.published_at+'</td><td>'+(x.permalink?'<a target="_blank" rel="noopener" href="'+x.permalink+'">Open</a>':'—')+'</td></tr>').join('')+'</table>':'No published reels yet.'}
document.querySelector('#render').onclick=async()=>{let b=document.querySelector('#render'),out=document.querySelector('#result');b.disabled=true;out.textContent='Rendering…';try{let scenes=JSON.parse(document.querySelector('#scenes').value);let r=await fetch('/api/render',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topic:document.querySelector('#topic').value,scenes})});let j=await r.json();out.textContent=JSON.stringify(j,null,2);if(j.ok){document.querySelector('#preview').innerHTML='<video controls playsinline style="width:min(360px,100%);border-radius:16px;margin-top:14px" src="/api/video?id='+encodeURIComponent(j.draft_id)+'"></video>';refresh()}}catch(e){out.textContent='Error: '+e.message}finally{b.disabled=false}};
refresh();
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        raw=body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type",ctype+"; charset=utf-8")
        self.send_header("Content-Length",str(len(raw))); self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers(); self.wfile.write(raw)
    def _auth(self):
        # This build is intentionally loopback-only; no remote dashboard access.
        return self.client_address[0] in ("127.0.0.1","::1")
    def do_GET(self):
        if not self._auth(): return self._send(401,'{"error":"unauthorized"}')
        parsed=urlparse(self.path)
        if parsed.path=="/":
            return self._send(200,PAGE,"text/html")
        if parsed.path=="/api/state":
            pubs=publication_history(100)
            return self._send(200,json.dumps({"next_day":next_day(),"publications":pubs}))
        if parsed.path=="/api/video":
            from urllib.parse import parse_qs
            from .script import safe_id
            from pathlib import Path
            try: draft=safe_id(parse_qs(parsed.query).get("id",[""])[0])
            except ValueError: return self._send(400,'{"error":"bad id"}')
            with connect() as c: row=c.execute("SELECT render_path FROM drafts WHERE id=?",(draft,)).fetchone()
            if not row: return self._send(404,'{"error":"not found"}')
            video=Path(row["render_path"]).resolve()
            if not video.is_file() or DRAFT_DIR.resolve() not in video.parents:
                return self._send(404,'{"error":"not found"}')
            raw=video.read_bytes()
            self.send_response(200); self.send_header("Content-Type","video/mp4")
            self.send_header("Content-Length",str(len(raw))); self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers(); self.wfile.write(raw); return
        return self._send(404,'{"error":"not found"}')
    def do_POST(self):
        if not self._auth(): return self._send(401,'{"error":"unauthorized"}')
        if urlparse(self.path).path!="/api/render": return self._send(404,'{"error":"not found"}')
        try:
            size=int(self.headers.get("Content-Length","0"))
            if size>30000: return self._send(413,'{"error":"request too large"}')
            body=json.loads(self.rfile.read(size) or b"{}")
            from .render import render
            from .config import DRAFT_DIR
            import uuid
            day=next_day(); scenes=body.get("scenes")
            if not isinstance(scenes,list) or not 1<=len(scenes)<=12: raise ValueError("Provide 1–12 scenes.")
            for i,s in enumerate(scenes,1):
                if not isinstance(s,dict) or not str(s.get("narration","")).strip(): raise ValueError(f"Scene {i} needs narration.")
                s.setdefault("title",f"Scene {i}"); s.setdefault("visual","Abstract cinematic visual"); s.setdefault("duration",5)
            draft={"id":f"day-{day}-{uuid.uuid4().hex[:8]}","day":day,"topic":str(body.get("topic","Untitled"))[:160],"scenes":scenes,"caption":""}
            script_dir=DATA_DIR/"scripts"
            script_dir.mkdir(parents=True,exist_ok=True)
            script_path=script_dir/(draft["id"]+".json")
            script_path.write_text(json.dumps(draft,ensure_ascii=False,indent=2),encoding="utf-8")
            output=render(draft)
            with connect() as c:
                c.execute("INSERT INTO drafts(id,day,topic,script_path,render_path,status) VALUES(?,?,?,?,?,'ready')",
                          (draft["id"],day,draft["topic"],str(script_path),str(output)))
            return self._send(200,json.dumps({"ok":True,"draft_id":draft["id"],"day":day,"video":str(output),"note":"Review the rendered file before publishing."}))
        except Exception as e:
            return self._send(400,json.dumps({"ok":False,"error":str(e)[:500]}))
    def log_message(self,fmt,*args): pass

def serve(host="127.0.0.1",port=8765):
    if host not in ("127.0.0.1","localhost","::1"):
        raise ValueError("Remote binding is disabled in this build; use localhost.")
    init_db()
    print(f"Islamic Reel Studio: http://{host}:{port}")
    ThreadingHTTPServer((host,int(port)),Handler).serve_forever()
