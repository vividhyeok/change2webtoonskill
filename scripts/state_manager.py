"""Read and update Studytoon production-state.json files."""

from __future__ import annotations

import argparse
import sys

from common import LIBRARY_DIR, configure_stdio, fail, load_json, now_iso, project_dir, save_json

VALID_STAGES = [
    "INITIALIZED",
    "SOURCE_ANALYZED",
    "STORY_PLANNED",
    "ART_READY",
    "PRODUCING",
    "REVIEWING",
    "COMPLETED",
    "BLOCKED",
]

VALID_SCENE_STATUSES = [
    "PENDING",
    "SCRIPTED",
    "STORYBOARDED",
    "RENDERED",
    "LETTERED",
    "REVIEWED",
    "PUBLISHED",
]


def print_project_status(pid: str) -> None:
    state_path = project_dir(pid) / "production-state.json"
    if not state_path.exists():
        fail(f"production-state.json not found for project '{pid}'.")
    st = load_json(state_path)
    scenes: dict[str, str] = st.get("scenes", {})
    counts: dict[str, int] = {}
    for status in scenes.values():
        counts[status] = counts.get(status, 0) + 1

    print(f"=== Project: {st['project_id']} ({st.get('title', '')}) ===")
    print(f"  Stage              : {st['stage']}")
    print(f"  Last Completed     : {st.get('last_completed_scene')}")
    print(f"  Next Scene         : {st.get('next_scene')}")
    print(f"  Next Action        : {st.get('next_action', '')}")
    if st.get("last_error"):
        print(f"  Last Error         : {st['last_error']}")
    print(f"  Updated At         : {st.get('updated_at')}")
    if scenes:
        summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        print(f"  Scenes ({len(scenes)} total) : {summary}")
        for sid in sorted(scenes):
            print(f"    - {sid}: {scenes[sid]}")


def cmd_status(args: argparse.Namespace) -> None:
    if args.project:
        print_project_status(args.project)
        return

    if not LIBRARY_DIR.exists():
        print("No projects found in library/.")
        return

    projects = sorted(
        p.name for p in LIBRARY_DIR.iterdir()
        if p.is_dir() and (p / "production-state.json").exists()
    )
    if not projects:
        print("No projects found in library/.")
        return

    for pid in projects:
        print_project_status(pid)
        print()


def cmd_set_stage(args: argparse.Namespace) -> None:
    if args.stage not in VALID_STAGES:
        fail(f"Invalid stage '{args.stage}'. Valid: {', '.join(VALID_STAGES)}")

    root = project_dir(args.project)
    state_path = root / "production-state.json"
    st = load_json(state_path)

    # Sync scene keys from scene-plan.json if entering STORY_PLANNED or later
    plan_path = root / "story" / "scene-plan.json"
    if plan_path.exists():
        plan = load_json(plan_path)
        if plan.get("title"):
            st["title"] = plan["title"]
        scenes_map = st.setdefault("scenes", {})
        for sc in plan.get("scenes", []):
            sid = sc["scene_id"]
            if sid not in scenes_map:
                scenes_map[sid] = "PENDING"

    st["stage"] = args.stage
    if args.next_scene is not None:
        st["next_scene"] = args.next_scene or None
    if args.next_action is not None:
        st["next_action"] = args.next_action
    if args.error is not None:
        st["last_error"] = args.error or None
    elif args.stage != "BLOCKED":
        st["last_error"] = None
    if args.asset:
        existing = set(st.get("reusable_assets", []))
        existing.update(args.asset)
        st["reusable_assets"] = sorted(existing)

    st["updated_at"] = now_iso()
    save_json(state_path, st)
    print(f"[OK] Project '{args.project}' stage -> {args.stage}")


def cmd_set_scene(args: argparse.Namespace) -> None:
    if args.status not in VALID_SCENE_STATUSES:
        fail(f"Invalid scene status '{args.status}'. Valid: {', '.join(VALID_SCENE_STATUSES)}")

    root = project_dir(args.project)
    state_path = root / "production-state.json"
    st = load_json(state_path)

    scenes_map = st.setdefault("scenes", {})
    scenes_map[args.scene] = args.status

    if args.status in {"REVIEWED", "PUBLISHED"}:
        st["last_completed_scene"] = args.scene
        # Compute next incomplete scene
        pending = [sid for sid in sorted(scenes_map) if scenes_map[sid] not in {"REVIEWED", "PUBLISHED"}]
        st["next_scene"] = pending[0] if pending else None
        if pending:
            st["stage"] = "PRODUCING"
            st["next_action"] = f"Proceed to scene {pending[0]}"
        elif st["stage"] not in {"COMPLETED", "REVIEWING"}:
            st["stage"] = "REVIEWING"
            st["next_action"] = "Run scripts/slice_and_publish.py and final comic-review"
    else:
        st["next_scene"] = args.scene
        if st["stage"] in {"ART_READY", "STORY_PLANNED", "INITIALIZED", "BLOCKED"}:
            st["stage"] = "PRODUCING"

    st["updated_at"] = now_iso()
    save_json(state_path, st)
    print(f"[OK] Project '{args.project}' scene {args.scene} -> {args.status} (next_scene={st['next_scene']})")


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Manage Studytoon production-state.json.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Show production status")
    p_status.add_argument("--project", help="Specific project ID (optional)")
    p_status.set_defaults(func=cmd_status)

    p_stage = sub.add_parser("set-stage", help="Update project stage")
    p_stage.add_argument("--project", required=True)
    p_stage.add_argument("--stage", required=True)
    p_stage.add_argument("--next-scene", default=None)
    p_stage.add_argument("--next-action", default=None)
    p_stage.add_argument("--error", default=None)
    p_stage.add_argument("--asset", action="append", default=[])
    p_stage.set_defaults(func=cmd_set_stage)

    p_scene = sub.add_parser("set-scene", help="Update single scene status")
    p_scene.add_argument("--project", required=True)
    p_scene.add_argument("--scene", required=True)
    p_scene.add_argument("--status", required=True)
    p_scene.set_defaults(func=cmd_set_scene)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
