"""Korean speech bubble & narration lettering helper using Pillow.

Supports rounded speech boxes, organic oval/ellipse webtoon bubbles (with optional
speaker tails), narration boxes, and clean background patches, with automatic
font-size fitting so Korean text never overflows.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import TEMPLATES_DIR, configure_stdio, fail, load_json


def resolve_font(font_cfg: dict[str, Any], weight: str = "bold") -> str:
    candidates: list[str] = []
    if weight == "regular":
        candidates.append(font_cfg.get("regular_font", ""))
    elif weight == "serif":
        candidates.append(font_cfg.get("serif_font", ""))
    else:
        candidates.append(font_cfg.get("bold_font", font_cfg.get("default_font", "")))
    candidates.extend(font_cfg.get("fallback_fonts", []))

    for c in candidates:
        if c and Path(c).exists():
            return c
    fail("No valid Korean font found. Check templates/font-config.json.")
    return ""


def wrap_text(draw: Any, text: str, font: Any, max_width: int) -> list[str]:
    lines: list[str] = []
    for raw_line in text.split("\n"):
        if not raw_line:
            lines.append("")
            continue
        current = ""
        for ch in raw_line:
            candidate = current + ch
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width or not current:
                current = candidate
            else:
                lines.append(current.strip())
                current = ch.lstrip()
        if current:
            lines.append(current.strip())
    return lines


def measure_block(draw: Any, lines: list[str], font: Any, line_spacing: int) -> tuple[list[int], list[int], int]:
    widths: list[int] = []
    heights: list[int] = []
    for ln in lines:
        bb = draw.textbbox((0, 0), ln or "가", font=font)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
    total_h = sum(heights) + line_spacing * max(0, len(lines) - 1)
    return widths, heights, total_h


def fit_font(
    draw: Any,
    text: str,
    font_path: str,
    start_size: int,
    max_w: int,
    max_h: int,
    line_spacing: int,
    min_size: int = 14,
) -> tuple[Any, list[str], list[int], list[int], int]:
    from PIL import ImageFont

    size = start_size
    while size >= min_size:
        font = ImageFont.truetype(font_path, size)
        lines = wrap_text(draw, text, font, max_w)
        widths, heights, total_h = measure_block(draw, lines, font, line_spacing)
        if total_h <= max_h and (not widths or max(widths) <= max_w):
            return font, lines, widths, heights, total_h
        size -= 1

    font = ImageFont.truetype(font_path, min_size)
    lines = wrap_text(draw, text, font, max_w)
    widths, heights, total_h = measure_block(draw, lines, font, line_spacing)
    return font, lines, widths, heights, total_h


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Apply Korean lettering overlays onto a webtoon image.")
    parser.add_argument("--input", required=True, help="Input image path")
    parser.add_argument("--spec", required=True, help="JSON spec with bubbles/boxes to draw")
    parser.add_argument("--output", required=True, help="Output image path")
    parser.add_argument(
        "--font-config",
        default=str(TEMPLATES_DIR / "font-config.json"),
        help="Path to font-config.json",
    )
    args = parser.parse_args()

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        fail("Pillow is not installed. Run setup.bat or `pip install Pillow`.")

    font_cfg = load_json(Path(args.font_config))
    spec = load_json(Path(args.spec))
    items = spec.get("items", [])

    with Image.open(args.input) as im:
        canvas = im.convert("RGB")

    draw = ImageDraw.Draw(canvas)
    for item in items:
        x, y, w, h = item["box"]  # [x, y, width, height] in pixels
        kind = item.get("type", "ellipse")
        text = item.get("text", "")
        font_size = int(item.get("font_size", font_cfg.get("default_font_size", 24)))
        weight = item.get("weight", "bold")
        fill = item.get("fill", "#FFFFFF")
        outline = item.get("outline", "#1A1A1A")
        outline_width = int(item.get("outline_width", 3))
        text_color = item.get("text_color", "#111111")
        padding = int(item.get("padding", 20 if kind == "ellipse" else 16))
        draw_shape = item.get("draw_shape", True)
        auto_fit = item.get("auto_fit", True)
        tail = item.get("tail")  # Optional [tip_x, tip_y]

        if draw_shape:
            if kind == "narration":
                draw.rectangle([x, y, x + w, y + h], fill=fill, outline=outline, width=outline_width)
            elif kind == "patch":
                draw.rectangle([x, y, x + w, y + h], fill=fill)
            elif kind == "ellipse":
                if tail and len(tail) == 2:
                    tx, ty = int(tail[0]), int(tail[1])
                    cx, cy = x + w // 2, y + h // 2
                    dx, dy = tx - cx, ty - cy
                    base_spread = max(12, min(22, w // 12))
                    if abs(dy) >= abs(dx):
                        p1 = (cx - base_spread, cy)
                        p2 = (cx + base_spread, cy)
                    else:
                        p1 = (cx, cy - base_spread)
                        p2 = (cx, cy + base_spread)
                    draw.polygon([p1, p2, (tx, ty)], fill=fill, outline=outline)
                draw.ellipse([x, y, x + w, y + h], fill=fill, outline=outline, width=outline_width)
                if tail and len(tail) == 2:
                    # Cleanly blend tail base inside the ellipse
                    tx, ty = int(tail[0]), int(tail[1])
                    cx, cy = x + w // 2, y + h // 2
                    dx, dy = tx - cx, ty - cy
                    base_spread = max(9, min(18, w // 14))
                    if abs(dy) >= abs(dx):
                        p1 = (cx - base_spread, cy)
                        p2 = (cx + base_spread, cy)
                    else:
                        p1 = (cx, cy - base_spread)
                        p2 = (cx, cy + base_spread)
                    mid_x = int(cx + dx * 0.72)
                    mid_y = int(cy + dy * 0.72)
                    draw.polygon([p1, p2, (mid_x, mid_y)], fill=fill)
            else:
                draw.rounded_rectangle(
                    [x, y, x + w, y + h],
                    radius=min(w, h) // 3,
                    fill=fill,
                    outline=outline,
                    width=outline_width,
                )

        if not text:
            continue

        font_path = resolve_font(font_cfg, weight=weight)
        line_spacing = int(item.get("line_spacing", font_cfg.get("line_spacing", 8)))
        inset_x = int(w * 0.14) if kind == "ellipse" else padding
        inset_y = int(h * 0.14) if kind == "ellipse" else padding
        max_w = max(40, w - inset_x * 2)
        max_h = max(30, h - inset_y * 2)

        if auto_fit:
            font, lines, line_widths, line_heights, total_text_h = fit_font(
                draw, text, font_path, font_size, max_w, max_h, line_spacing
            )
        else:
            from PIL import ImageFont

            font = ImageFont.truetype(font_path, font_size)
            lines = wrap_text(draw, text, font, max_w)
            line_widths, line_heights, total_text_h = measure_block(draw, lines, font, line_spacing)

        cur_y = y + (h - total_text_h) / 2
        for ln, lw, lh in zip(lines, line_widths, line_heights):
            cur_x = x + (w - lw) / 2
            draw.text((cur_x, cur_y), ln, font=font, fill=text_color)
            cur_y += lh + line_spacing

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_kwargs = {"quality": 92} if out_path.suffix.lower() in {".jpg", ".jpeg", ".webp"} else {}
    canvas.save(out_path, **save_kwargs)
    print(f"[OK] Lettered {len(items)} item(s) -> {out_path}")


if __name__ == "__main__":
    main()
