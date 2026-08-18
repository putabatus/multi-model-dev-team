#!/usr/bin/env python3
"""Compact, secret-free task state for the Sol Dev Team skills."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
MAX_INPUT_BYTES = 256_000
ALLOWED_DOMAINS = {"general", "game", "godot", "interface", "web"}
ALLOWED_SECTIONS = {
    "objective",
    "acceptance",
    "scope",
    "profile",
    "architecture",
    "implementation",
    "debug",
    "review",
    "validation",
    "decisions",
    "events",
}
UPDATABLE_SECTIONS = ALLOWED_SECTIONS - {"review"}
FORBIDDEN_KEYS = {
    "api_key",
    "apikey",
    "authorization",
    "chain_of_thought",
    "cookie",
    "password",
    "raw_log",
    "reasoning",
    "secret",
    "token",
    "transcript",
}
CREDENTIAL_KEY_MARKERS = {
    "access_token",
    "access_key",
    "access_key_id",
    "api_key",
    "auth_token",
    "bearer_token",
    "client_secret",
    "github_token",
    "private_key",
    "refresh_token",
    "session_key",
    "session_token",
    "ssh_key",
}
CREDENTIAL_VALUE_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    re.compile(r"\b(?:github_pat_|gh[opusr]_)[A-Za-z0-9_]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
)
SECTION_SCHEMAS: dict[str, tuple[type, set[str] | None]] = {
    "objective": (str, None),
    "acceptance": (list, None),
    "scope": (dict, {"read", "write", "forbidden"}),
    "profile": (
        dict,
        {
            "stack",
            "entry_points",
            "verification_commands",
            "interfaces",
            "runtime",
            "targets",
            "details",
        },
    ),
    "architecture": (dict, {"summary", "interfaces", "constraints", "decisions", "risks"}),
    "implementation": (
        dict,
        {
            "status",
            "summary",
            "changed_files",
            "diff_reference",
            "decisions",
            "verification",
            "known_limitations",
            "failed_checks",
        },
    ),
    "debug": (
        dict,
        {
            "observed_facts",
            "reproduction_status",
            "confirmed_root_cause",
            "correction_boundary",
            "regression_scenario",
            "remaining_uncertainty",
        },
    ),
    "review": (
        dict,
        {
            "verdict",
            "lanes",
            "findings",
            "review_type",
            "limitations",
            "reviewed_revision",
            "reviewed_worktree_digest",
            "reviewer_agent_id",
            "open_findings",
            "reviewed_at",
        },
    ),
    "validation": (dict, {"evidence", "checks", "not_run", "limitations"}),
    "decisions": (list, None),
    "events": (list, None),
}
REQUIRED_REVIEW_LANES = {
    "specification",
    "correctness",
    "architecture",
    "security_and_data",
    "tests_and_evidence",
    "domain",
}
ALLOWED_REVIEW_LANE_STATES = {"PASS", "PASS_WITH_NOTES", "FAIL", "BLOCKED", "NOT_APPLICABLE"}
REQUIRED_FINDING_FIELDS = {
    "id",
    "severity",
    "file",
    "location",
    "evidence",
    "failure_mode",
    "impact",
    "smallest_correction",
    "confidence",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def state_root() -> Path:
    configured = os.environ.get("CODEX_HOME")
    base = Path(configured).expanduser() if configured else Path.home() / ".codex"
    root = base / "state" / "sol-dev-team"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    root.chmod(0o700)
    return root


def task_path(task_id: str) -> Path:
    if not task_id.startswith("sol-") or not task_id.replace("-", "").isalnum():
        raise ValueError("invalid task id")
    return state_root() / "tasks" / f"{task_id}.json"


def project_key(project: Path) -> str:
    return hashlib.sha256(str(project).encode("utf-8")).hexdigest()[:16]


def read_json_file(path: Path) -> Any:
    if not path.is_file():
        raise ValueError(f"input file does not exist: {path}")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError("input file is too large for the compact task buffer")
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_key(key: Any) -> str:
    value = str(key).replace("-", "_")
    value = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", value)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    return value.lower()


def validate_payload(value: Any, trail: tuple[str, ...] = ()) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = normalize_key(key)
            credential_key = normalized in CREDENTIAL_KEY_MARKERS or any(
                normalized.endswith(f"_{marker}") for marker in CREDENTIAL_KEY_MARKERS
            )
            if (
                normalized in FORBIDDEN_KEYS
                or normalized.endswith("_password")
                or normalized.endswith("_secret")
                or normalized.endswith("_token")
                or credential_key
            ):
                raise ValueError(f"forbidden buffer field: {'.'.join((*trail, str(key)))}")
            validate_payload(child, (*trail, str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_payload(child, (*trail, str(index)))
    elif isinstance(value, str):
        if len(value) > 40_000:
            raise ValueError(f"buffer string is too large at {'.'.join(trail)}")
        if any(pattern.search(value) for pattern in CREDENTIAL_VALUE_PATTERNS):
            raise ValueError(f"credential-like value is forbidden at {'.'.join(trail)}")


def validate_section(section: str, value: Any) -> None:
    expected_type, allowed_keys = SECTION_SCHEMAS[section]
    if not isinstance(value, expected_type):
        raise ValueError(f"section {section} must be {expected_type.__name__}")
    if allowed_keys is not None:
        unknown = set(value) - allowed_keys
        if unknown:
            raise ValueError(f"unsupported fields in {section}: {', '.join(sorted(unknown))}")
    validate_payload(value, (section,))


def atomic_write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix(f".{secrets.token_hex(4)}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(path)


def load_task(task_id: str) -> dict[str, Any]:
    path = task_path(task_id)
    if not path.is_file():
        raise ValueError(f"unknown task id: {task_id}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported task buffer schema")
    return value


def hash_file(digest: Any, path: Path, relative: str) -> None:
    digest.update(relative.encode("utf-8", errors="surrogateescape"))
    digest.update(b"\0")
    stat = path.lstat()
    digest.update(str(stat.st_mode).encode("ascii"))
    digest.update(b"\0")
    if path.is_symlink():
        digest.update(os.readlink(path).encode("utf-8", errors="surrogateescape"))
    elif path.is_file():
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)


def filesystem_digest(project: Path) -> str:
    digest = hashlib.sha256(b"sol-dev-team-filesystem-v1\0")
    for path in sorted(project.rglob("*")):
        relative = path.relative_to(project)
        if ".git" in relative.parts or path.is_dir():
            continue
        hash_file(digest, path, str(relative))
    return digest.hexdigest()


def git_worktree_digest(project: Path, status: bytes) -> str:
    digest = hashlib.sha256(b"sol-dev-team-git-v1\0")
    digest.update(status)
    diff = subprocess.run(
        ["git", "diff", "--binary", "--no-ext-diff", "HEAD", "--"],
        cwd=project,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    digest.update(diff)
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        cwd=project,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    for raw in sorted(item for item in untracked.split(b"\0") if item):
        relative = os.fsdecode(raw)
        hash_file(digest, project / relative, relative)
    return digest.hexdigest()


def project_revision(project: Path) -> dict[str, Any]:
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=project,
            text=True,
            capture_output=True,
            check=True,
            timeout=5,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
            cwd=project,
            capture_output=True,
            check=True,
            timeout=30,
        ).stdout
        return {
            "source": "git",
            "git_head": head,
            "worktree_digest": git_worktree_digest(project, status),
            "dirty_entries": len([item for item in status.split(b"\0") if item]),
        }
    except (FileNotFoundError, subprocess.SubprocessError):
        return {
            "source": "filesystem",
            "git_head": None,
            "worktree_digest": filesystem_digest(project),
            "dirty_entries": None,
        }


def new_task(args: argparse.Namespace) -> dict[str, Any]:
    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        raise ValueError(f"project directory does not exist: {project}")
    if args.domain not in ALLOWED_DOMAINS:
        raise ValueError(f"unsupported domain: {args.domain}")
    packet: dict[str, Any] = {}
    if args.packet:
        loaded = read_json_file(Path(args.packet).expanduser().resolve())
        if not isinstance(loaded, dict):
            raise ValueError("task packet must be a JSON object")
        unknown = set(loaded) - {"objective", "acceptance", "scope", "profile", "architecture", "decisions"}
        if unknown:
            raise ValueError(f"unsupported task packet fields: {', '.join(sorted(unknown))}")
        packet = loaded
    for section, content in packet.items():
        validate_section(section, content)
    task_id = "sol-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)
    value: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "task_id": task_id,
        "status": "active",
        "domain": args.domain,
        "project_path": str(project),
        "project_key": project_key(project),
        "created_at": now(),
        "updated_at": now(),
        "revision": project_revision(project),
        "agents": {"architect": "main", "coder": None, "debugger": None, "reviewer": None},
        "rounds": {"implementation": 0, "debug": 0, "review": 0},
        "objective": packet.get("objective", ""),
        "acceptance": packet.get("acceptance", []),
        "scope": packet.get("scope", {}),
        "profile": packet.get("profile", {}),
        "architecture": packet.get("architecture", {}),
        "implementation": {},
        "debug": {},
        "review": {},
        "validation": {},
        "decisions": packet.get("decisions", []),
        "events": [{"at": now(), "role": "architect", "kind": "task-created"}],
    }
    atomic_write(task_path(task_id), value)
    return compact_view(value, "handoff")


def merge_dict(current: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(current)
    for key, value in incoming.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def update_task(args: argparse.Namespace) -> dict[str, Any]:
    if args.section not in UPDATABLE_SECTIONS:
        raise ValueError(f"unsupported section: {args.section}")
    incoming = read_json_file(Path(args.input).expanduser().resolve())
    validate_section(args.section, incoming)
    value = load_task(args.task_id)
    if getattr(args, "expected_digest", None):
        current_revision = project_revision(Path(value["project_path"]))
        if current_revision["worktree_digest"] != args.expected_digest:
            raise ValueError("worktree changed during the read-only role")
    current = value.get(args.section)
    if args.mode == "append":
        if not isinstance(current, list):
            raise ValueError("append mode requires a list section")
        current.extend(incoming if isinstance(incoming, list) else [incoming])
    elif args.mode == "merge":
        if not isinstance(current, dict) or not isinstance(incoming, dict):
            raise ValueError("merge mode requires JSON objects")
        value[args.section] = merge_dict(current, incoming)
    else:
        value[args.section] = incoming
    value["updated_at"] = now()
    atomic_write(task_path(args.task_id), value)
    return compact_view(value, args.view)


def record_agent(args: argparse.Namespace) -> dict[str, Any]:
    if args.role not in {"architect", "coder", "debugger", "reviewer"}:
        raise ValueError("unsupported role")
    value = load_task(args.task_id)
    other_role = "reviewer" if args.role == "coder" else "coder" if args.role == "reviewer" else None
    if other_role and value["agents"].get(other_role) == args.agent_id:
        raise ValueError("coder and reviewer must be different native agents")
    value["agents"][args.role] = args.agent_id
    value["updated_at"] = now()
    value["events"].append({"at": now(), "role": "architect", "kind": "agent-recorded", "target": args.role})
    atomic_write(task_path(args.task_id), value)
    return {"task_id": args.task_id, "role": args.role, "agent_id": args.agent_id}


def record_review(args: argparse.Namespace) -> dict[str, Any]:
    incoming = read_json_file(Path(args.input).expanduser().resolve())
    validate_section("review", incoming)
    value = load_task(args.task_id)
    coder = value["agents"].get("coder")
    reviewer = value["agents"].get("reviewer")
    if not coder or not reviewer or coder == reviewer:
        raise ValueError("independent coder and reviewer agent ids are required")
    revision = project_revision(Path(value["project_path"]))
    if revision["worktree_digest"] != args.expected_digest:
        raise ValueError("worktree changed during review")
    findings = incoming.get("findings", [])
    if not isinstance(findings, list):
        raise ValueError("review findings must be a list")
    for finding in findings:
        if not isinstance(finding, dict):
            raise ValueError("each review finding must be an object")
        missing = REQUIRED_FINDING_FIELDS - set(finding)
        if missing:
            raise ValueError(f"review finding is missing fields: {', '.join(sorted(missing))}")
        severity = finding.get("severity")
        if not finding.get("id") or not isinstance(severity, str) or severity not in {"P0", "P1", "P2", "P3"}:
            raise ValueError("each review finding requires an id and P0-P3 severity")
        if any(
            finding.get(field) is None or finding.get(field) == ""
            for field in REQUIRED_FINDING_FIELDS - {"severity"}
        ):
            raise ValueError("review finding contract fields cannot be empty")
        status = finding.get("status", "open")
        if not isinstance(status, str) or status.lower() not in {"open", "closed", "resolved"}:
            raise ValueError("review finding status must be open, closed, or resolved")
        if status.lower() in {"closed", "resolved"} and not finding.get("closure_evidence"):
            raise ValueError("closed review finding requires closure_evidence")
    lanes = incoming.get("lanes")
    if not isinstance(lanes, dict) or not REQUIRED_REVIEW_LANES.issubset(lanes):
        raise ValueError("full review must report every required review lane")
    invalid_lanes = {
        name: state
        for name, state in lanes.items()
        if not isinstance(state, str) or state not in ALLOWED_REVIEW_LANE_STATES
    }
    if invalid_lanes:
        raise ValueError("review lanes contain unsupported states")
    open_findings = [
        finding
        for finding in findings
        if finding.get("status", "open").lower() not in {"closed", "resolved"}
    ]
    verdict = incoming.get("verdict")
    if verdict not in {"PASS", "PASS_WITH_NOTES", "CHANGES_REQUIRED", "BLOCKED"}:
        raise ValueError("unsupported review verdict")
    failing_lanes = {name: state for name, state in lanes.items() if state in {"FAIL", "BLOCKED"}}
    blocking_findings = [finding for finding in open_findings if finding["severity"] in {"P0", "P1"}]
    if verdict in {"PASS", "PASS_WITH_NOTES"} and (failing_lanes or blocking_findings):
        raise ValueError("passing verdict is inconsistent with failing lanes or blocking findings")
    if verdict == "PASS" and open_findings:
        raise ValueError("PASS review cannot contain open findings")
    review = dict(incoming)
    review.update(
        {
            "open_findings": open_findings,
            "reviewed_revision": revision,
            "reviewed_worktree_digest": revision["worktree_digest"],
            "reviewer_agent_id": reviewer,
            "reviewed_at": now(),
        }
    )
    validate_section("review", review)
    value["review"] = review
    value["revision"] = revision
    value["updated_at"] = now()
    value["rounds"]["review"] += 1
    atomic_write(task_path(args.task_id), value)
    return compact_view(value, "review")


def bump_round(args: argparse.Namespace) -> dict[str, Any]:
    if args.role not in {"implementation", "debug", "review"}:
        raise ValueError("unsupported round type")
    value = load_task(args.task_id)
    value["rounds"][args.role] += 1
    value["updated_at"] = now()
    atomic_write(task_path(args.task_id), value)
    return {"task_id": args.task_id, "rounds": value["rounds"]}


def finish_task(args: argparse.Namespace) -> dict[str, Any]:
    validate_payload({"summary": args.summary})
    value = load_task(args.task_id)
    revision = project_revision(Path(value["project_path"]))
    if args.verdict in {"complete", "complete-with-risks"}:
        coder = value["agents"].get("coder")
        reviewer = value["agents"].get("reviewer")
        if not coder or not reviewer or coder == reviewer:
            raise ValueError("completion requires distinct coder and reviewer agents")
        review = value.get("review") or {}
        if review.get("reviewer_agent_id") != reviewer:
            raise ValueError("recorded review does not belong to the current reviewer")
        if review.get("reviewed_worktree_digest") != revision["worktree_digest"]:
            raise ValueError("worktree no longer matches the reviewed revision")
        open_findings = review.get("open_findings") or []
        lanes = review.get("lanes") or {}
        failing_lanes = {name: state for name, state in lanes.items() if state in {"FAIL", "BLOCKED"}}
        if failing_lanes:
            raise ValueError("review contains failing or blocked lanes")
        blocking = [
            item for item in open_findings if isinstance(item, dict) and item.get("severity") in {"P0", "P1"}
        ]
        if blocking:
            raise ValueError("blocking review findings remain open")
        if args.verdict == "complete":
            if review.get("verdict") != "PASS" or open_findings:
                raise ValueError("complete requires a PASS review with no open findings")
        elif review.get("verdict") not in {"PASS", "PASS_WITH_NOTES"}:
            raise ValueError("complete-with-risks requires PASS or PASS_WITH_NOTES")
        evidence = (value.get("validation") or {}).get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("completion requires validation evidence")
    value["status"] = args.verdict
    value["completed_at"] = now()
    value["updated_at"] = now()
    value["completion_summary"] = args.summary
    value["revision"] = revision
    atomic_write(task_path(args.task_id), value)
    return compact_view(value, "full")


def compact_view(value: dict[str, Any], view: str) -> dict[str, Any]:
    common = {
        "schema_version": value["schema_version"],
        "task_id": value["task_id"],
        "status": value["status"],
        "domain": value["domain"],
        "project_path": value["project_path"],
        "updated_at": value["updated_at"],
        "revision": value["revision"],
        "agents": value["agents"],
        "rounds": value["rounds"],
    }
    if view == "handoff":
        common.update(
            {
                "objective": value["objective"],
                "acceptance": value["acceptance"],
                "scope": value["scope"],
                "profile": value["profile"],
                "architecture": value["architecture"],
                "decisions": value["decisions"],
                "open_review_findings": value.get("review", {}).get("open_findings", []),
            }
        )
    elif view == "review":
        implementation = value.get("implementation") or {}
        debug = value.get("debug") or {}
        common.update(
            {
                "objective": value["objective"],
                "acceptance": value["acceptance"],
                "scope": value["scope"],
                "architecture": value["architecture"],
                "change_evidence": {
                    "changed_files": implementation.get("changed_files", []),
                    "diff_reference": implementation.get("diff_reference"),
                    "known_limitations": implementation.get("known_limitations", []),
                },
                "debug_evidence": {
                    "observed_facts": debug.get("observed_facts", []),
                    "confirmed_root_cause": debug.get("confirmed_root_cause"),
                    "remaining_uncertainty": debug.get("remaining_uncertainty"),
                },
                "validation": value["validation"],
                "open_findings": (value.get("review") or {}).get("open_findings", []),
                "previous_reviewed_worktree_digest": (value.get("review") or {}).get(
                    "reviewed_worktree_digest"
                ),
            }
        )
    else:
        common.update({key: value.get(key) for key in ALLOWED_SECTIONS})
        if "completion_summary" in value:
            common["completion_summary"] = value["completion_summary"]
    return common


def list_tasks(args: argparse.Namespace) -> list[dict[str, Any]]:
    project = Path(args.project).expanduser().resolve() if args.project else None
    directory = state_root() / "tasks"
    rows: list[dict[str, Any]] = []
    if not directory.is_dir():
        return rows
    for path in sorted(directory.glob("sol-*.json"), reverse=True):
        value = json.loads(path.read_text(encoding="utf-8"))
        if project and value.get("project_path") != str(project):
            continue
        rows.append(
            {
                "task_id": value.get("task_id"),
                "status": value.get("status"),
                "domain": value.get("domain"),
                "project_path": value.get("project_path"),
                "updated_at": value.get("updated_at"),
                "objective": value.get("objective"),
            }
        )
    return rows[: args.limit]


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create a compact task buffer")
    init.add_argument("--project", required=True)
    init.add_argument("--domain", choices=sorted(ALLOWED_DOMAINS), default="general")
    init.add_argument("--packet", help="JSON task packet file")

    show = commands.add_parser("show", help="show task state")
    show.add_argument("--task-id", required=True)
    show.add_argument("--view", choices=["handoff", "review", "full"], default="handoff")

    snapshot = commands.add_parser("snapshot", help="calculate the current project revision digest")
    snapshot.add_argument("--task-id", required=True)

    update = commands.add_parser("update", help="update one state section from JSON")
    update.add_argument("--task-id", required=True)
    update.add_argument("--section", required=True, choices=sorted(UPDATABLE_SECTIONS))
    update.add_argument("--input", required=True)
    update.add_argument("--mode", choices=["replace", "merge", "append"], default="replace")
    update.add_argument("--view", choices=["handoff", "review", "full"], default="handoff")
    update.add_argument("--expected-digest", help="reject if the worktree changed during a read-only role")

    agent = commands.add_parser("record-agent", help="remember a native subagent thread id")
    agent.add_argument("--task-id", required=True)
    agent.add_argument("--role", required=True, choices=["architect", "coder", "debugger", "reviewer"])
    agent.add_argument("--agent-id", required=True)

    review = commands.add_parser("record-review", help="record review against an unchanged worktree")
    review.add_argument("--task-id", required=True)
    review.add_argument("--input", required=True)
    review.add_argument("--expected-digest", required=True)

    bump = commands.add_parser("bump-round", help="increment an implementation, debug, or review round")
    bump.add_argument("--task-id", required=True)
    bump.add_argument("--role", required=True, choices=["implementation", "debug", "review"])

    complete = commands.add_parser("complete", help="close a task")
    complete.add_argument("--task-id", required=True)
    complete.add_argument("--verdict", choices=["complete", "complete-with-risks", "blocked", "cancelled"], required=True)
    complete.add_argument("--summary", required=True)

    listing = commands.add_parser("list", help="list recent buffered tasks")
    listing.add_argument("--project")
    listing.add_argument("--limit", type=int, default=20)
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "init":
            output = new_task(args)
        elif args.command == "show":
            output = compact_view(load_task(args.task_id), args.view)
        elif args.command == "snapshot":
            task = load_task(args.task_id)
            output = {"task_id": args.task_id, "revision": project_revision(Path(task["project_path"]))}
        elif args.command == "update":
            output = update_task(args)
        elif args.command == "record-agent":
            output = record_agent(args)
        elif args.command == "record-review":
            output = record_review(args)
        elif args.command == "bump-round":
            output = bump_round(args)
        elif args.command == "complete":
            output = finish_task(args)
        else:
            output = list_tasks(args)
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
