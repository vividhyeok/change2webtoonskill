"""Validate a JSON file against a Studytoon JSON Schema."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import SCHEMAS_DIR, configure_stdio, fail, load_json


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Validate JSON against Studytoon schemas.")
    parser.add_argument(
        "--schema",
        required=True,
        help="Schema name (concepts, coverage, scene-plan, storyboard, scene-state, review, production-state, manifest)",
    )
    parser.add_argument("--file", required=True, help="Path to JSON file to validate")
    args = parser.parse_args()

    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        fail("jsonschema is not installed. Run setup.bat or `pip install jsonschema`.")

    schema_path = SCHEMAS_DIR / f"{args.schema}.schema.json"
    if not schema_path.exists():
        available = [p.name.replace(".schema.json", "") for p in sorted(SCHEMAS_DIR.glob("*.schema.json"))]
        fail(f"Unknown schema '{args.schema}'. Available: {', '.join(available)}")

    target_path = Path(args.file)
    try:
        schema = load_json(schema_path)
        data = load_json(target_path)
    except Exception as exc:
        fail(f"Failed to load JSON: {exc}")

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        print(f"[FAIL] {target_path} failed schema '{args.schema}' with {len(errors)} error(s):")
        for err in errors:
            loc = ".".join(str(p) for p in err.path) or "<root>"
            print(f"  - {loc}: {err.message}")
        raise SystemExit(1)

    print(f"[OK] {target_path} is valid against schema '{args.schema}'.")


if __name__ == "__main__":
    main()
