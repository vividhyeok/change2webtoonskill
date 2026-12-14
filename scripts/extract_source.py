"""Extract text and visual page snapshots from source materials into chunked files."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import configure_stdio, fail, project_dir, save_json


def chunk_text(text: str, max_chars: int = 2500) -> list[str]:
    paragraphs = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    size = 0
    for para in paragraphs:
        if buf and size + len(para) + 2 > max_chars:
            chunks.append("\n\n".join(buf))
            buf = [para]
            size = len(para)
        else:
            buf.append(para)
            size += len(para) + 2
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks or ([text.strip()] if text.strip() else [])


def extract_pdf(pdf_path: Path, out_dir: Path, max_chars: int) -> dict[str, Any]:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        fail("PyMuPDF (fitz) is not installed. Run setup.bat or `pip install PyMuPDF`.")

    doc = fitz.open(pdf_path)
    pages_dir = out_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    full_sections: list[str] = []
    rendered_pages: list[str] = []
    for idx, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        full_sections.append(f"=== [{pdf_path.name} | Page {idx}] ===\n{text}")
        # Render page PNG when page has embedded images, drawings (tables/diagrams), or sparse text
        has_images = len(page.get_images(full=True)) > 0
        has_drawings = len(page.get_drawings()) > 15
        sparse_text = len(text) < 120
        if has_images or has_drawings or sparse_text:
            pix = page.get_pixmap(dpi=150)
            png_name = f"{pdf_path.stem}_page_{idx:03d}.png"
            pix.save(pages_dir / png_name)
            rendered_pages.append(f"pages/{png_name}")

    combined = "\n\n".join(full_sections)
    chunks = chunk_text(combined, max_chars=max_chars)
    chunk_files: list[str] = []
    for c_idx, content in enumerate(chunks, start=1):
        cname = f"{pdf_path.stem}_chunk_{c_idx:03d}.txt"
        (out_dir / cname).write_text(content, encoding="utf-8")
        chunk_files.append(cname)

    return {
        "file": pdf_path.name,
        "type": "pdf",
        "pages": len(doc),
        "chunks": chunk_files,
        "rendered_visual_pages": rendered_pages,
    }


def extract_docx(docx_path: Path, out_dir: Path, max_chars: int) -> dict[str, Any]:
    try:
        import docx
    except ImportError:
        fail("python-docx is not installed. Run setup.bat or `pip install python-docx`.")

    document = docx.Document(docx_path)
    parts: list[str] = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for t_idx, table in enumerate(document.tables, start=1):
        rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
        parts.append(f"[Table {t_idx}]\n" + "\n".join(rows))
    combined = "\n\n".join(parts)
    chunks = chunk_text(combined, max_chars=max_chars)
    chunk_files: list[str] = []
    for c_idx, content in enumerate(chunks, start=1):
        cname = f"{docx_path.stem}_chunk_{c_idx:03d}.txt"
        (out_dir / cname).write_text(content, encoding="utf-8")
        chunk_files.append(cname)

    return {
        "file": docx_path.name,
        "type": "docx",
        "chunks": chunk_files,
        "rendered_visual_pages": [],
    }


def extract_text_file(text_path: Path, out_dir: Path, max_chars: int) -> dict[str, Any]:
    raw = text_path.read_text(encoding="utf-8", errors="replace")
    chunks = chunk_text(raw, max_chars=max_chars)
    chunk_files: list[str] = []
    for c_idx, content in enumerate(chunks, start=1):
        cname = f"{text_path.stem}_chunk_{c_idx:03d}.txt"
        (out_dir / cname).write_text(content, encoding="utf-8")
        chunk_files.append(cname)

    return {
        "file": text_path.name,
        "type": text_path.suffix.lstrip(".").lower() or "txt",
        "chunks": chunk_files,
        "rendered_visual_pages": [],
    }


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Extract source materials into Hydrogen-friendly chunks.")
    parser.add_argument("--project", required=True, help="Project ID")
    parser.add_argument("--max-chars", type=int, default=2500, help="Max characters per text chunk")
    args = parser.parse_args()

    root = project_dir(args.project)
    source_dir = root / "source"
    if not source_dir.exists():
        fail(f"Project source directory not found: {source_dir}")

    files = sorted([p for p in source_dir.iterdir() if p.is_file()])
    if not files:
        fail(f"No source files found in {source_dir}")

    out_dir = root / "analysis" / "extracted"
    out_dir.mkdir(parents=True, exist_ok=True)

    index: list[dict[str, Any]] = []
    for fpath in files:
        ext = fpath.suffix.lower()
        if ext == ".pdf":
            info = extract_pdf(fpath, out_dir, args.max_chars)
        elif ext == ".docx":
            info = extract_docx(fpath, out_dir, args.max_chars)
        elif ext in {".txt", ".md", ".markdown", ".csv", ".json"}:
            info = extract_text_file(fpath, out_dir, args.max_chars)
        else:
            info = {
                "file": fpath.name,
                "type": ext.lstrip(".") or "unknown",
                "chunks": [],
                "rendered_visual_pages": [],
                "notes": "Unsupported text extraction format; inspect directly if image.",
            }
        index.append(info)

    save_json(out_dir / "index.json", {"project_id": args.project, "sources": index})
    print(f"[OK] Extracted {len(index)} source file(s) into {out_dir}")
    for item in index:
        print(
            f"  - {item['file']} ({item['type']}): {len(item['chunks'])} chunk(s), "
            f"{len(item['rendered_visual_pages'])} visual page(s)"
        )


if __name__ == "__main__":
    main()
