#!/usr/bin/env python3
"""Secure localhost setup UI for providers and model-team role assignments."""

import json
import os
import re
import secrets
import subprocess
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path.home() / "Library" / "Application Support" / "MultiModelDevTeam"
REGISTRY = ROOT / "providers.json"
WORKFLOW = ROOT / "workflow.json"
ACCOUNT = os.environ.get("USER", "")
BUILTINS = {
    "mimo": {"name": "MiMo", "service": "codex-mimo-api-key"},
    "qwen": {"name": "Qwen", "service": "codex-qwen-api-key"},
    "deepseek": {"name": "DeepSeek", "service": "codex-deepseek-api-key"},
}
DEFAULTS = {
    "primary_coder": "mimo",
    "fallback_coder": "qwen",
    "debugger": "deepseek",
    "reviewer": "deepseek",
    "default_mode": "balanced",
    "review_threshold": "high",
    "auto_fallback": False,
}


def load_json(path, fallback):
    try:
        value = json.loads(path.read_text())
        return value if isinstance(value, dict) else fallback
    except (OSError, json.JSONDecodeError):
        return fallback


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    os.chmod(temporary, 0o600)
    temporary.replace(path)


def key_exists(service):
    return subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-a", ACCOUNT, "-s", service],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def save_key(service, value):
    subprocess.run(
        ["/usr/bin/security", "add-generic-password", "-U", "-a", ACCOUNT, "-s", service, "-w", value],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def delete_key(service):
    subprocess.run(
        ["/usr/bin/security", "delete-generic-password", "-a", ACCOUNT, "-s", service],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def workflow_state():
    value = dict(DEFAULTS)
    saved = load_json(WORKFLOW, {})
    value.update({key: saved[key] for key in DEFAULTS if key in saved})
    return value


HTML = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Multi-Model Dev Team</title>
<style>
:root{--ink:#17231d;--muted:#66736b;--paper:#f5f1e8;--card:#fffdf7;--line:#d9d5ca;--green:#276749;--green2:#3f8a63;--rust:#b4532a;--blue:#315c83;--shadow:0 18px 45px rgba(40,48,42,.12)}
*{box-sizing:border-box}body{margin:0;color:var(--ink);font:16px/1.45 Georgia,"Times New Roman",serif;background:radial-gradient(circle at 12% 6%,#d9eadc 0,transparent 28%),radial-gradient(circle at 88% 0,#f2d9be 0,transparent 24%),var(--paper)}
main{width:min(1120px,calc(100% - 32px));margin:42px auto 80px}.hero{display:grid;grid-template-columns:1fr auto;gap:24px;align-items:end;margin-bottom:28px}.eyebrow{font:700 12px/1.2 ui-monospace,SFMono-Regular,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--green)}h1{font-size:clamp(38px,6vw,72px);line-height:.95;margin:10px 0 16px;max-width:760px}.lead{font-size:19px;color:var(--muted);max-width:760px}.badge{padding:13px 18px;border:1px solid var(--green);border-radius:999px;color:var(--green);background:#eff8ef;font:700 13px ui-monospace,SFMono-Regular,monospace}.panel{background:rgba(255,253,247,.92);border:1px solid var(--line);border-radius:22px;padding:26px;box-shadow:var(--shadow);margin-top:20px}.panel-head{display:flex;justify-content:space-between;gap:16px;align-items:start;margin-bottom:20px}.panel h2{font-size:30px;margin:0}.panel p{color:var(--muted);margin:6px 0 0}.roles{display:grid;grid-template-columns:repeat(5,1fr);gap:13px}.role{position:relative;min-height:190px;padding:18px;border:1px solid var(--line);border-radius:18px;background:linear-gradient(155deg,#fff 0,#f9f6ed 100%)}.role::before{content:attr(data-index);position:absolute;right:14px;top:10px;color:#c8c4b9;font:700 30px ui-monospace,SFMono-Regular,monospace}.role h3{font-size:18px;margin:0 0 8px}.role p{font-size:13px;min-height:57px;margin-bottom:14px}.architect{border-color:#a8cbb4;background:linear-gradient(155deg,#f4fff5,#e8f3e8)}label{display:block;font:700 12px ui-monospace,SFMono-Regular,monospace;text-transform:uppercase;letter-spacing:.06em;margin:12px 0 6px;color:#48564e}select,input{width:100%;border:1px solid #bfc4bd;border-radius:10px;background:#fff;padding:11px 12px;color:var(--ink);font:15px ui-sans-serif,-apple-system,sans-serif}select:focus,input:focus{outline:2px solid #9ac8ac;border-color:var(--green)}.policy{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-top:18px;padding-top:18px;border-top:1px dashed var(--line)}.switch{display:flex;gap:10px;align-items:center;padding-top:29px}.switch input{width:20px;height:20px}.actions{display:flex;align-items:center;gap:12px;margin-top:20px}button{border:0;border-radius:11px;padding:12px 18px;background:var(--green);color:white;font:700 14px ui-sans-serif,-apple-system,sans-serif;cursor:pointer}button:hover{background:var(--green2)}button.secondary{background:#e8e5dc;color:var(--ink)}button.danger{background:#f5e0d9;color:#7c2d12}.status{font:14px ui-sans-serif,-apple-system,sans-serif;color:var(--green)}.providers{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.provider{border:1px solid var(--line);border-radius:16px;padding:17px;background:#fff}.provider h3{margin:0}.provider .state{display:inline-block;margin-top:7px;padding:4px 8px;border-radius:999px;background:#eee;color:#666;font:700 11px ui-monospace,SFMono-Regular,monospace}.provider .state.ready{background:#e1f3e5;color:#23603c}.inline{display:flex;gap:8px}.inline button{white-space:nowrap}.custom-grid{display:grid;grid-template-columns:1fr 1fr;gap:13px}.custom-list{margin-top:18px;display:grid;gap:10px}.custom-row{display:grid;grid-template-columns:1fr auto;gap:14px;align-items:center;padding:14px;border:1px solid var(--line);border-radius:14px;background:#fff}.custom-row strong{display:block}.custom-row span{color:var(--muted);font-size:13px}.note{padding:15px 17px;border-left:4px solid var(--blue);background:#edf4f8;color:#365263;border-radius:8px;margin-top:18px;font-size:14px}@media(max-width:900px){.roles{grid-template-columns:1fr 1fr}.providers{grid-template-columns:1fr}.policy,.custom-grid{grid-template-columns:1fr}.hero{grid-template-columns:1fr}.badge{justify-self:start}}@media(max-width:560px){main{width:min(100% - 18px,1120px);margin-top:22px}.roles{grid-template-columns:1fr}.panel{padding:18px}.inline{flex-direction:column}}
</style>
</head>
<body><main>
<section class="hero"><div><div class="eyebrow">Codex local team control</div><h1>Multi-Model Dev Team</h1><div class="lead">Sol остаётся основной моделью Codex и руководит проектом. Эта команда включается только по явному вызову плагина, после чего Sol делегирует отдельные задачи выбранным моделям.</div></div><div class="badge">Ключи остаются в Keychain</div></section>
<section class="panel"><div class="panel-head"><div><h2>Роли команды</h2><p>Эти назначения автоматически используются режимом Gameplay Developer.</p></div></div>
<div class="roles">
<div class="role architect" data-index="01"><h3>Архитектор</h3><p>Требования, архитектура, декомпозиция, решения и финальная приёмка.</p><label>Модель</label><select disabled><option>Sol (текущий Codex)</option></select></div>
<div class="role" data-index="02"><h3>Программист</h3><p>Основная реализация кода в сохраняемой сессии задачи.</p><label for="primary">Ответственный</label><select id="primary"></select></div>
<div class="role" data-index="03"><h3>Резерв</h3><p>Подменяет программиста при сбое или по решению архитектора.</p><label for="fallback">Ответственный</label><select id="fallback"></select></div>
<div class="role" data-index="04"><h3>Отладчик</h3><p>Ищет первопричину сложной ошибки на основе фактов и логов.</p><label for="debugger">Ответственный</label><select id="debugger"></select></div>
<div class="role" data-index="05"><h3>Ревьюер</h3><p>Независимо проверяет качество, сохранения и производительность.</p><label for="reviewer">Ответственный</label><select id="reviewer"></select></div>
</div>
<div class="policy"><div><label for="mode">Режим по умолчанию</label><select id="mode"><option value="fast">Быстрый</option><option value="balanced">Обычный</option><option value="safe">Надёжный</option></select></div><div><label for="threshold">Когда запускать ревью</label><select id="threshold"><option value="never">Только вручную</option><option value="high">Высокий риск</option><option value="medium">Средний и высокий риск</option><option value="always">После каждой задачи</option></select></div><label class="switch"><input id="autoFallback" type="checkbox"><span>Автоматически включать резерв при техническом сбое</span></label></div>
<div class="actions"><button onclick="saveRoles()">Сохранить роли</button><span class="status" id="roleStatus"></span></div>
<div class="note">Рекомендуемая схема: Sol — основная модель Codex и архитектор, MiMo — программист, Qwen — резерв, DeepSeek — отладчик и ревьюер. Внешние модели вызываются только через плагин и не заменяют Sol в обычном режиме.</div>
</section>
<section class="panel"><div class="panel-head"><div><h2>Ключи встроенных моделей</h2><p>Значения сохраняются только в macOS Keychain и никогда не возвращаются странице.</p></div></div><div class="providers" id="builtins"></div></section>
<section class="panel"><div class="panel-head"><div><h2>Своя модель</h2><p>Добавьте облачный Responses API, LM Studio или Ollama, затем назначьте модель на любую роль выше.</p></div></div>
<div class="custom-grid"><div><label for="customId">ID провайдера</label><input id="customId" placeholder="my-coder"></div><div><label for="customName">Название</label><input id="customName" placeholder="My Coder"></div><div><label for="customKind">Тип</label><select id="customKind"><option value="responses">OpenAI Responses-compatible</option><option value="lmstudio">LM Studio</option><option value="ollama">Ollama</option></select></div><div><label for="customModel">Модель</label><input id="customModel" placeholder="model-name"></div><div><label for="customUrl">Base URL</label><input id="customUrl" placeholder="https://api.example.com/v1"></div><div><label for="customKey">API key</label><input id="customKey" type="password" autocomplete="new-password" placeholder="Не нужен для локальной модели"></div></div>
<div class="actions"><button onclick="saveCustom()">Добавить или обновить</button><span class="status" id="customStatus"></span></div><div class="custom-list" id="customList"></div></section>
</main>
<script>
const TOKEN=new URLSearchParams(location.search).get('token');let state={};
async function api(path,body){const response=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Setup-Token':TOKEN},body:body?JSON.stringify(body):undefined});const data=await response.json();if(!response.ok)throw new Error(data.error||'Request failed');return data}
function option(value,label){const node=document.createElement('option');node.value=value;node.textContent=label;return node}
function fillRole(id,value,allowNone){const select=document.getElementById(id);select.innerHTML='';select.append(option('mimo','MiMo'));select.append(option('qwen','Qwen'));select.append(option('deepseek','DeepSeek'));for(const [pid,p] of Object.entries(state.custom||{}))select.append(option('custom:'+pid,(p.name||pid)+' · '+(p.model||'model')));if(allowNone)select.append(option('none','Не назначен'));select.value=value;if(!select.value)select.value=allowNone?'none':'mimo'}
function render(){fillRole('primary',state.workflow.primary_coder,false);fillRole('fallback',state.workflow.fallback_coder,true);fillRole('debugger',state.workflow.debugger,true);fillRole('reviewer',state.workflow.reviewer,true);document.getElementById('mode').value=state.workflow.default_mode;document.getElementById('threshold').value=state.workflow.review_threshold;document.getElementById('autoFallback').checked=!!state.workflow.auto_fallback;
const builtins=document.getElementById('builtins');builtins.innerHTML='';for(const [id,p] of Object.entries(state.builtin)){const card=document.createElement('div');card.className='provider';card.innerHTML='<h3>'+p.name+'</h3><span class="state '+(p.configured?'ready':'')+'">'+(p.configured?'НАСТРОЕНА':'НЕТ КЛЮЧА')+'</span><label>Новый API key</label><div class="inline"><input type="password" autocomplete="new-password" id="key-'+id+'" placeholder="Введите для замены"><button onclick="saveBuiltin(\''+id+'\')">Сохранить</button></div><div class="actions"><button class="danger" onclick="deleteBuiltin(\''+id+'\')">Удалить ключ</button></div>';builtins.append(card)}
const list=document.getElementById('customList');list.innerHTML='';for(const [id,p] of Object.entries(state.custom||{})){const row=document.createElement('div');row.className='custom-row';row.innerHTML='<div><strong>'+escapeHtml(p.name||id)+'</strong><span>'+escapeHtml(id)+' · '+escapeHtml(p.kind)+' · '+escapeHtml(p.model||'')+' · '+(p.configured?'готов':'нет ключа')+'</span></div><button class="danger" onclick="deleteCustom(\''+id+'\')">Удалить</button>';list.append(row)}}
function escapeHtml(v){return String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function refresh(){state=await api('/api/state');render()}
async function saveRoles(){try{await api('/api/roles',{primary_coder:primary.value,fallback_coder:fallback.value,debugger:debugger.value,reviewer:reviewer.value,default_mode:mode.value,review_threshold:threshold.value,auto_fallback:autoFallback.checked});roleStatus.textContent='Роли сохранены';await refresh()}catch(e){roleStatus.textContent=e.message}}
async function saveBuiltin(id){const input=document.getElementById('key-'+id);if(!input.value)return;await api('/api/builtin',{id,key:input.value});input.value='';await refresh()}
async function deleteBuiltin(id){await api('/api/builtin/delete',{id});await refresh()}
async function saveCustom(){try{await api('/api/custom',{id:customId.value,name:customName.value,kind:customKind.value,model:customModel.value,base_url:customUrl.value,key:customKey.value});customKey.value='';customStatus.textContent='Провайдер сохранён';await refresh()}catch(e){customStatus.textContent=e.message}}
async function deleteCustom(id){await api('/api/custom/delete',{id});await refresh()}
refresh().catch(e=>{document.body.innerHTML='<main><section class="panel"><h2>Ошибка</h2><p>'+escapeHtml(e.message)+'</p></section></main>'});
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    token = ""

    def log_message(self, *_):
        pass

    def authorized(self):
        if self.path.startswith("/?token="):
            query = urllib.parse.urlparse(self.path).query
            return urllib.parse.parse_qs(query).get("token", [""])[0] == self.token
        return self.headers.get("X-Setup-Token", "") == self.token

    def reply(self, status, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(data)

    def json_reply(self, status, value):
        self.reply(status, json.dumps(value, ensure_ascii=False))

    def body(self):
        length = min(int(self.headers.get("Content-Length", "0") or 0), 1024 * 1024)
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        if not self.authorized():
            self.json_reply(403, {"error": "Unauthorized"})
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            self.reply(200, HTML, "text/html; charset=utf-8")
            return
        if path == "/api/state":
            registry = load_json(REGISTRY, {"providers": {}}).get("providers", {})
            custom = {
                provider_id: {
                    "name": config.get("name", provider_id),
                    "kind": config.get("kind", "responses"),
                    "model": config.get("model", ""),
                    "base_url": config.get("base_url", ""),
                    "configured": not config.get("requires_key", True) or key_exists("codex-model-team-" + provider_id),
                }
                for provider_id, config in registry.items()
            }
            builtin = {
                provider_id: {"name": config["name"], "configured": key_exists(config["service"])}
                for provider_id, config in BUILTINS.items()
            }
            self.json_reply(200, {"builtin": builtin, "custom": custom, "workflow": workflow_state()})
            return
        self.json_reply(404, {"error": "Not found"})

    def do_POST(self):
        if not self.authorized():
            self.json_reply(403, {"error": "Unauthorized"})
            return
        try:
            data = self.body()
            if self.path == "/api/roles":
                allowed_roles = {"mimo", "qwen", "deepseek", "none"}
                registry = load_json(REGISTRY, {"providers": {}}).get("providers", {})
                allowed_roles.update("custom:" + provider_id for provider_id in registry)
                value = {
                    "primary_coder": str(data.get("primary_coder", "mimo")).lower(),
                    "fallback_coder": str(data.get("fallback_coder", "qwen")).lower(),
                    "debugger": str(data.get("debugger", "deepseek")).lower(),
                    "reviewer": str(data.get("reviewer", "deepseek")).lower(),
                    "default_mode": str(data.get("default_mode", "balanced")).lower(),
                    "review_threshold": str(data.get("review_threshold", "high")).lower(),
                    "auto_fallback": bool(data.get("auto_fallback", False)),
                }
                if value["primary_coder"] == "none" or any(value[key] not in allowed_roles for key in ("primary_coder", "fallback_coder", "debugger", "reviewer")):
                    raise ValueError("Invalid role assignment")
                if value["default_mode"] not in {"fast", "balanced", "safe"} or value["review_threshold"] not in {"never", "high", "medium", "always"}:
                    raise ValueError("Invalid workflow policy")
                save_json(WORKFLOW, value)
                self.json_reply(200, {"success": True})
                return
            if self.path == "/api/builtin":
                provider_id = str(data.get("id", "")).lower()
                key = str(data.get("key", "")).strip()
                if provider_id not in BUILTINS or not key:
                    raise ValueError("Provider and key are required")
                save_key(BUILTINS[provider_id]["service"], key)
                self.json_reply(200, {"success": True})
                return
            if self.path == "/api/builtin/delete":
                provider_id = str(data.get("id", "")).lower()
                if provider_id not in BUILTINS:
                    raise ValueError("Unknown provider")
                delete_key(BUILTINS[provider_id]["service"])
                self.json_reply(200, {"success": True})
                return
            if self.path == "/api/custom":
                provider_id = re.sub(r"[^a-z0-9-]", "-", str(data.get("id", "")).lower()).strip("-")
                name = str(data.get("name", "")).strip() or provider_id
                kind = str(data.get("kind", "responses")).lower()
                model = str(data.get("model", "")).strip()
                base_url = str(data.get("base_url", "")).strip()
                key = str(data.get("key", "")).strip()
                if not provider_id or len(provider_id) > 64 or not model or kind not in {"responses", "lmstudio", "ollama"}:
                    raise ValueError("ID, valid type, and model are required")
                if kind == "responses" and not re.match(r"^https?://", base_url):
                    raise ValueError("Responses provider requires an HTTP(S) Base URL")
                registry = load_json(REGISTRY, {"providers": {}})
                registry.setdefault("providers", {})[provider_id] = {
                    "name": name,
                    "kind": kind,
                    "model": model,
                    "base_url": base_url,
                    "requires_key": kind == "responses",
                }
                save_json(REGISTRY, registry)
                if key:
                    save_key("codex-model-team-" + provider_id, key)
                self.json_reply(200, {"success": True, "provider_id": provider_id})
                return
            if self.path == "/api/custom/delete":
                provider_id = str(data.get("id", "")).lower()
                registry = load_json(REGISTRY, {"providers": {}})
                registry.setdefault("providers", {}).pop(provider_id, None)
                save_json(REGISTRY, registry)
                delete_key("codex-model-team-" + provider_id)
                current = workflow_state()
                changed = False
                for role in ("primary_coder", "fallback_coder", "debugger", "reviewer"):
                    if current.get(role) == "custom:" + provider_id:
                        current[role] = DEFAULTS[role]
                        changed = True
                if changed:
                    save_json(WORKFLOW, current)
                self.json_reply(200, {"success": True})
                return
            self.json_reply(404, {"error": "Not found"})
        except (ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
            self.json_reply(400, {"error": str(exc)})
        except Exception as exc:
            self.json_reply(500, {"error": str(exc)})


def main():
    token = secrets.token_urlsafe(32)
    Handler.token = token
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    timer = threading.Timer(1800, server.shutdown)
    timer.daemon = True
    timer.start()
    url = f"http://127.0.0.1:{server.server_port}/?token={urllib.parse.quote(token)}"
    webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        timer.cancel()
        server.server_close()


if __name__ == "__main__":
    main()
