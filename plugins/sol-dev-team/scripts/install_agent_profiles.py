#!/usr/bin/env python3
"""Install Sol Dev Team's optional read-only Codex agent profiles."""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from pathlib import Path


def install(destination: Path) -> list[dict[str, str]]:
    source = Path(__file__).resolve().parents[1] / "agent-profiles"
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination.chmod(0o700)
    results: list[dict[str, str]] = []
    for profile in sorted(source.glob("*.toml")):
        target = destination / profile.name
        if target.exists() or target.is_symlink():
            status = "verified-existing" if target.is_file() and target.read_bytes() == profile.read_bytes() else "conflict-existing"
            results.append({"profile": profile.name, "status": status, "path": str(target)})
            continue
        temporary = destination / f".{profile.name}.{secrets.token_hex(4)}.tmp"
        temporary.write_bytes(profile.read_bytes())
        temporary.chmod(0o600)
        os.replace(temporary, target)
        results.append({"profile": profile.name, "status": "installed", "path": str(target)})
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination",
        type=Path,
        default=Path.home() / ".codex" / "agents",
        help="Codex agents directory; existing profiles are never overwritten",
    )
    args = parser.parse_args()
    try:
        results = install(args.destination.expanduser().resolve())
        for result in results:
            print(f"{result['status']}: {result['path']}")
        if any(result["status"] == "conflict-existing" for result in results):
            print("conflicting profiles were not overwritten; inspect or rename them before use", file=sys.stderr)
            return 3
        return 0
    except OSError as exc:
        print(f"profile installation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
