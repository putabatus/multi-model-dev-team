#!/usr/bin/env python3
"""Local stdio MCP server for a persistent multi-model gameplay development team."""

import hashlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAME, VERSION, LIMIT = "multi-model-dev-team", "0.3.0", 60000
ROOT = Path.home() / "Library" / "Application Support" / "MultiModelDevTeam"
LOCKS = Path(tempfile.gettempdir()) / "codex-multi-model-dev-team"
REGISTRY = ROOT / "providers.json"
WORKFLOW = ROOT / "workflow.json"
TASKS = ROOT / "gameplay-tasks"
BUILTINS = {
    "mimo": {"profile": "mimo-coder", "env": "MIMO_API_KEY", "service": "codex-mimo-api-key"},
    "qwen": {"profile": "qwen-coder", "env": "DASHSCOPE_API_KEY", "service": "codex-qwen-api-key"},
    "deepseek": {"profile": "deepseek-debugger", "env": "DEEPSEEK_API_KEY", "service": "codex-deepseek-api-key"},
}
WORKFLOW_DEFAULTS = {
    "primary_coder": "mimo",
    "fallback_coder": "qwen",
    "debugger": "deepseek",
    "reviewer": "deepseek",
    "default_mode": "balanced",
    "review_threshold": "high",
    "auto_fallback": False,
}

COMMON = {
    "project_path": {"type": "string", "description": "Absolute local project path."},
    "task": {"type": "string", "description": "A narrow implementation task."},
    "acceptance_criteria": {"type": "string", "description": "Observable completion conditions."},
    "scope": {"type": "string", "description": "Authorized files or subsystems."},
    "timeout_seconds": {"type": "integer", "minimum": 30, "maximum": 1800, "default": 900},
}


def schema(description, properties, required):
    return {
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


TOOLS = [
    {"name": "mimo_code", **schema("Primary coding worker: MiMo.", COMMON, ["project_path", "task", "acceptance_criteria"])},
    {"name": "qwen_code", **schema("Reserve coding worker: Qwen.", COMMON, ["project_path", "task", "acceptance_criteria"])},
    {
        "name": "deepseek_debug",
        **schema(
            "DeepSeek root-cause debugger; read-only unless fix_allowed is true.",
            {
                "project_path": COMMON["project_path"],
                "problem": {"type": "string"},
                "evidence": {"type": "string"},
                "scope": COMMON["scope"],
                "fix_allowed": {"type": "boolean", "default": False},
                "timeout_seconds": COMMON["timeout_seconds"],
            },
            ["project_path", "problem"],
        ),
    },
    {
        "name": "custom_model_code",
        **schema(
            "Run a saved cloud or local coding model.",
            {"provider_id": {"type": "string"}, **COMMON},
            ["provider_id", "project_path", "task", "acceptance_criteria"],
        ),
    },
    {
        "name": "start_gameplay_task",
        **schema(
            "Create a persistent Godot Mono/C# gameplay task and delegate implementation to MiMo or Qwen.",
            {
                "project_path": COMMON["project_path"],
                "title": {"type": "string", "description": "Short task title."},
                "task": COMMON["task"],
                "acceptance_criteria": COMMON["acceptance_criteria"],
                "scope": COMMON["scope"],
                "constraints": {"type": "string", "description": "Architecture, save, performance, and no-go constraints."},
                "verification": {"type": "string", "description": "Build, test, or manual verification requested for the worker."},
                "task_type": {
                    "type": "string",
                    "enum": ["feature", "bugfix", "system", "refactor", "performance", "save-migration", "ui"],
                    "default": "feature",
                },
                "mode": {"type": "string", "enum": ["fast", "balanced", "safe"], "default": "balanced"},
                "risk": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"},
                "worker": {"type": "string", "enum": ["configured", "mimo", "qwen"], "default": "configured"},
                "timeout_seconds": COMMON["timeout_seconds"],
            },
            ["project_path", "task", "acceptance_criteria"],
        ),
    },
    {
        "name": "continue_gameplay_task",
        **schema(
            "Resume the implementation session for a gameplay task with confirmed findings or follow-up instructions.",
            {
                "task_id": {"type": "string"},
                "instructions": {"type": "string"},
                "worker": {"type": "string", "enum": ["configured", "mimo", "qwen"], "description": "Optional worker switch; starts a clean session."},
                "timeout_seconds": COMMON["timeout_seconds"],
            },
            ["task_id", "instructions"],
        ),
    },
    {
        "name": "review_gameplay_task",
        **schema(
            "Run a read-only DeepSeek review of a persistent gameplay task.",
            {
                "task_id": {"type": "string"},
                "review_type": {
                    "type": "string",
                    "enum": ["quality", "debug", "save-compatibility", "performance"],
                    "default": "quality",
                },
                "focus": {"type": "string", "description": "Optional review focus or known evidence."},
                "timeout_seconds": COMMON["timeout_seconds"],
            },
            ["task_id"],
        ),
    },
    {"name": "get_gameplay_task", **schema("Get the durable state and reports for a gameplay task.", {"task_id": {"type": "string"}}, ["task_id"])},
    {"name": "list_gameplay_tasks", **schema("List durable gameplay tasks, optionally filtered by project.", {"project_path": COMMON["project_path"]}, [])},
    {
        "name": "complete_gameplay_task",
        **schema(
            "Record the architect's final gameplay task decision.",
            {
                "task_id": {"type": "string"},
                "verdict": {"type": "string", "enum": ["completed", "completed-with-risks", "paused", "failed", "cancelled"]},
                "summary": {"type": "string"},
                "known_risks": {"type": "string"},
            },
            ["task_id", "verdict", "summary"],
        ),
    },
    {"name": "open_model_team_setup", **schema("Open the secure local model and credential setup interface.", {}, [])},
    {"name": "model_team_credentials_status", **schema("Show provider readiness without secrets.", {}, [])},
    {"name": "model_team_roles", **schema("Show the configured architect, coder, fallback, debugger, reviewer, and workflow policy.", {}, [])},
    {"name": "model_team_status", **schema("Show the active worker for a project.", {"project_path": COMMON["project_path"]}, ["project_path"])},
]


def send(value):
    sys.stdout.write(json.dumps(value, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def result(value, bad=False):
    response = {
        "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, indent=2)}],
        "structuredContent": value,
    }
    if bad:
        response["isError"] = True
    return response


def err(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def project(raw):
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"Project does not exist: {path}")
    return path


def providers():
    try:
        data = json.loads(REGISTRY.read_text())
        value = data.get("providers", {})
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def workflow():
    value = dict(WORKFLOW_DEFAULTS)
    try:
        saved = json.loads(WORKFLOW.read_text())
        if isinstance(saved, dict):
            value.update({key: saved[key] for key in WORKFLOW_DEFAULTS if key in saved})
    except (OSError, json.JSONDecodeError):
        pass
    return value


def configured_role(name):
    value = str(workflow().get(name, WORKFLOW_DEFAULTS[name])).strip().lower()
    if value in BUILTINS or value == "none" or value.startswith("custom:"):
        return value
    return WORKFLOW_DEFAULTS[name]


def keychain(service):
    process = subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-a", os.environ.get("USER", ""), "-s", service, "-w"],
        capture_output=True,
        text=True,
    )
    return process.stdout.strip() if process.returncode == 0 else ""


def builtin_key(worker):
    config = BUILTINS[worker]
    value = os.environ.get(config["env"], "").strip() or keychain(config["service"])
    if not value and worker == "mimo":
        value = subprocess.run(
            ["/bin/zsh", "-lic", 'print -rn -- "${MIMO_API_KEY-}"'], capture_output=True, text=True
        ).stdout.strip()
    if not value:
        raise RuntimeError(f"{worker} key is missing. Open model team setup.")
    return config["env"], value


def codex():
    bundled = Path("/Applications/ChatGPT.app/Contents/Resources/codex")
    if bundled.is_file():
        return str(bundled)
    value = subprocess.run(["/usr/bin/which", "codex"], capture_output=True, text=True).stdout.strip()
    if not value:
        raise RuntimeError("Codex executable not found")
    return value


def lock_path(path):
    return LOCKS / (hashlib.sha256(str(path).encode()).hexdigest()[:24] + ".lock")


def active_lock(path):
    file = lock_path(path)
    try:
        data = json.loads(file.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    try:
        os.kill(int(data["pid"]), 0)
        return data
    except ProcessLookupError:
        file.unlink(missing_ok=True)
        return None
    except (KeyError, ValueError):
        file.unlink(missing_ok=True)
        return None
    except PermissionError:
        return data


def acquire(path, worker):
    LOCKS.mkdir(parents=True, exist_ok=True)
    file = lock_path(path)
    active = active_lock(path)
    if active:
        raise RuntimeError(f"Project is already handled by {active.get('worker', 'another worker')}")
    try:
        descriptor = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise RuntimeError("Project worker lock is busy") from exc
    with os.fdopen(descriptor, "w") as handle:
        json.dump({"pid": os.getpid(), "worker": worker, "started_at": int(time.time())}, handle)
    return file


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    os.chmod(temporary, 0o600)
    temporary.replace(path)


def task_file(task_id):
    if not re.fullmatch(r"game-[0-9]{8}-[0-9]{6}-[a-z0-9]{6}", task_id):
        raise ValueError("Invalid gameplay task ID")
    return TASKS / f"{task_id}.json"


def save_task(task):
    task["updated_at"] = int(time.time())
    atomic_json(task_file(task["task_id"]), task)


def load_task(task_id):
    try:
        value = json.loads(task_file(task_id).read_text())
    except FileNotFoundError as exc:
        raise ValueError(f"Unknown gameplay task: {task_id}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Gameplay task is damaged: {task_id}") from exc
    return value


def new_task_id():
    return time.strftime("game-%Y%m%d-%H%M%S-") + secrets.token_hex(3)


def trim(value, limit=20000):
    text = str(value or "")
    return text if len(text) <= limit else "[Earlier content truncated]\n" + text[-limit:]


def task_prompt(arguments, gameplay=False):
    base = f"""You are an implementation worker managed by a coordinating Codex architect. Work only inside the project. You are the only implementation worker for this task. Do not invoke other models, subagents, or the Multi-Model Dev Team tools. Do not commit, push, merge, change branches, publish, or perform unrelated refactors. Preserve existing user changes. Stay inside the authorized scope. If the task requires a broader architectural change, stop and report it instead of improvising.

Task:
{arguments['task']}

Acceptance criteria:
{arguments['acceptance_criteria']}

Authorized scope:
{arguments.get('scope') or 'Only files required for this task.'}"""
    if gameplay:
        base += f"""

Architecture and no-go constraints:
{arguments.get('constraints') or 'Preserve the existing project architecture and public behavior outside the task.'}

Verification requested:
{arguments.get('verification') or 'Run only checks that are available and directly relevant; report anything not run.'}

Godot Mono/C# guardrails:
- Keep authoritative gameplay state separate from presentation and UI.
- Do not make simulation behavior depend on rendering frame rate.
- Respect Godot Node lifecycle and unsubscribe managed events when their owner exits the tree.
- Use Godot APIs on the main thread unless the project already has a safe boundary.
- Preserve resource UIDs and make minimal edits to .tscn and .tres files.
- Treat save formats, stable IDs, simulation ticks, and hot loops as high-risk boundaries.
- Do not claim completion without reporting changed files, commands, test results, and unresolved risks.

Return a concise worker report with Summary, Changed files, Decisions, Verification, Known risks, and Follow-up."""
    return base


def debug_prompt(arguments):
    return f"""You are a root-cause debugger managed by Codex. Reproduce when practical and identify the smallest safe fix. Do not invoke other models or Model Team tools. Do not commit, push, merge, publish, or change branches. {'You may edit only the authorized scope after identifying the cause.' if arguments.get('fix_allowed') else 'Do not modify files.'}

Problem:
{arguments['problem']}

Evidence:
{arguments.get('evidence') or 'None supplied.'}

Scope:
{arguments.get('scope') or 'Relevant files only.'}"""


def review_prompt(task, review_type, focus):
    specialized = {
        "quality": "Find concrete correctness defects, regressions, lifecycle mistakes, missing error handling, and test gaps.",
        "debug": "Identify the root cause from reproducible evidence. Separate facts, hypotheses, and confirmed causes.",
        "save-compatibility": "Check schema versioning, defaults, stable IDs, migrations, partial data, and restoration of in-progress simulation state.",
        "performance": "Check hot paths, per-frame allocations, global scans, LINQ in loops, signal volume, and frame-rate coupling. Require evidence for optimization claims.",
    }[review_type]
    latest = task.get("worker_runs", [])[-1].get("output", "") if task.get("worker_runs") else "No worker report recorded."
    return f"""You are an independent read-only gameplay code reviewer managed by a Codex architect. Do not edit files, invoke other models, or call Model Team tools. Inspect the current project and relevant diff. Review only the supplied task scope. Do not block on style preferences. Every finding must include severity, file/location, evidence, expected behavior, actual risk, suggested correction, and confidence.

Review type: {review_type}
Review objective: {specialized}

Task:
{task['task']}

Acceptance criteria:
{task['acceptance_criteria']}

Authorized scope:
{task.get('scope') or 'Files required by the task.'}

Architecture constraints:
{task.get('constraints') or 'Preserve existing architecture.'}

Latest worker report:
{trim(latest, 12000)}

Additional focus:
{focus or 'None.'}

Return Verdict (PASS, PASS_WITH_NOTES, or FIX_REQUIRED), then concrete Blocking, Important, Minor, and Question findings. State explicitly when no actionable findings exist."""


def extract_session_id(output):
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "thread.started":
            value = event.get("thread_id") or event.get("threadId")
            if value:
                return str(value)
            thread = event.get("thread")
            if isinstance(thread, dict) and thread.get("id"):
                return str(thread["id"])
    return None


def expired_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return str(value)


def execute_agent(worker, prompt, path, timeout, writable=True, session_id=None):
    started = time.monotonic()
    environment = os.environ.copy()
    name, value = builtin_key(worker)
    environment[name] = value
    descriptor, output_name = tempfile.mkstemp(prefix="model-team-final-", suffix=".txt")
    os.close(descriptor)
    output_path = Path(output_name)
    prefix = [codex(), "--profile", BUILTINS[worker]["profile"], "--ask-for-approval", "never", "exec"]
    if session_id:
        command = prefix + ["resume", "--json", "-o", str(output_path), session_id, prompt]
    else:
        command = prefix + ["--json", "-o", str(output_path), "--cd", str(path), "--sandbox", "workspace-write" if writable else "read-only", prompt]
    try:
        completed = subprocess.run(command, cwd=path, env=environment, capture_output=True, text=True, timeout=timeout)
        stream = completed.stdout + ("\n" + completed.stderr if completed.stderr else "")
        final = output_path.read_text(errors="replace").strip() if output_path.exists() else ""
        discovered = session_id or extract_session_id(completed.stdout)
        return {
            "worker": worker,
            "success": completed.returncode == 0,
            "exit_code": completed.returncode,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "session_id": discovered,
            "output": trim(final or stream, LIMIT),
        }
    except subprocess.TimeoutExpired as exc:
        stream = expired_text(exc.stdout) + "\n" + expired_text(exc.stderr)
        return {
            "worker": worker,
            "success": False,
            "timed_out": True,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "session_id": session_id or extract_session_id(stream),
            "output": trim(stream, LIMIT),
        }
    finally:
        output_path.unlink(missing_ok=True)


def run_builtin_prompt(worker, path, prompt, timeout, writable=True, session_id=None):
    lock = acquire(path, worker)
    try:
        return execute_agent(worker, prompt, path, timeout, writable, session_id)
    finally:
        lock.unlink(missing_ok=True)


def run_builtin(worker, arguments):
    path = project(arguments["project_path"])
    timeout = max(30, min(int(arguments.get("timeout_seconds", 900)), 1800))
    writable = worker != "deepseek" or bool(arguments.get("fix_allowed"))
    prompt = debug_prompt(arguments) if worker == "deepseek" else task_prompt(arguments)
    return run_builtin_prompt(worker, path, prompt, timeout, writable)


def quoted(value):
    return json.dumps(str(value), ensure_ascii=False)


def custom_prefix(provider_id, config):
    kind = config.get("kind", "responses")
    model = str(config.get("model", "")).strip()
    environment = os.environ.copy()
    command = [codex(), "--ask-for-approval", "never"]
    if not model:
        raise RuntimeError(f"Provider {provider_id} has no model")
    if kind in ("ollama", "lmstudio"):
        command += ["--oss", "--local-provider", kind, "--model", model]
    else:
        url = str(config.get("base_url", "")).strip()
        if not re.match(r"^https?://", url):
            raise RuntimeError(f"Provider {provider_id} has invalid Base URL")
        identifier = "model_team_" + re.sub(r"[^a-z0-9_]", "_", provider_id)
        key = keychain("codex-model-team-" + provider_id)
        if config.get("requires_key", True) and not key:
            raise RuntimeError(f"Provider {provider_id} key is missing")
        if key:
            environment["MODEL_TEAM_CUSTOM_API_KEY"] = key
        options = [
            f"model={quoted(model)}",
            f"model_provider={quoted(identifier)}",
            f"model_providers.{identifier}.name={quoted(config.get('name', provider_id))}",
            f"model_providers.{identifier}.base_url={quoted(url)}",
            f'model_providers.{identifier}.wire_api="responses"',
            "model_supports_reasoning_summaries=false",
            'web_search="disabled"',
        ]
        if key:
            options.append(f'model_providers.{identifier}.env_key="MODEL_TEAM_CUSTOM_API_KEY"')
        if int(config.get("context_window", 0) or 0) > 0:
            options.append(f"model_context_window={int(config['context_window'])}")
        for option in options:
            command += ["--config", option]
    return command, environment


def custom_command(provider_id, config, path, arguments):
    command, environment = custom_prefix(provider_id, config)
    command += ["exec", "--cd", str(path), "--sandbox", "workspace-write", task_prompt(arguments)]
    return command, environment


def execute_custom_agent(provider_id, prompt, path, timeout, writable=True, session_id=None):
    config = providers().get(provider_id)
    if not config:
        raise RuntimeError(f"Unknown configured provider: {provider_id}")
    started = time.monotonic()
    command, environment = custom_prefix(provider_id, config)
    descriptor, output_name = tempfile.mkstemp(prefix="model-team-final-", suffix=".txt")
    os.close(descriptor)
    output_path = Path(output_name)
    command += ["exec"]
    if session_id:
        command += ["resume", "--json", "-o", str(output_path), session_id, prompt]
    else:
        command += ["--json", "-o", str(output_path), "--cd", str(path), "--sandbox", "workspace-write" if writable else "read-only", prompt]
    try:
        completed = subprocess.run(command, cwd=path, env=environment, capture_output=True, text=True, timeout=timeout)
        stream = completed.stdout + ("\n" + completed.stderr if completed.stderr else "")
        final = output_path.read_text(errors="replace").strip() if output_path.exists() else ""
        return {
            "worker": "custom:" + provider_id,
            "success": completed.returncode == 0,
            "exit_code": completed.returncode,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "session_id": session_id or extract_session_id(completed.stdout),
            "output": trim(final or stream, LIMIT),
        }
    except subprocess.TimeoutExpired as exc:
        stream = expired_text(exc.stdout) + "\n" + expired_text(exc.stderr)
        return {
            "worker": "custom:" + provider_id,
            "success": False,
            "timed_out": True,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "session_id": session_id or extract_session_id(stream),
            "output": trim(stream, LIMIT),
        }
    finally:
        output_path.unlink(missing_ok=True)


def run_role_prompt(role_value, path, prompt, timeout, writable=True, session_id=None):
    if role_value == "none":
        raise RuntimeError("This team role is disabled in Model Team settings")
    lock = acquire(path, role_value)
    try:
        if role_value.startswith("custom:"):
            return execute_custom_agent(role_value.split(":", 1)[1], prompt, path, timeout, writable, session_id)
        if role_value not in BUILTINS:
            raise RuntimeError(f"Unsupported team role provider: {role_value}")
        return execute_agent(role_value, prompt, path, timeout, writable, session_id)
    finally:
        lock.unlink(missing_ok=True)


def execute_plain(command, environment, path, worker, timeout):
    started = time.monotonic()
    try:
        completed = subprocess.run(command, cwd=path, env=environment, capture_output=True, text=True, timeout=timeout)
        output = (completed.stdout + ("\n" + completed.stderr if completed.stderr else "")).strip()
        return {
            "worker": worker,
            "success": completed.returncode == 0,
            "exit_code": completed.returncode,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "output": trim(output, LIMIT),
        }
    except subprocess.TimeoutExpired as exc:
        output = expired_text(exc.stdout) + "\n" + expired_text(exc.stderr)
        return {
            "worker": worker,
            "success": False,
            "timed_out": True,
            "duration_seconds": round(time.monotonic() - started, 2),
            "project_path": str(path),
            "output": trim(output, LIMIT),
        }


def run_custom(arguments):
    provider_id = str(arguments["provider_id"]).lower().strip()
    config = providers().get(provider_id)
    if not config:
        raise RuntimeError(f"Unknown provider {provider_id}. Open setup to add it.")
    path = project(arguments["project_path"])
    lock = acquire(path, "custom:" + provider_id)
    timeout = max(30, min(int(arguments.get("timeout_seconds", 900)), 1800))
    try:
        command, environment = custom_command(provider_id, config, path, arguments)
        return execute_plain(command, environment, path, "custom:" + provider_id, timeout)
    finally:
        lock.unlink(missing_ok=True)


def start_gameplay_task(arguments):
    path = project(arguments["project_path"])
    requested_worker = arguments.get("worker", "configured")
    worker = configured_role("primary_coder") if requested_worker == "configured" else requested_worker
    if worker == "none":
        raise RuntimeError("Primary coder is disabled in Model Team settings")
    timeout = max(30, min(int(arguments.get("timeout_seconds", 900)), 1800))
    task = {
        "task_id": new_task_id(),
        "title": arguments.get("title") or trim(arguments["task"], 100),
        "project_path": str(path),
        "task": arguments["task"],
        "acceptance_criteria": arguments["acceptance_criteria"],
        "scope": arguments.get("scope", ""),
        "constraints": arguments.get("constraints", ""),
        "verification": arguments.get("verification", ""),
        "task_type": arguments.get("task_type", "feature"),
        "mode": arguments.get("mode") or workflow().get("default_mode", "balanced"),
        "risk": arguments.get("risk", "medium"),
        "worker": worker,
        "state": "READY",
        "created_at": int(time.time()),
        "updated_at": int(time.time()),
        "sessions": {"worker": None, "reviews": {}},
        "worker_runs": [],
        "reviews": [],
        "architect_decisions": [],
    }
    save_task(task)
    task["state"] = "IMPLEMENTING"
    save_task(task)
    output = run_role_prompt(worker, path, task_prompt(task, gameplay=True), timeout, writable=True)
    task["sessions"]["worker"] = output.get("session_id")
    task["worker_runs"].append({**output, "output": trim(output.get("output"))})

    policy = workflow()
    fallback = configured_role("fallback_coder")
    if not output.get("success") and policy.get("auto_fallback") and fallback not in ("none", worker):
        task["architect_decisions"].append({
            "at": now(),
            "decision": f"Primary worker {worker} failed technically; automatically continued with fallback worker {fallback}.",
        })
        fallback_prompt = f"""You are the fallback implementation worker for a Godot Mono/C# gameplay task.

The primary worker ({worker}) failed before completing the task. Inspect the current project state and preserve any correct partial changes. Finish the original task without blindly duplicating work.

Original task packet:
{task_prompt(task, gameplay=True)}

Primary worker result:
{trim(output.get('output'))}
"""
        output = run_role_prompt(fallback, path, fallback_prompt, timeout, writable=True)
        task["worker"] = fallback
        task["sessions"]["worker"] = output.get("session_id")
        task["worker_runs"].append({**output, "output": trim(output.get("output"))})

    task["state"] = "IMPLEMENTED" if output.get("success") else "FAILED"
    save_task(task)
    return {"success": output.get("success", False), "task": task, "latest_result": output}


def continue_gameplay_task(arguments):
    task = load_task(arguments["task_id"])
    if task.get("state") in ("COMPLETED", "CANCELLED"):
        raise RuntimeError(f"Task is already {task['state'].lower()}")
    path = project(task["project_path"])
    timeout = max(30, min(int(arguments.get("timeout_seconds", 900)), 1800))
    requested_worker = arguments.get("worker")
    worker = configured_role("primary_coder") if requested_worker == "configured" else (requested_worker or task.get("worker", configured_role("primary_coder")))
    session_id = task.get("sessions", {}).get("worker") if worker == task.get("worker") else None
    prompt = f"""Continue the same bounded gameplay implementation task. Do not invoke subagents or Model Team tools. Do not commit, push, merge, publish, change branches, or expand scope. Apply only confirmed instructions, then report changed files, verification, and remaining risks.

Original task:
{task['task']}

Acceptance criteria:
{task['acceptance_criteria']}

Confirmed follow-up instructions:
{arguments['instructions']}"""
    task["state"] = "FIXING"
    save_task(task)
    output = run_role_prompt(worker, path, prompt, timeout, writable=True, session_id=session_id)
    if worker != task.get("worker"):
        task["architect_decisions"].append({"at": int(time.time()), "decision": f"Worker switched from {task.get('worker')} to {worker}."})
        task["worker"] = worker
    task["sessions"]["worker"] = output.get("session_id")
    task["worker_runs"].append({**output, "output": trim(output.get("output"))})
    task["state"] = "IMPLEMENTED" if output.get("success") else "FAILED"
    save_task(task)
    return {"success": output.get("success", False), "task": task, "latest_result": output}


def review_gameplay_task(arguments):
    task = load_task(arguments["task_id"])
    path = project(task["project_path"])
    review_type = arguments.get("review_type", "quality")
    reviewer = configured_role("debugger" if review_type == "debug" else "reviewer")
    if reviewer == "none":
        raise RuntimeError("The selected review role is disabled in Model Team settings")
    timeout = max(30, min(int(arguments.get("timeout_seconds", 900)), 1800))
    review_sessions = task.setdefault("sessions", {}).setdefault("reviews", {})
    session_key = review_type + ":" + reviewer
    session_id = review_sessions.get(session_key)
    task["state"] = "QUALITY_REVIEW"
    save_task(task)
    output = run_role_prompt(
        reviewer,
        path,
        review_prompt(task, review_type, arguments.get("focus", "")),
        timeout,
        writable=False,
        session_id=session_id,
    )
    review_sessions[session_key] = output.get("session_id")
    task["reviews"].append({
        "review_type": review_type,
        "reviewer": reviewer,
        "at": int(time.time()),
        "success": output.get("success", False),
        "session_id": output.get("session_id"),
        "output": trim(output.get("output")),
    })
    task["state"] = "REVIEWED" if output.get("success") else "REVIEW_FAILED"
    save_task(task)
    return {"success": output.get("success", False), "task": task, "latest_review": output}


def list_gameplay_tasks(arguments):
    requested = str(project(arguments["project_path"])) if arguments.get("project_path") else None
    items = []
    if TASKS.is_dir():
        for file in sorted(TASKS.glob("game-*.json"), reverse=True):
            try:
                task = json.loads(file.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            if requested and task.get("project_path") != requested:
                continue
            items.append({key: task.get(key) for key in ("task_id", "title", "project_path", "task_type", "mode", "risk", "worker", "state", "created_at", "updated_at")})
    return {"success": True, "tasks": items[:100]}


def complete_gameplay_task(arguments):
    task = load_task(arguments["task_id"])
    verdict = arguments["verdict"]
    state = {
        "completed": "COMPLETED",
        "completed-with-risks": "COMPLETED",
        "paused": "PAUSED",
        "failed": "FAILED",
        "cancelled": "CANCELLED",
    }[verdict]
    task["architect_decisions"].append({
        "at": int(time.time()),
        "verdict": verdict,
        "summary": arguments["summary"],
        "known_risks": arguments.get("known_risks", ""),
    })
    task["state"] = state
    save_task(task)
    return {"success": True, "task": task}


def credential_status():
    builtins = {}
    for worker, config in BUILTINS.items():
        ready = bool(os.environ.get(config["env"], "").strip() or keychain(config["service"]))
        if worker == "mimo" and not ready:
            ready = subprocess.run(["/bin/zsh", "-lic", 'test -n "${MIMO_API_KEY-}"']).returncode == 0
        builtins[worker] = {"configured": ready}
    custom = {
        provider_id: {
            "name": config.get("name", provider_id),
            "kind": config.get("kind", "responses"),
            "model": config.get("model", ""),
            "ready": not config.get("requires_key", True) or bool(keychain("codex-model-team-" + provider_id)),
        }
        for provider_id, config in providers().items()
    }
    return {"builtin": builtins, "custom": custom, "roles": {"architect": "sol", **workflow()}}


def call(name, arguments):
    if name == "open_model_team_setup":
        helper = Path(__file__).with_name("setup.py")
        subprocess.Popen([sys.executable, str(helper)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return result({"success": True, "message": "Setup interface opened in the browser."})
    if name == "model_team_credentials_status":
        return result(credential_status())
    if name == "model_team_roles":
        return result({"success": True, "roles": {"architect": "sol", **workflow()}})
    if name == "model_team_status":
        path = project(arguments["project_path"])
        active = active_lock(path)
        return result({"project_path": str(path), "busy": active is not None, "worker": active.get("worker") if active else None})
    if name == "start_gameplay_task":
        output = start_gameplay_task(arguments)
    elif name == "continue_gameplay_task":
        output = continue_gameplay_task(arguments)
    elif name == "review_gameplay_task":
        output = review_gameplay_task(arguments)
    elif name == "get_gameplay_task":
        output = {"success": True, "task": load_task(arguments["task_id"])}
    elif name == "list_gameplay_tasks":
        output = list_gameplay_tasks(arguments)
    elif name == "complete_gameplay_task":
        output = complete_gameplay_task(arguments)
    elif name == "custom_model_code":
        output = run_custom(arguments)
    else:
        worker = {"mimo_code": "mimo", "qwen_code": "qwen", "deepseek_debug": "deepseek"}.get(name)
        if not worker:
            raise ValueError("Unknown tool: " + name)
        output = run_builtin(worker, arguments)
    return result(output, not output.get("success", False))


def handle(request):
    method, request_id = request.get("method"), request.get("id")
    if request_id is None:
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": NAME, "version": VERSION},
                "instructions": "Sol is architect. MiMo is the primary gameplay implementer, Qwen is fallback, and DeepSeek is a read-only debugger/reviewer. Use persistent gameplay tasks for Godot Mono/C# work. Never expose credentials, recursively invoke the team from a worker, or run two writers in one project.",
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params") or {}
        try:
            return {"jsonrpc": "2.0", "id": request_id, "result": call(params.get("name", ""), params.get("arguments") or {})}
        except (ValueError, RuntimeError, OSError) as exc:
            return {"jsonrpc": "2.0", "id": request_id, "result": result({"success": False, "error": str(exc)}, True)}
        except Exception as exc:
            return err(request_id, -32603, "Internal error: " + str(exc))
    return err(request_id, -32601, "Method not found: " + str(method))


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            response = handle(json.loads(line))
            if response:
                send(response)
        except json.JSONDecodeError as exc:
            send(err(None, -32700, "Parse error: " + str(exc)))


if __name__ == "__main__":
    main()
