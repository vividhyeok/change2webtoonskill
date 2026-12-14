"""Check that every concept in concepts.json is mapped to scenes and coverage.json."""

from __future__ import annotations

import argparse

from common import configure_stdio, fail, load_json, project_dir


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Check concept coverage completeness.")
    parser.add_argument("--project", required=True, help="Project ID")
    args = parser.parse_args()

    root = project_dir(args.project)
    concepts_data = load_json(root / "analysis" / "concepts.json")
    plan_data = load_json(root / "story" / "scene-plan.json")
    coverage_path = root / "analysis" / "coverage.json"
    coverage_data = load_json(coverage_path) if coverage_path.exists() else None

    concepts = {c["id"]: c for c in concepts_data.get("concepts", [])}
    valid_scenes = {s["scene_id"] for s in plan_data.get("scenes", [])}

    scene_concept_map: dict[str, set[str]] = {cid: set() for cid in concepts}
    for sc in plan_data.get("scenes", []):
        for cid in sc.get("concept_ids", []):
            if cid not in concepts:
                fail(f"Scene {sc['scene_id']} references unknown concept ID '{cid}'.")
            scene_concept_map[cid].add(sc["scene_id"])

    unmapped: list[str] = []
    invalid_refs: list[str] = []
    for cid, c in concepts.items():
        declared = set(c.get("scene_ids", []))
        planned = scene_concept_map[cid]
        for sid in declared:
            if sid not in valid_scenes:
                invalid_refs.append(f"{cid} -> {sid}")
        if not planned:
            unmapped.append(f"{cid} ({c['name']})")

    cov_missing: list[str] = []
    verified_count = 0
    if coverage_data is not None:
        cov_map = {item["concept_id"]: item for item in coverage_data.get("items", [])}
        for cid in concepts:
            if cid not in cov_map or not cov_map[cid].get("scene_ids"):
                cov_missing.append(cid)
            elif cov_map[cid].get("verified"):
                verified_count += 1

    print(f"=== Coverage Report: {args.project} ===")
    print(f"  Total concepts   : {len(concepts)}")
    print(f"  Mapped in scenes : {len(concepts) - len(unmapped)} / {len(concepts)}")
    if coverage_data is not None:
        print(f"  Verified         : {verified_count} / {len(concepts)}")

    if invalid_refs:
        fail("Invalid scene references in concepts.json: " + ", ".join(invalid_refs))
    if unmapped:
        fail("Unmapped concepts in scene-plan.json: " + ", ".join(unmapped))
    if cov_missing:
        fail("Concepts missing from coverage.json: " + ", ".join(cov_missing))

    print("[OK] All learning concepts are mapped with 0 omissions.")


if __name__ == "__main__":
    main()
