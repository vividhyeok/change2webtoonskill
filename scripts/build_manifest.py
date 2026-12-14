"""Generate or refresh library/{project-id}/manifest.json for the local webtoon viewer."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import configure_stdio, fail, list_images, load_json, now_iso, project_dir, save_json


def find_cover(root: Path, published: list[Path]) -> str | None:
    for name in ("cover.webp", "cover.jpg", "cover.jpeg", "cover.png"):
        p = root / "art" / name
        if p.exists():
            return f"art/{name}"
    if published:
        return f"published/{published[0].name}"
    return None


def build_manifest(project_id: str, page_scene_map: dict[str, str] | None = None) -> dict[str, Any]:
    try:
        from PIL import Image
    except ImportError:
        fail("Pillow is not installed. Run setup.bat or `pip install Pillow`.")

    root = project_dir(project_id)
    if not root.exists():
        fail(f"Project not found: {root}")

    state = load_json(root / "production-state.json") if (root / "production-state.json").exists() else {}
    plan_path = root / "story" / "scene-plan.json"
    plan = load_json(plan_path) if plan_path.exists() else {}

    published = list_images(root / "published")
    existing_scene_map: dict[str, str] = {}
    if page_scene_map is None and (root / "manifest.json").exists():
        try:
            old_manifest = load_json(root / "manifest.json")
            for p in old_manifest.get("pages", []):
                fname = Path(p.get("file", "")).name
                if fname and p.get("scene_id"):
                    existing_scene_map[fname] = p["scene_id"]
        except Exception:
            pass
    effective_scene_map = page_scene_map if page_scene_map is not None else existing_scene_map

    pages: list[dict[str, Any]] = []
    for img_path in published:
        with Image.open(img_path) as im:
            w, h = im.size
        entry: dict[str, Any] = {
            "file": f"published/{img_path.name}",
            "width": w,
            "height": h,
        }
        if effective_scene_map and img_path.name in effective_scene_map:
            entry["scene_id"] = effective_scene_map[img_path.name]
        pages.append(entry)

    # Optional episode jump markers derived from scene-plan.json
    episodes: list[dict[str, Any]] = []
    if plan.get("episodes") and pages:
        scene_first_page: dict[str, int] = {}
        for idx, p in enumerate(pages):
            sid = p.get("scene_id")
            if sid and sid not in scene_first_page:
                scene_first_page[sid] = idx
        for ep in plan["episodes"]:
            start_idx = 0
            for sid in ep.get("scene_ids", []):
                if sid in scene_first_page:
                    start_idx = scene_first_page[sid]
                    break
            episodes.append(
                {
                    "id": ep["episode_id"],
                    "title": ep["title"],
                    "start_page_index": start_idx,
                }
            )

    manifest = {
        "project_id": project_id,
        "title": plan.get("title") or state.get("title") or project_id,
        "genre": plan.get("genre", ""),
        "description": plan.get("logline") or "Studytoon 웹툰",
        "cover": find_cover(root, published),
        "status": state.get("stage", "INITIALIZED"),
        "updated_at": now_iso(),
        "episodes": episodes,
        "pages": pages,
    }
    save_json(root / "manifest.json", manifest)
    return manifest


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Build manifest.json for a Studytoon project.")
    parser.add_argument("--project", required=True, help="Project ID")
    args = parser.parse_args()

    manifest = build_manifest(args.project)
    print(f"[OK] Updated manifest.json for '{args.project}' ({len(manifest['pages'])} page(s))")


if __name__ == "__main__":
    main()
