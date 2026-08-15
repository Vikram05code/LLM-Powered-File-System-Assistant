"""
Core file-system tools for the LLM-Powered File System Assistant.

The module intentionally keeps file operations independent from the LLM layer.
This makes the tools easy to test and also demonstrates the separation between
tool implementation and model/tool orchestration.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
import re

SUPPORTED_READ_EXTENSIONS = {".pdf", ".txt", ".docx"}


def _metadata(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "name": path.name,
        "path": str(path),
        "extension": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "modified_date": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
    }


def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    return "\n".join(pages).strip()


def _extract_docx(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    return "\n".join(p.text for p in document.paragraphs).strip()


def read_file(filepath: str) -> dict:
    """Read a PDF, TXT, or DOCX file and return content plus metadata."""
    try:
        path = Path(filepath)

        if not path.exists():
            return {"success": False, "error": f"File not found: {filepath}"}
        if not path.is_file():
            return {"success": False, "error": f"Not a file: {filepath}"}

        extension = path.suffix.lower()
        if extension not in SUPPORTED_READ_EXTENSIONS:
            return {
                "success": False,
                "error": (
                    f"Unsupported file type '{extension}'. "
                    f"Supported types: {sorted(SUPPORTED_READ_EXTENSIONS)}"
                ),
            }

        if extension == ".pdf":
            content = _extract_pdf(path)
        elif extension == ".docx":
            content = _extract_docx(path)
        else:
            content = path.read_text(encoding="utf-8", errors="replace")

        return {
            "success": True,
            "content": content,
            "metadata": _metadata(path),
            "character_count": len(content),
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Could not read '{filepath}': {type(exc).__name__}: {exc}",
        }


def list_files(directory: str, extension: str | None = None) -> list:
    """List files in a directory, optionally filtering by extension."""
    try:
        path = Path(directory)

        if not path.exists():
            return [{"success": False, "error": f"Directory not found: {directory}"}]
        if not path.is_dir():
            return [{"success": False, "error": f"Not a directory: {directory}"}]

        normalized_extension = None
        if extension:
            normalized_extension = extension.lower()
            if not normalized_extension.startswith("."):
                normalized_extension = "." + normalized_extension

        results = []
        for item in sorted(path.iterdir(), key=lambda p: p.name.lower()):
            if not item.is_file():
                continue
            if normalized_extension and item.suffix.lower() != normalized_extension:
                continue
            results.append(_metadata(item))

        return results

    except Exception as exc:
        return [{"success": False, "error": f"Could not list '{directory}': {type(exc).__name__}: {exc}"}]


def write_file(filepath: str, content: str) -> dict:
    """Write text content to a file, creating parent directories if needed."""
    try:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "message": f"File written successfully: {path}",
            "metadata": _metadata(path),
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Could not write '{filepath}': {type(exc).__name__}: {exc}",
        }


def search_in_file(filepath: str, keyword: str) -> dict:
    """Case-insensitively find a keyword and return matching lines with context."""
    try:
        if not keyword.strip():
            return {"success": False, "error": "Keyword cannot be empty."}

        result = read_file(filepath)
        if not result.get("success"):
            return result

        content = result["content"]
        lines = content.splitlines() or [content]
        needle = keyword.casefold()
        matches = []

        for index, line in enumerate(lines):
            if needle in line.casefold():
                start = max(0, index - 1)
                end = min(len(lines), index + 2)
                context = "\n".join(lines[start:end])

                matches.append({
                    "line_number": index + 1,
                    "line": line,
                    "context": context,
                })

        return {
            "success": True,
            "filepath": filepath,
            "keyword": keyword,
            "match_count": len(matches),
            "matches": matches,
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Could not search '{filepath}': {type(exc).__name__}: {exc}",
        }


TOOL_FUNCTIONS = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}
