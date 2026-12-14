"""Normalize, slice, order, and publish all scene final images into published/*.webp."""

from __future__ import annotations

import argparse
from pathlib import Path

from build_manifest import build_manifest
from common import configure_stdio, fail, list_images, load_json, now_iso, project_dir, save_json


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(
        description="Normalize width, slice tall strips, and publish sequential WebP images."
    )
    parser.add_argument("--project", required=True, help="Project ID")
    parser.add_argument("--width", type=int, default=800, help="Uniform published width in px (default: 800)")
    parser.add_argument(
        "--max-height",
        type=int,
        default=1800,
        help="Maximum height per published slice in px (default: 1800)",
    )
    parser.add_argument(
        "--scene-gap",
        type=int,
        default=140,
        help="White vertical breathing space appended between scenes in px (default: 140)",
    )
    parser.add_argument("--quality", type=int, default=90, help="WebP quality (default: 90)")
    args = parser.parse_args()

    try:
        from PIL import Image
    except ImportError:
        fail("Pillow is not installed. Run setup.bat or `pip install Pillow`.")

    root = project_dir(args.project)
    scenes_root = root / "scenes"
    if not scenes_root.exists():
        fail(f"Scenes directory not found: {scenes_root}")

    scene_dirs = sorted([d for d in scenes_root.iterdir() if d.is_dir()], key=lambda p: p.name)
    if not scene_dirs:
        fail(f"No scene folders found in {scenes_root}")

    pub_dir = root / "published"
    pub_dir.mkdir(parents=True, exist_ok=True)
    # Remove old published slices cleanly before rebuilding sequence
    for old in list_images(pub_dir):
        old.unlink()

    seq = 1
    page_scene_map: dict[str, str] = {}
    published_scenes: list[str] = []

    for s_idx, sdir in enumerate(scene_dirs):
        final_imgs = list_images(sdir / "final")
        if not final_imgs:
            continue
        published_scenes.append(sdir.name)
        is_last_scene = s_idx == len(scene_dirs) - 1

        for img_idx, img_path in enumerate(final_imgs):
            with Image.open(img_path) as im:
                rgb = im.convert("RGB")
                w, h = rgb.size
                if w != args.width:
                    new_h = max(1, round(h * (args.width / w)))
                    rgb = rgb.resize((args.width, new_h), Image.Resampling.LANCZOS)

            # Append clean scene transition gap after the last strip of each non-final scene
            if args.scene_gap > 0 and img_idx == len(final_imgs) - 1 and not is_last_scene:
                padded = Image.new("RGB", (rgb.width, rgb.height + args.scene_gap), (255, 255, 255))
                padded.paste(rgb, (0, 0))
                rgb = padded

            # Slice vertically if taller than max_height
            cur_y = 0
            while cur_y < rgb.height:
                next_y = min(cur_y + args.max_height, rgb.height)
                # Avoid tiny trailing slivers (< 240px) by merging if close
                if 0 < (rgb.height - next_y) < 240:
                    next_y = rgb.height
                chunk = rgb.crop((0, cur_y, rgb.width, next_y))
                out_name = f"{seq:06d}.webp"
                chunk.save(pub_dir / out_name, format="WEBP", quality=args.quality)
                page_scene_map[out_name] = sdir.name
                seq += 1
                cur_y = next_y

    if seq == 1:
        fail("No final images found across any scene. Place final images in scenes/{id}/final/.")

    # Mark published scenes in production-state.json
    state_path = root / "production-state.json"
    if state_path.exists():
        st = load_json(state_path)
        for sid in published_scenes:
            if st.get("scenes", {}).get(sid) == "REVIEWED":
                st["scenes"][sid] = "PUBLISHED"
        st["updated_at"] = now_iso()
        save_json(state_path, st)

    manifest = build_manifest(args.project, page_scene_map=page_scene_map)
    print(
        f"[OK] Published {len(manifest['pages'])} sequential WebP slice(s) "
        f"from {len(published_scenes)} scene(s) into {pub_dir}"
    )


if __name__ == "__main__":
    main()
