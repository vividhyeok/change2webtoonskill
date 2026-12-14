"""Generate or edit webtoon strip images via the Gemini API (google-genai)."""

from __future__ import annotations

import argparse
import os
import time
from io import BytesIO
from pathlib import Path

from common import WORKSPACE_ROOT, configure_stdio, fail


def load_dotenv_key(env_path: Path, key_name: str = "GEMINI_API_KEY") -> str | None:
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == key_name:
            val = v.strip().strip('"').strip("'")
            return val or None
    return None


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Generate a Studytoon image via Gemini API.")
    parser.add_argument("--prompt", help="Prompt text")
    parser.add_argument("--prompt-file", help="Path to UTF-8 text file containing the prompt")
    parser.add_argument("--refs", nargs="*", default=[], help="Reference image paths")
    parser.add_argument("--output", required=True, help="Output image path (.jpg or .png)")
    parser.add_argument("--model", default="gemini-3.1-flash-image-preview", help="Gemini image model ID")
    parser.add_argument("--aspect-ratio", default="9:16", help="Aspect ratio (default: 9:16)")
    parser.add_argument("--image-size", default="1K", help="Image resolution tier: 0.5K, 1K, 2K, 4K")
    args = parser.parse_args()

    prompt_text = args.prompt
    if args.prompt_file:
        pf = Path(args.prompt_file)
        if not pf.exists():
            fail(f"Prompt file not found: {pf}")
        prompt_text = pf.read_text(encoding="utf-8").strip()
    if not prompt_text:
        fail("Provide either --prompt or --prompt-file.")

    api_key = os.environ.get("GEMINI_API_KEY") or load_dotenv_key(WORKSPACE_ROOT / ".env")
    if not api_key:
        fail("GEMINI_API_KEY is not set in environment or .env.")

    try:
        from google import genai
        from google.genai import types
        from PIL import Image
    except ImportError as exc:
        fail(f"Missing required dependency: {exc}")

    contents: list[object] = [prompt_text]
    opened_imgs: list[Image.Image] = []
    for ref_str in args.refs:
        ref_path = Path(ref_str)
        if not ref_path.is_absolute():
            ref_path = (WORKSPACE_ROOT / ref_path).resolve()
        if not ref_path.exists():
            fail(f"Reference image not found: {ref_path}")
        img = Image.open(ref_path)
        opened_imgs.append(img)
        contents.append(img)

    client = genai.Client(api_key=api_key)
    candidates_to_try = [args.model]
    if args.model == "gemini-3.1-flash-image-preview":
        candidates_to_try.append("gemini-3.1-flash-image")
    elif args.model == "gemini-3.1-flash-image":
        candidates_to_try.append("gemini-3.1-flash-image-preview")

    response = None
    used_model = args.model
    last_err: Exception | None = None
    for model_id in candidates_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_id,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(
                            aspect_ratio=args.aspect_ratio,
                            image_size=args.image_size,
                        ),
                    ),
                )
                used_model = model_id
                break
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                if "404" in msg or "NOT_FOUND" in msg:
                    break
                # Retry once only on transient 5xx / timeout errors, never on quota/429
                if attempt == 0 and any(tok in msg for tok in ("500", "503", "504", "UNAVAILABLE", "DEADLINE_EXCEEDED")):
                    time.sleep(3)
                    continue
                for im in opened_imgs:
                    im.close()
                fail(f"Gemini API error ({model_id}): {exc}")
        if response is not None:
            break

    for im in opened_imgs:
        im.close()

    if response is None:
        fail(f"Gemini API failed for models {candidates_to_try}: {last_err}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    saved = False
    for cand in getattr(response, "candidates", []) or []:
        content = getattr(cand, "content", None)
        for part in getattr(content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                im = Image.open(BytesIO(inline.data)).convert("RGB")
                save_kwargs = {"quality": 92} if out_path.suffix.lower() in {".jpg", ".jpeg", ".webp"} else {}
                im.save(out_path, **save_kwargs)
                w, h = im.size
                im.close()
                print(f"[OK] Generated {out_path} ({w}x{h}) via {used_model}")
                saved = True
                break
        if saved:
            break

    if not saved:
        fail(f"No image data returned by {used_model}.")


if __name__ == "__main__":
    main()
