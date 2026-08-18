#!/usr/bin/env python3
"""Local stdio MCP server for built-in and user-defined coding models."""
import hashlib, json, os, re, signal, subprocess, sys, tempfile, time
from pathlib import Path

NAME, VERSION, LIMIT = "multi-model-dev-team", "0.2.0", 60000
LOCKS = Path(tempfile.gettempdir())/"codex-multi-model-dev-team"
REGISTRY = Path.home()/"Library"/"Application Support"/"MultiModelDevTeam"/"providers.json"
BUILTINS = {
 "mimo":{"profile":"mimo-coder","env":"MIMO_API_KEY","service":"codex-mimo-api-key"},
 "qwen":{"profile":"qwen-coder","env":"DASHSCOPE_API_KEY","service":"codex-qwen-api-key"},
 "deepseek":{"profile":"deepseek-debugger","env":"DEEPSEEK_API_KEY","service":"codex-deepseek-api-key"}}

COMMON={
 "project_path":{"type":"string","description":"Absolute local project path."},
 "task":{"type":"string","description":"A narrow implementation task."},
 "acceptance_criteria":{"type":"string","description":"Observable completion conditions."},
 "scope":{"type":"string","description":"Optional authorized files or subsystems."},
 "timeout_seconds":{"type":"integer","minimum":30,"maximum":1800,"default":900}}
def schema(desc,props,required): return {"description":desc,"inputSchema":{"type":"object","properties":props,"required":required,"additionalProperties":False}}
TOOLS=[
 {"name":"mimo_code",**schema("Primary coding worker: MiMo.",COMMON,["project_path","task","acceptance_criteria"])},
 {"name":"qwen_code",**schema("Reserve coding worker: Qwen.",COMMON,["project_path","task","acceptance_criteria"])},
 {"name":"deepseek_debug",**schema("DeepSeek root-cause debugger; read-only unless fix_allowed is true.",{
  "project_path":COMMON["project_path"],"problem":{"type":"string"},"evidence":{"type":"string"},"scope":COMMON["scope"],"fix_allowed":{"type":"boolean","default":False},"timeout_seconds":COMMON["timeout_seconds"]},["project_path","problem"])},
 {"name":"custom_model_code",**schema("Run a saved cloud or local coding model.",{"provider_id":{"type":"string"},**COMMON},["provider_id","project_path","task","acceptance_criteria"])},
 {"name":"open_model_team_setup",**schema("Open the secure local model and credential setup interface.",{},[])},
 {"name":"model_team_credentials_status",**schema("Show provider readiness without secrets.",{},[])},
 {"name":"model_team_status",**schema("Show the active worker for a project.",{"project_path":COMMON["project_path"]},["project_path"])}]

def send(x): sys.stdout.write(json.dumps(x,ensure_ascii=False)+"\n"); sys.stdout.flush()
def result(x,bad=False):
 r={"content":[{"type":"text","text":json.dumps(x,ensure_ascii=False,indent=2)}],"structuredContent":x}
 if bad:r["isError"]=True
 return r
def err(i,c,m): return {"jsonrpc":"2.0","id":i,"error":{"code":c,"message":m}}
def project(raw):
 p=Path(raw).expanduser().resolve()
 if not p.is_dir(): raise ValueError(f"Project does not exist: {p}")
 return p
def providers():
 try:
  data=json.loads(REGISTRY.read_text()); value=data.get("providers",{}); return value if isinstance(value,dict) else {}
 except (OSError,json.JSONDecodeError): return {}
def keychain(service):
 p=subprocess.run(["/usr/bin/security","find-generic-password","-a",os.environ.get("USER",""),"-s",service,"-w"],capture_output=True,text=True)
 return p.stdout.strip() if p.returncode==0 else ""
def builtin_key(worker):
 c=BUILTINS[worker]; value=os.environ.get(c["env"],"").strip() or keychain(c["service"])
 if not value and worker=="mimo": value=subprocess.run(["/bin/zsh","-lic",'print -rn -- "${MIMO_API_KEY-}"'],capture_output=True,text=True).stdout.strip()
 if not value: raise RuntimeError(f"{worker} key is missing. Open model team setup.")
 return c["env"],value
def codex():
 p=Path("/Applications/ChatGPT.app/Contents/Resources/codex")
 if p.is_file(): return str(p)
 value=subprocess.run(["/usr/bin/which","codex"],capture_output=True,text=True).stdout.strip()
 if not value: raise RuntimeError("Codex executable not found")
 return value
def lock_path(p): return LOCKS/(hashlib.sha256(str(p).encode()).hexdigest()[:24]+".lock")
def active_lock(p):
 f=lock_path(p)
 try:d=json.loads(f.read_text())
 except (OSError,json.JSONDecodeError):return None
 try:os.kill(int(d["pid"]),0); return d
 except ProcessLookupError:f.unlink(missing_ok=True); return None
 except (KeyError,ValueError):f.unlink(missing_ok=True); return None
 except PermissionError:return d
def acquire(p,worker):
 LOCKS.mkdir(parents=True,exist_ok=True); f=lock_path(p); active=active_lock(p)
 if active: raise RuntimeError(f"Project is already handled by {active.get('worker','another worker')}")
 try:fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 except FileExistsError:raise RuntimeError("Project worker lock is busy")
 with os.fdopen(fd,"w") as h:json.dump({"pid":os.getpid(),"worker":worker,"started_at":int(time.time())},h)
 return f
def task_prompt(a): return f'''You are an implementation worker managed by a coordinating Codex agent. Work only inside the project. Do not commit, push, merge, change branches, or perform unrelated refactors. Preserve existing changes. Report files changed, commands run, and unresolved risks.

Task:
{a['task']}

Acceptance criteria:
{a['acceptance_criteria']}

Authorized scope:
{a.get('scope') or 'Only files required for this task.'}'''
def debug_prompt(a): return f'''You are a root-cause debugger managed by Codex. Reproduce when practical and identify the smallest safe fix. Do not commit, push, merge, or change branches. {'You may edit only the authorized scope after identifying the cause.' if a.get('fix_allowed') else 'Do not modify files.'}

Problem:
{a['problem']}

Evidence:
{a.get('evidence') or 'None supplied.'}

Scope:
{a.get('scope') or 'Relevant files only.'}'''
def execute(cmd,env,p,worker,timeout):
 started=time.monotonic()
 try:
  done=subprocess.run(cmd,cwd=p,env=env,capture_output=True,text=True,timeout=timeout)
  out=(done.stdout+("\n"+done.stderr if done.stderr else "")).strip()
  if len(out)>LIMIT:out="[Earlier output truncated]\n"+out[-LIMIT:]
  return {"worker":worker,"success":done.returncode==0,"exit_code":done.returncode,"duration_seconds":round(time.monotonic()-started,2),"project_path":str(p),"output":out}
 except subprocess.TimeoutExpired as e:
  out=((e.stdout or "")+"\n"+(e.stderr or "")).strip()
  return {"worker":worker,"success":False,"timed_out":True,"duration_seconds":round(time.monotonic()-started,2),"project_path":str(p),"output":out[-LIMIT:]}
def run_builtin(worker,a):
 p=project(a["project_path"]); lock=acquire(p,worker); timeout=max(30,min(int(a.get("timeout_seconds",900)),1800))
 try:
  env=os.environ.copy(); name,value=builtin_key(worker); env[name]=value
  writable=worker!="deepseek" or bool(a.get("fix_allowed")); prompt=debug_prompt(a) if worker=="deepseek" else task_prompt(a)
  cmd=[codex(),"--profile",BUILTINS[worker]["profile"],"--ask-for-approval","never","exec","--cd",str(p),"--sandbox","workspace-write" if writable else "read-only",prompt]
  return execute(cmd,env,p,worker,timeout)
 finally:lock.unlink(missing_ok=True)
def q(value):return json.dumps(str(value),ensure_ascii=False)
def custom_command(pid,c,p,a):
 kind=c.get("kind","responses"); model=str(c.get("model","")).strip(); env=os.environ.copy(); cmd=[codex(),"--ask-for-approval","never"]
 if not model:raise RuntimeError(f"Provider {pid} has no model")
 if kind in ("ollama","lmstudio"):cmd += ["--oss","--local-provider",kind,"--model",model]
 else:
  url=str(c.get("base_url","")).strip()
  if not re.match(r"^https?://",url):raise RuntimeError(f"Provider {pid} has invalid Base URL")
  ident="model_team_"+re.sub(r"[^a-z0-9_]","_",pid); key=keychain("codex-model-team-"+pid)
  if c.get("requires_key",True) and not key:raise RuntimeError(f"Provider {pid} key is missing")
  if key:env["MODEL_TEAM_CUSTOM_API_KEY"]=key
  opts=[f"model={q(model)}",f"model_provider={q(ident)}",f"model_providers.{ident}.name={q(c.get('name',pid))}",f"model_providers.{ident}.base_url={q(url)}",f"model_providers.{ident}.wire_api=\"responses\"","model_supports_reasoning_summaries=false","web_search=\"disabled\""]
  if key:opts.append(f"model_providers.{ident}.env_key=\"MODEL_TEAM_CUSTOM_API_KEY\"")
  if int(c.get("context_window",0) or 0)>0:opts.append(f"model_context_window={int(c['context_window'])}")
  for opt in opts:cmd += ["--config",opt]
 cmd += ["exec","--cd",str(p),"--sandbox","workspace-write",task_prompt(a)]; return cmd,env
def run_custom(a):
 pid=str(a["provider_id"]).lower().strip(); c=providers().get(pid)
 if not c:raise RuntimeError(f"Unknown provider {pid}. Open setup to add it.")
 p=project(a["project_path"]); lock=acquire(p,"custom:"+pid); timeout=max(30,min(int(a.get("timeout_seconds",900)),1800))
 try:
  cmd,env=custom_command(pid,c,p,a); return execute(cmd,env,p,"custom:"+pid,timeout)
 finally:lock.unlink(missing_ok=True)
def status():
 built={}
 for w,c in BUILTINS.items():
  ok=bool(os.environ.get(c["env"],"").strip() or keychain(c["service"]))
  if w=="mimo" and not ok:ok=subprocess.run(["/bin/zsh","-lic",'test -n "${MIMO_API_KEY-}"']).returncode==0
  built[w]={"configured":ok}
 custom={i:{"name":c.get("name",i),"kind":c.get("kind","responses"),"model":c.get("model",""),"ready":not c.get("requires_key",True) or bool(keychain("codex-model-team-"+i))} for i,c in providers().items()}
 return {"builtin":built,"custom":custom}
def call(name,a):
 if name=="open_model_team_setup":
  helper=Path(__file__).with_name("setup.py"); subprocess.Popen([sys.executable,str(helper)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
  return result({"success":True,"message":"Setup interface opened in the browser."})
 if name=="model_team_credentials_status":return result(status())
 if name=="model_team_status":
  p=project(a["project_path"]); active=active_lock(p); return result({"project_path":str(p),"busy":active is not None,"worker":active.get("worker") if active else None})
 if name=="custom_model_code":out=run_custom(a)
 else:
  worker={"mimo_code":"mimo","qwen_code":"qwen","deepseek_debug":"deepseek"}.get(name)
  if not worker:raise ValueError("Unknown tool: "+name)
  out=run_builtin(worker,a)
 return result(out,not out.get("success",False))
def handle(req):
 method,i=req.get("method"),req.get("id")
 if i is None:return None
 if method=="initialize":return {"jsonrpc":"2.0","id":i,"result":{"protocolVersion":"2025-06-18","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":NAME,"version":VERSION},"instructions":"MiMo primary, Qwen fallback, DeepSeek debugger. Custom models are user-selected. Never expose credentials or run two writers on one project."}}
 if method=="ping":return {"jsonrpc":"2.0","id":i,"result":{}}
 if method=="tools/list":return {"jsonrpc":"2.0","id":i,"result":{"tools":TOOLS}}
 if method=="tools/call":
  p=req.get("params") or {}
  try:return {"jsonrpc":"2.0","id":i,"result":call(p.get("name",""),p.get("arguments") or {})}
  except (ValueError,RuntimeError,OSError) as e:return {"jsonrpc":"2.0","id":i,"result":result({"success":False,"error":str(e)},True)}
  except Exception as e:return err(i,-32603,"Internal error: "+str(e))
 return err(i,-32601,"Method not found: "+str(method))
def main():
 signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
 for line in sys.stdin:
  if not line.strip():continue
  try:
   response=handle(json.loads(line))
   if response:send(response)
  except json.JSONDecodeError as e:send(err(None,-32700,"Parse error: "+str(e)))
if __name__=="__main__":main()
