"""Utility functions for SingleCmdBlog."""

from __future__ import annotations

import html
import re
from pathlib import Path


def make_asset_url(url: str | None, base_url: str) -> str | None:
    """
    Convert a relative asset URL to an absolute URL.

    Args:
        url: Original URL (can be relative or absolute)
        base_url: Base URL to prepend for relative URLs

    Returns:
        Absolute URL or None if input is None/empty
    """
    if not url:
        return None

    url = url.strip()
    if not url:
        return None

    # Already absolute
    if url.startswith(("http://", "https://", "data:", "/")):
        return url

    return base_url.rstrip("/") + "/" + url.lstrip("/")


def minify_css(css: str) -> str:
    """
    Minify CSS by removing comments and unnecessary whitespace.

    Args:
        css: Original CSS content

    Returns:
        Minified CSS
    """
    # Remove comments
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)

    # Remove unnecessary whitespace
    css = re.sub(r"\s*([{}:;,])\s*", r"\1", css)
    css = re.sub(r";\s*}", "}", css)  # Remove ; before }
    css = re.sub(r"\s+", " ", css)  # Multiple spaces to one
    css = css.strip()

    # Additional optimizations
    css = re.sub(r"0\.(\d+)", r".\1", css)  # 0.5 -> .5
    css = re.sub(r":0(px|em|rem|%)", ":0", css)  # Remove units from 0

    return css


def minify_html(html_content: str, enable: bool = True) -> str:
    """
    Minify HTML while preserving whitespace-sensitive content.

    Args:
        html_content: Original HTML content
        enable: Whether to actually minify

    Returns:
        Minified HTML (or original if enable=False)
    """
    if not enable:
        return html_content

    # Protect whitespace-sensitive content
    preserved: list[str] = []

    def stash(match: re.Match[str]) -> str:
        preserved.append(match.group(0))
        return f"<!--__TB_KEEP_{len(preserved)-1}__-->"

    # Preserve <pre>, <code>, <textarea>, <script>, <style>
    result = re.sub(
        r"(?is)<(pre|code|textarea|script|style)\b.*?>.*?</\1>",
        stash,
        html_content
    )

    # Safe minification (between tags only)
    result = re.sub(r">\s+<", "><", result).strip()

    # Restore preserved content
    for i, block in enumerate(preserved):
        result = result.replace(f"<!--__TB_KEEP_{i}__-->", block)

    return result


def escape_html(text: str) -> str:
    """
    Escape HTML special characters.

    Args:
        text: Text to escape

    Returns:
        Escaped text safe for HTML
    """
    return html.escape(text)


def bytes_ok(path: Path, default_limit: int = 14 * 1024) -> tuple[bool, int, int]:
    """
    Check if a file is within size limits.

    Args:
        path: Path to the file
        default_limit: Default size limit in bytes

    Returns:
        Tuple of (is_ok, actual_size, limit)
    """
    size = path.stat().st_size

    # Limits by file type
    if path.name == "index.html":
        limit = 14 * 1024
    elif path.name.endswith(".html") and path.parent.name != "category":
        limit = 30 * 1024  # Articles can be larger
    else:
        limit = default_limit

    is_ok = size <= limit
    status = "OK" if is_ok else "WARN"
    message = f"[{status}] {path.name} = {size} bytes"
    if not is_ok:
        message += f" > {limit} bytes (recommended size exceeded)"
    print(message)

    return is_ok, size, limit


def copy_file(src: Path, dst: Path) -> None:
    """
    Copy a file, creating parent directories if needed.

    Args:
        src: Source file path
        dst: Destination file path
    """
    import shutil
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def ensure_dir(path: Path) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path

    Returns:
        The same path
    """
    path.mkdir(parents=True, exist_ok=True)
    return path


def clean_dir(path: Path) -> None:
    """
    Remove a directory and all its contents.

    Args:
        path: Directory to remove
    """
    import shutil
    if path.exists():
        shutil.rmtree(path)
        print(f"[CLEAN] Removed {path}")
