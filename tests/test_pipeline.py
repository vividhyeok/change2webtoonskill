"""Automated tests for Studytoon scripts and local viewer discovery."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

WORKSPACE = Path(__file__).resolve().parent.parent
SCRIPTS = WORKSPACE / "scripts"
LIBRARY = WORKSPACE / "library"


def run_script(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(SCRIPTS / script_name), *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)


class TestStudytoonPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.pid = "unit-test-temp-proj"
        self.proj_dir = LIBRARY / self.pid
        if self.proj_dir.exists():
            shutil.rmtree(self.proj_dir)
        self.tmp = Path(tempfile.mkdtemp(prefix="studytoon_test_"))
        self.src_file = self.tmp / "lesson.md"
        self.src_file.write_text("# Test Lesson\n\nConcept A: Alpha rule.\n", encoding="utf-8")

    def tearDown(self) -> None:
        if self.proj_dir.exists():
            shutil.rmtree(self.proj_dir)
        if self.tmp.exists():
            shutil.rmtree(self.tmp)

    def test_end_to_end_scripts_and_pause_resume(self) -> None:
        # 1. Init & extract
        r = run_script("init_project.py", "--id", self.pid, "--title", "테스트 웹툰", "--source", str(self.src_file))
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run_script("extract_source.py", "--project", self.pid)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.proj_dir / "analysis" / "extracted" / "index.json").exists())

        # 2. Concepts, scene plan, coverage & validation
        concepts = {
            "project_id": self.pid,
            "sources": [{"file": "lesson.md", "type": "md", "pages": 1}],
            "ambiguities": [],
            "concepts": [
                {
                    "id": "C001",
                    "name": "Alpha Rule",
                    "exact_content": "Alpha rule applies under condition X.",
                    "source_quote": "Concept A: Alpha rule.",
                    "source_location": "lesson.md §1",
                    "conditions": ["X"],
                    "exceptions": [],
                    "examples": [],
                    "prerequisites": [],
                    "scene_ids": ["0001"],
                    "status": "PLANNED",
                }
            ],
        }
        (self.proj_dir / "analysis" / "concepts.json").write_text(
            json.dumps(concepts, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        plan = {
            "project_id": self.pid,
            "title": "테스트 웹툰",
            "genre": "드라마",
            "logline": "테스트 로그라인",
            "scenes": [
                {
                    "scene_id": "0001",
                    "title": "첫 장면",
                    "role": "발단",
                    "summary": "요약",
                    "location": "사무실",
                    "time": "오후",
                    "characters": ["hero"],
                    "concept_ids": ["C001"],
                    "entry_condition": "시작",
                    "exit_condition": "종료",
                }
            ],
        }
        (self.proj_dir / "story" / "scene-plan.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        cov = {
            "project_id": self.pid,
            "total_concepts": 1,
            "mapped_concepts": 1,
            "verified_concepts": 0,
            "unmapped_ids": [],
            "items": [
                {
                    "concept_id": "C001",
                    "scene_ids": ["0001"],
                    "delivery_mechanism": "사건",
                    "verified": False,
                }
            ],
        }
        (self.proj_dir / "analysis" / "coverage.json").write_text(
            json.dumps(cov, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        self.assertEqual(run_script("validate_json.py", "--schema", "concepts", "--file", str(self.proj_dir / "analysis" / "concepts.json")).returncode, 0)
        self.assertEqual(run_script("validate_json.py", "--schema", "scene-plan", "--file", str(self.proj_dir / "story" / "scene-plan.json")).returncode, 0)
        self.assertEqual(run_script("check_coverage.py", "--project", self.pid).returncode, 0)

        # 3. Pause (BLOCKED) & Resume verification
        r = run_script("state_manager.py", "set-stage", "--project", self.pid, "--stage", "STORY_PLANNED", "--next-scene", "0001")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run_script("state_manager.py", "set-stage", "--project", self.pid, "--stage", "BLOCKED", "--error", "Simulated interruption", "--next-action", "Resume scene 0001")
        self.assertEqual(r.returncode, 0, r.stderr)
        st = json.loads((self.proj_dir / "production-state.json").read_text(encoding="utf-8"))
        self.assertEqual(st["stage"], "BLOCKED")
        self.assertEqual(st["last_error"], "Simulated interruption")

        # Resume by setting scene status
        r = run_script("state_manager.py", "set-scene", "--project", self.pid, "--scene", "0001", "--status", "REVIEWED")
        self.assertEqual(r.returncode, 0, r.stderr)
        st = json.loads((self.proj_dir / "production-state.json").read_text(encoding="utf-8"))
        self.assertEqual(st["scenes"]["0001"], "REVIEWED")
        self.assertEqual(st["last_completed_scene"], "0001")

        # 4. Assemble, letter, slice & publish
        img1 = self.tmp / "p1.png"
        img2 = self.tmp / "p2.png"
        Image.new("RGB", (600, 900), (240, 240, 250)).save(img1)
        Image.new("RGB", (600, 900), (250, 240, 240)).save(img2)

        assembled = self.tmp / "assembled.png"
        r = run_script("assemble_strip.py", "--inputs", str(img1), str(img2), "--output", str(assembled), "--width", "800", "--gutter", "80")
        self.assertEqual(r.returncode, 0, r.stderr)

        letter_spec = self.tmp / "letter.json"
        letter_spec.write_text(
            json.dumps({"items": [{"box": [60, 60, 320, 120], "type": "speech", "text": "테스트 한국어 대사"}]}, ensure_ascii=False),
            encoding="utf-8",
        )
        final_dir = self.proj_dir / "scenes" / "0001" / "final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_img = final_dir / "strip_01.png"
        r = run_script("letter_image.py", "--input", str(assembled), "--spec", str(letter_spec), "--output", str(final_img))
        self.assertEqual(r.returncode, 0, r.stderr)

        r = run_script("slice_and_publish.py", "--project", self.pid, "--width", "800", "--max-height", "1200")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run_script("verify_images.py", "--project", self.pid, "--expected-width", "800")
        self.assertEqual(r.returncode, 0, r.stderr)

        manifest = json.loads((self.proj_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(manifest["pages"]), 2)
        for p in manifest["pages"]:
            self.assertEqual(p["width"], 800)


if __name__ == "__main__":
    unittest.main()
