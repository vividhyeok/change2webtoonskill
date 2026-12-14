"""Local-only HTTP server for the Studytoon webtoon viewer."""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
VIEWER_DIR = WORKSPACE_ROOT / "viewer"
LIBRARY_DIR = WORKSPACE_ROOT / "library"

mimetypes.add_type("image/webp", ".webp")


def discover_projects() -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    if not LIBRARY_DIR.exists():
        return projects
    for pdir in sorted(LIBRARY_DIR.iterdir(), key=lambda p: p.name.lower()):
        if not pdir.is_dir():
            continue
        manifest_path = pdir / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        pid = data.get("project_id", pdir.name)
        cover_rel = data.get("cover")
        projects.append(
            {
                "project_id": pid,
                "title": data.get("title", pid),
                "genre": data.get("genre", ""),
                "description": data.get("description", ""),
                "cover": f"/library/{pid}/{cover_rel}" if cover_rel else None,
                "status": data.get("status", "INITIALIZED"),
                "page_count": len(data.get("pages", [])),
                "episode_count": len(data.get("episodes", [])),
                "updated_at": data.get("updated_at", ""),
            }
        )
    projects.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return projects


def load_project_manifest(project_id: str) -> dict[str, Any] | None:
    # Prevent path traversal
    if "/" in project_id or "\\" in project_id or ".." in project_id:
        return None
    manifest_path = LIBRARY_DIR / project_id / "manifest.json"
    if not manifest_path.exists():
        return None
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if data.get("cover"):
        data["cover_url"] = f"/library/{project_id}/{data['cover']}"
    pages = data.get("pages", [])
    for page in pages:
        page["url"] = f"/library/{project_id}/{page['file']}"

    # Optionally enrich episodes with page ranges, thumbnails, and scene subtitles
    scene_titles_map: dict[str, str] = {}
    ep_scenes_map: dict[str, list[str]] = {}
    plan_path = LIBRARY_DIR / project_id / "story" / "scene-plan.json"
    if plan_path.exists():
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            for sc in plan.get("scenes", []):
                if sc.get("scene_id") and sc.get("title"):
                    scene_titles_map[sc["scene_id"]] = sc["title"]
            for ep_plan in plan.get("episodes", []):
                if ep_plan.get("episode_id"):
                    ep_scenes_map[ep_plan["episode_id"]] = ep_plan.get("scene_ids", [])
        except Exception:
            pass

    episodes = data.get("episodes", [])
    if episodes and pages:
        for i, ep in enumerate(episodes):
            start_idx = max(0, min(int(ep.get("start_page_index", 0)), len(pages) - 1))
            if i + 1 < len(episodes):
                next_start = max(start_idx + 1, min(int(episodes[i + 1].get("start_page_index", len(pages))), len(pages)))
                end_idx = next_start - 1
            else:
                end_idx = len(pages) - 1
            ep["start_page_index"] = start_idx
            ep["end_page_index"] = end_idx
            ep["page_count"] = max(1, end_idx - start_idx + 1)
            ep["thumbnail_url"] = pages[start_idx]["url"]
            sids = ep_scenes_map.get(ep.get("id", ""), [])
            ep["scene_titles"] = [scene_titles_map[sid] for sid in sids if sid in scene_titles_map]

    return data


class StudytoonHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(VIEWER_DIR), **kwargs)

    def send_json(self, payload: Any, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)

        if path == "/api/projects":
            self.send_json({"projects": discover_projects()})
            return

        if path.startswith("/api/projects/"):
            pid = path[len("/api/projects/") :].strip("/")
            data = load_project_manifest(pid)
            if data is None:
                self.send_json({"error": "Project not found"}, status=404)
            else:
                self.send_json(data)
            return

        if path.startswith("/library/"):
            rel = path[len("/library/") :]
            target = (LIBRARY_DIR / rel).resolve()
            try:
                target.relative_to(LIBRARY_DIR.resolve())
            except ValueError:
                self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
                return
            if not target.exists() or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return
            ctype, _ = mimetypes.guess_type(str(target))
            raw = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        # Serve viewer static assets (index.html, styles.css, app.js)
        super().do_GET()

    def log_message(self, format: str, *args: Any) -> None:
        # Keep console output clean and concise
        sys.stdout.write(f"[viewer] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the Studytoon local webtoon viewer.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((args.host, args.port), StudytoonHandler)
    url = f"http://{args.host}:{args.port}"
    print(f"Studytoon Viewer running at {url} (Ctrl+C to stop)")

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Studytoon Viewer...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
