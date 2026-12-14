"""Normalize image widths and vertically assemble panels/strips with gutter spacing."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import configure_stdio, fail


def parse_hex_color(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.lstrip("#")
    if len(s) != 6:
        fail(f"Invalid hex color '{hex_str}'. Expected #RRGGBB.")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Vertically stitch images with uniform width and gutter.")
    parser.add_argument("--inputs", nargs="+", required=True, help="Ordered input image file paths")
    parser.add_argument("--output", required=True, help="Output image file path")
    parser.add_argument("--width", type=int, default=800, help="Target uniform width in px (default: 800)")
    parser.add_argument("--gutter", type=int, default=80, help="Vertical gutter between images in px (default: 80)")
    parser.add_argument("--pad-top", type=int, default=0, help="Top padding in px")
    parser.add_argument("--pad-bottom", type=int, default=0, help="Bottom padding in px")
    parser.add_argument("--bg", default="#FFFFFF", help="Background hex color (default: #FFFFFF)")
    args = parser.parse_args()

    try:
        from PIL import Image
    except ImportError:
        fail("Pillow is not installed. Run setup.bat or `pip install Pillow`.")

    bg_rgb = parse_hex_color(args.bg)
    resized: list[Image.Image] = []
    for path_str in args.inputs:
        p = Path(path_str)
        if not p.exists():
            fail(f"Input image not found: {p}")
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if w != args.width:
                new_h = max(1, round(h * (args.width / w)))
                rgb = rgb.resize((args.width, new_h), Image.Resampling.LANCZOS)
            resized.append(rgb)

    total_h = (
        args.pad_top
        + sum(im.height for im in resized)
        + args.gutter * max(0, len(resized) - 1)
        + args.pad_bottom
    )

    canvas = Image.new("RGB", (args.width, total_h), bg_rgb)
    y = args.pad_top
    for idx, im in enumerate(resized):
        canvas.paste(im, (0, y))
        y += im.height
        if idx < len(resized) - 1:
            y += args.gutter

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_kwargs = {"quality": 92} if out_path.suffix.lower() in {".jpg", ".jpeg", ".webp"} else {}
    canvas.save(out_path, **save_kwargs)
    print(f"[OK] Assembled {len(resized)} image(s) -> {out_path} ({args.width}x{total_h})")


if __name__ == "__main__":
    main()
