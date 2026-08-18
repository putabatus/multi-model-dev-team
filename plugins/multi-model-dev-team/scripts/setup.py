#!/usr/bin/env python3
"""Short-lived localhost setup UI; secrets go only to macOS Keychain."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, re, secrets, subprocess, threading, time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

ROOT = Path.home()/"Library"/"Application Support"/"MultiModelDevTeam"
REGISTRY = ROOT/"providers.json"
TOKEN = secrets.token_urlsafe(24)
LAST = time.monotonic()
BUILTINS = {"mimo":("MiMo","codex-mimo-api-key"),"qwen":("Qwen","codex-qwen-api-key"),"deepseek":("DeepSeek","codex-deepseek-api-key")}

def has_key(service):
    return subprocess.run(["/usr/bin/security","find-generic-password","-a",os.environ.get("USER",""),"-s",service,"-w"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
def set_key(service,value):
    subprocess.run(["/usr/bin/security","add-generic-password","-U","-a",os.environ.get("USER",""),"-s",service,"-w",value],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
def del_key(service):
    subprocess.run(["/usr/bin/security","delete-generic-password","-a",os.environ.get("USER",""),"-s",service],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def load():
    try:
        data=json.loads(REGISTRY.read_text()); return data if isinstance(data.get("providers"),dict) else {"providers":{}}
    except (OSError,json.JSONDecodeError): return {"providers":{}}
def save(data):
    ROOT.mkdir(parents=True,exist_ok=True); tmp=REGISTRY.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)); os.chmod(tmp,0o600); tmp.replace(REGISTRY)

def html(message=""):
    cards="".join(f'''<form method=post action=/builtin class=card><input type=hidden name=token value="{TOKEN}"><input type=hidden name=worker value="{w}"><div class=row><h3>{n}</h3><b class="{'ok' if has_key(s) else 'bad'}">{'Подключено' if has_key(s) else 'Нет ключа'}</b></div><label>API-ключ</label><input type=password name=api_key autocomplete=new-password placeholder="Новый ключ"><div class=actions><button>Сохранить</button><button class=light name=delete value=1>Удалить</button></div></form>''' for w,(n,s) in BUILTINS.items())
    rows="".join(f'''<tr><td><strong>{escape(str(p.get('name',i)))}</strong><small>{escape(i)}</small></td><td>{escape(str(p.get('kind','responses')))}</td><td>{escape(str(p.get('model','')))}</td><td><b class="{'ok' if not p.get('requires_key',True) or has_key('codex-model-team-'+i) else 'bad'}">{'Готов' if not p.get('requires_key',True) or has_key('codex-model-team-'+i) else 'Нет ключа'}</b></td><td><form method=post action=/delete><input type=hidden name=token value="{TOKEN}"><input type=hidden name=provider_id value="{escape(i)}"><button class=del>Удалить</button></form></td></tr>''' for i,p in load()["providers"].items()) or '<tr><td colspan=5 class=empty>Своих моделей пока нет</td></tr>'
    note=f'<div class=note>{escape(message)}</div>' if message else ''
    return f'''<!doctype html><html lang=ru><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Model Team</title><style>
    :root{{--ink:#19211f;--muted:#6a746f;--paper:#f3eee4;--card:#fffdf8;--accent:#e85d3f;--line:#d9d1c4}}*{{box-sizing:border-box}}body{{margin:0;color:var(--ink);font:15px/1.5 "Avenir Next",sans-serif;background:radial-gradient(circle at 5% 0,#ffc9a5,transparent 32%),linear-gradient(145deg,#edf5eb,var(--paper));min-height:100vh}}main{{max-width:1080px;margin:auto;padding:50px 24px 80px}}header{{display:flex;justify-content:space-between;align-items:end;gap:24px}}h1{{font:700 clamp(38px,7vw,70px)/.95 Georgia,serif;margin:0}}header p{{max-width:360px;color:var(--muted)}}h2{{font:700 26px Georgia,serif;margin:42px 0 15px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.card,.panel{{background:#fffdf8eF;border:1px solid var(--line);border-radius:20px;padding:20px;box-shadow:0 18px 45px #51462f1c}}.row{{display:flex;justify-content:space-between;align-items:center}}h3{{margin:0}}label{{display:block;margin:13px 0 5px;color:var(--muted);font-size:12px;font-weight:700;text-transform:uppercase}}input,select{{width:100%;border:1px solid var(--line);border-radius:11px;padding:11px;background:white;font:inherit}}button{{border:0;border-radius:11px;padding:10px 14px;background:var(--ink);color:white;font-weight:700}}.actions{{display:flex;gap:8px;margin-top:14px}}.light{{background:#ece6da;color:var(--ink)}}.del{{background:#f5ded7;color:#96331f}}.ok,.bad{{font-size:12px;padding:5px 9px;border-radius:99px;white-space:nowrap}}.ok{{background:#dcecdf;color:#356b50}}.bad{{background:#f5ded7;color:#96331f}}.formgrid{{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}}.wide{{grid-column:1/-1}}.check{{display:flex;gap:8px;align-items:center;text-transform:none;font-size:14px}}.check input{{width:auto}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:12px;border-bottom:1px solid var(--line)}}small{{display:block;color:var(--muted)}}.empty{{text-align:center;color:var(--muted)}}.hint{{font-size:13px;color:var(--muted)}}.note{{margin-top:24px;padding:12px 16px;border-radius:13px;background:#dcecdf}}code{{background:#ece6da;padding:2px 5px;border-radius:5px}}@media(max-width:760px){{header{{display:block}}.grid,.formgrid{{grid-template-columns:1fr}}.wide{{grid-column:auto}}table{{display:block;overflow:auto}}}}</style></head><body><main><header><h1>Model Team<br>Control Room</h1><p>Ключи сохраняются только в Связке ключей macOS и никогда не записываются в плагин.</p></header>{note}<h2>Встроенная команда</h2><div class=grid>{cards}</div><h2>Свои облачные и локальные модели</h2><div class=panel><form method=post action=/custom class=formgrid><input type=hidden name=token value="{TOKEN}"><div><label>Короткий ID</label><input name=provider_id required pattern="[a-z0-9][a-z0-9_-]{{0,31}}" placeholder=my-coder></div><div><label>Название</label><input name=name required placeholder="Моя модель"></div><div><label>Тип</label><select name=kind><option value=responses>OpenAI-compatible Responses API</option><option value=lmstudio>LM Studio локально</option><option value=ollama>Ollama локально</option></select></div><div><label>Имя модели</label><input name=model required placeholder=model-name></div><div class=wide><label>Base URL</label><input name=base_url placeholder="http://127.0.0.1:1234/v1"><div class=hint>Для произвольного API нужен endpoint <code>/v1/responses</code>. Для LM Studio/Ollama поле не нужно.</div></div><div><label>Контекст</label><input type=number min=1024 name=context_window placeholder=131072></div><div><label>API-ключ</label><input type=password name=api_key autocomplete=new-password placeholder="Необязательно для локальных"></div><label class="check wide"><input type=checkbox name=requires_key value=1> Требовать API-ключ</label><div class="actions wide"><button>Добавить или обновить</button></div></form></div><h2>Подключённые модели</h2><div class=panel><table><thead><tr><th>Провайдер</th><th>Тип</th><th>Модель</th><th>Статус</th><th></th></tr></thead><tbody>{rows}</tbody></table></div></main></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def auth(self,v=None):
        q=parse_qs(urlparse(self.path).query); return (v or {}).get("token",[""])[0]==TOKEN or q.get("token",[""])[0]==TOKEN
    def redirect(self,msg):
        self.send_response(303); self.send_header("Location","/?"+urlencode({"token":TOKEN,"message":msg})); self.end_headers()
    def do_GET(self):
        global LAST; LAST=time.monotonic()
        if not self.auth(): self.send_error(403); return
        msg=parse_qs(urlparse(self.path).query).get("message",[""])[0]; body=html(msg).encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        global LAST; LAST=time.monotonic(); n=min(int(self.headers.get("Content-Length","0")),100000); v=parse_qs(self.rfile.read(n).decode())
        if not self.auth(v): self.send_error(403); return
        try:
            if self.path=="/builtin":
                w=v.get("worker",[""])[0]
                if w not in BUILTINS: raise ValueError("Неизвестная модель")
                if v.get("delete")==["1"]: del_key(BUILTINS[w][1]); self.redirect("Ключ удалён")
                else:
                    key=v.get("api_key",[""])[0].strip()
                    if not key: raise ValueError("Введите ключ")
                    set_key(BUILTINS[w][1],key); self.redirect(f"Ключ {BUILTINS[w][0]} сохранён")
            elif self.path=="/custom":
                pid=v.get("provider_id",[""])[0].lower().strip(); kind=v.get("kind",["responses"])[0]; base=v.get("base_url",[""])[0].rstrip("/")
                if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}",pid): raise ValueError("Неверный ID")
                if kind not in ("responses","lmstudio","ollama"): raise ValueError("Неверный тип")
                if kind=="responses" and not re.match(r"^https?://",base): raise ValueError("Нужен http(s) Base URL")
                data=load(); data["providers"][pid]={"name":v.get("name",[pid])[0].strip(),"kind":kind,"model":v.get("model",[""])[0].strip(),"base_url":base,"context_window":int(v.get("context_window",["0"])[0] or 0),"requires_key":v.get("requires_key")==["1"]}; save(data)
                key=v.get("api_key",[""])[0].strip()
                if key: set_key("codex-model-team-"+pid,key)
                self.redirect(f"Модель {pid} сохранена")
            elif self.path=="/delete":
                pid=v.get("provider_id",[""])[0]; data=load(); data["providers"].pop(pid,None); save(data); del_key("codex-model-team-"+pid); self.redirect(f"Модель {pid} удалена")
            else: self.send_error(404)
        except (ValueError,subprocess.CalledProcessError) as e: self.redirect("Ошибка: "+str(e))

def monitor(server):
    while time.monotonic()-LAST<900: time.sleep(5)
    server.shutdown()
def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler); url=f"http://127.0.0.1:{server.server_port}/?"+urlencode({"token":TOKEN})
    threading.Thread(target=monitor,args=(server,),daemon=True).start(); subprocess.run(["/usr/bin/open",url]); server.serve_forever()
if __name__=="__main__": main()
