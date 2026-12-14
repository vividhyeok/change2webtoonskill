"""Verify image files exist, are readable, non-empty, and report dimensions."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import configure_stdio, fail, list_images, project_dir


def check_images(paths: list[Path], expected_width: int | None = None) -> int:
    try:
        from PIL import Image
    except ImportError:
        fail("Pillow is not installed. Run setup.bat or `pip install Pillow`.")

    errors = 0
    for p in paths:
        if not p.exists() or p.stat().st_size == 0:
            print(f"[FAIL] Missing or empty file: {p}")
            errors += 1
            continue
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                w, h = im.size
                fmt = im.format
        except Exception as exc:
            print(f"[FAIL] Corrupted image {p}: {exc}")
            errors += 1
            continue

        warn = ""
        if expected_width and w != expected_width:
            warn = f" [WARN: width {w} != {expected_width}]"
        print(f"  [OK] {p.name}: {w}x{h} ({fmt}, {p.stat().st_size // 1024} KB){warn}")
    return errors


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Verify Studytoon image assets.")
    parser.add_argument("--project", required=True, help="Project ID")
    parser.add_argument("--scene", help="Verify a specific scene's final/raw images")
    parser.add_argument("--expected-width", type=int, default=None, help="Optional expected width check")
    args = parser.parse_args()

    root = project_dir(args.project)
    errors = 0

    if args.scene:
        scene_dir = root / "scenes" / args.scene
        final_imgs = list_images(scene_dir / "final")
        raw_imgs = list_images(scene_dir / "raw")
        print(f"=== Verify Scene {args.scene} ===")
        if not raw_imgs and not final_imgs:
            fail(f"No images found in scenes/{args.scene}/raw or final.")
        if raw_imgs:
            print(f"Raw images ({len(raw_imgs)}):")
            errors += check_images(raw_imgs)
        if final_imgs:
            print(f"Final images ({len(final_imgs)}):")
            errors += check_images(final_imgs, expected_width=args.expected_width)
    else:
        pub_imgs = list_images(root / "published")
        print(f"=== Verify Published Images ({args.project}) ===")
        if not pub_imgs:
            fail(f"No published images found in library/{args.project}/published/.")
        errors += check_images(pub_imgs, expected_width=args.expected_width or 800)

    if errors:
        fail(f"Image verification failed with {errors} error(s).")
    print("[OK] All checked images passed verification.")


if __name__ == "__main__":
    main()
