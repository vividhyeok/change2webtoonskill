"""Build a compact, Hydrogen-High-friendly context packet for a single scene."""

from __future__ import annotations

import argparse
import json

from common import configure_stdio, fail, list_images, load_json, project_dir


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Build focused context for one scene.")
    parser.add_argument("--project", required=True, help="Project ID")
    parser.add_argument("--scene", required=True, help="Scene ID (e.g., 0001)")
    args = parser.parse_args()

    root = project_dir(args.project)
    plan = load_json(root / "story" / "scene-plan.json")
    concepts_data = load_json(root / "analysis" / "concepts.json")
    concepts_map = {c["id"]: c for c in concepts_data.get("concepts", [])}

    scenes = plan.get("scenes", [])
    idx = next((i for i, s in enumerate(scenes) if s["scene_id"] == args.scene), None)
    if idx is None:
        fail(f"Scene '{args.scene}' not found in scene-plan.json.")

    current = scenes[idx]
    prev_scene = scenes[idx - 1] if idx > 0 else None
    next_scene = scenes[idx + 1] if idx + 1 < len(scenes) else None

    prev_state = None
    if prev_scene:
        prev_state_path = root / "scenes" / prev_scene["scene_id"] / "state.json"
        if prev_state_path.exists():
            prev_state = load_json(prev_state_path)

    style_path = root / "art" / "style.md"
    style_text = style_path.read_text(encoding="utf-8").strip() if style_path.exists() else "(not yet written)"

    char_refs = [str(p.relative_to(root).as_posix()) for p in list_images(root / "art" / "characters")]
    loc_refs = [str(p.relative_to(root).as_posix()) for p in list_images(root / "art" / "locations")]

    print(f"# SCENE CONTEXT PACKET: {args.project} / Scene {args.scene}")
    print(f"\n## 1. Story Overview")
    print(f"- Title: {plan.get('title')}")
    print(f"- Genre: {plan.get('genre')}")
    print(f"- Logline: {plan.get('logline')}")

    print(f"\n## 2. Current Scene Plan ({current['scene_id']}: {current['title']})")
    print(json.dumps(current, ensure_ascii=False, indent=2))

    print(f"\n## 3. Previous Scene Exit State")
    if prev_state:
        print(json.dumps(prev_state, ensure_ascii=False, indent=2))
    elif prev_scene:
        print(f"(Previous scene {prev_scene['scene_id']} exists but state.json is not yet written!)")
    else:
        print("(This is the first scene of the webtoon.)")

    print(f"\n## 4. Next Scene Entry Condition")
    if next_scene:
        print(f"- Next Scene: {next_scene['scene_id']} ({next_scene['title']})")
        print(f"- Entry Condition: {next_scene.get('entry_condition', '')}")
    else:
        print("(This is the final scene / ending of the webtoon.)")

    print(f"\n## 5. Assigned Learning Concepts (Exact Source Definitions)")
    for cid in current.get("concept_ids", []):
        c = concepts_map.get(cid)
        if c:
            print(json.dumps(c, ensure_ascii=False, indent=2))

    print(f"\n## 6. Available Visual References (under library/{args.project}/)")
    print(f"- Characters: {', '.join(char_refs) if char_refs else '(none)'}")
    print(f"- Locations : {', '.join(loc_refs) if loc_refs else '(none)'}")
    print(f"\n## 7. Art Style Lock (art/style.md)\n{style_text}")


if __name__ == "__main__":
    main()
