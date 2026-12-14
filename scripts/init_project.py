"""Initialize a new Studytoon project directory under library/{project-id}."""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

from common import configure_stdio, fail, now_iso, project_dir, save_json


def validate_project_id(pid: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,63}", pid):
        fail(
            f"Invalid project ID '{pid}'. Use lowercase letters, digits, hyphens, or underscores (2-64 chars)."
        )
    return pid


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Initialize a Studytoon project.")
    parser.add_argument("--id", required=True, help="Project ID (e.g., company-law-01)")
    parser.add_argument("--title", required=True, help="Working title of the webtoon")
    parser.add_argument(
        "--source",
        nargs="*",
        default=[],
        help="Optional source file(s) to copy into library/{id}/source/",
    )
    args = parser.parse_args()

    pid = validate_project_id(args.id)
    root = project_dir(pid)
    if root.exists():
        fail(f"Project '{pid}' already exists at {root}. Use state_manager.py to inspect or resume.")

    subdirs = [
        root / "source",
        root / "analysis" / "extracted",
        root / "story",
        root / "art" / "characters",
        root / "art" / "locations",
        root / "scenes",
        root / "published",
    ]
    for d in subdirs:
        d.mkdir(parents=True, exist_ok=True)

    copied_sources: list[str] = []
    for src_str in args.source:
        src_path = Path(src_str).resolve()
        if not src_path.exists():
            fail(f"Source file not found: {src_path}")
        dest = root / "source" / src_path.name
        if dest.exists():
            fail(f"Source file already exists at destination: {dest}")
        shutil.copy2(src_path, dest)
        copied_sources.append(dest.name)

    ts = now_iso()
    state = {
        "project_id": pid,
        "title": args.title,
        "stage": "INITIALIZED",
        "last_completed_scene": None,
        "next_scene": None,
        "reusable_assets": [],
        "last_error": None,
        "next_action": "Run scripts/extract_source.py and analyze source concepts.",
        "scenes": {},
        "created_at": ts,
        "updated_at": ts,
    }
    save_json(root / "production-state.json", state)

    manifest = {
        "project_id": pid,
        "title": args.title,
        "genre": "",
        "description": "제작 준비 중",
        "cover": None,
        "status": "INITIALIZED",
        "updated_at": ts,
        "episodes": [],
        "pages": [],
    }
    save_json(root / "manifest.json", manifest)

    print(f"[OK] Initialized project '{pid}' at {root}")
    if copied_sources:
        print(f"     Copied sources: {', '.join(copied_sources)}")


if __name__ == "__main__":
    main()
