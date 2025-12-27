"""Markdown and front matter parsing for SingleCmdBlog."""

from __future__ import annotations

import datetime as dt
import importlib.util
import re
from pathlib import Path
from typing import Callable

from .types import Post, Page


def _create_markdown_engine(debug: bool = False) -> Callable[[str], str]:
    """
    Create a markdown rendering engine.

    Uses python-markdown with pymdown-extensions if available,
    falls back to a basic regex-based parser otherwise.

    Args:
        debug: Whether to print debug information

    Returns:
        A function that converts markdown to HTML
    """
    if importlib.util.find_spec("markdown"):
        if debug:
            print("[DEBUG] Markdown engine = FULL")
        import markdown

        exts = ["extra", "sane_lists", "smarty", "toc", "admonition"]
        for ext_name in (
            "pymdownx.tasklist",
            "pymdownx.tilde",
            "pymdownx.caret",
            "pymdownx.emoji",
            "pymdownx.superfences",
            "pymdownx.tabbed",
        ):
            if importlib.util.find_spec(ext_name):
                if debug:
                    print(f"[DEBUG] Found extension: {ext_name}")
                exts.append(ext_name)

        if debug:
            print(f"[DEBUG] Extensions: {exts}")

        md = markdown.Markdown(
            extensions=exts,
            extension_configs={
                "pymdownx.tasklist": {"custom_checkbox": True, "clickable_checkbox": False},
                "pymdownx.tabbed": {"alternate_style": True},
            },
            output_format="html",
        )

        def render_with_debug(text: str) -> str:
            if debug:
                print(f"[DEBUG] Input markdown length: {len(text)}")
            result = md.reset().convert(text)
            if debug:
                print(f"[DEBUG] Output HTML length: {len(result)}")
                print(f"[DEBUG] First 200 chars of HTML: {result[:200]}")
            return result

        return render_with_debug

    # Fallback: basic markdown parser
    def basic_markdown(text: str) -> str:
        """Basic markdown to HTML conversion."""
        lines = text.split("\n")
        html_lines: list[str] = []
        in_code_block = False
        code_lang = ""

        for line in lines:
            if line.startswith("```"):
                if in_code_block:
                    html_lines.append("</code></pre>")
                    in_code_block = False
                else:
                    code_lang = line[3:].strip()
                    html_lines.append(f'<pre><code class="language-{code_lang}">')
                    in_code_block = True
                continue

            if in_code_block:
                html_lines.append(line)
                continue

            # Headers
            if line.startswith("# "):
                html_lines.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("## "):
                html_lines.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("### "):
                html_lines.append(f"<h3>{line[4:]}</h3>")
            elif line.strip():
                html_lines.append(f"<p>{line}</p>")
            else:
                html_lines.append("")

        return "\n".join(html_lines)

    return basic_markdown


# Global markdown renderer
DEBUG_MARKDOWN = False
md_render = _create_markdown_engine(debug=DEBUG_MARKDOWN)


def parse_front_matter(md_content: str) -> tuple[dict[str, str | list[str] | bool], str]:
    """
    Parse YAML-like front matter from markdown content.

    Args:
        md_content: Raw markdown content with optional front matter

    Returns:
        Tuple of (metadata dict, body content)
    """
    if not md_content.startswith("---"):
        return {}, md_content

    end = md_content.find("\n---", 3)
    if end == -1:
        return {}, md_content

    head = md_content[3:end].strip()
    body = md_content[end + 4:].lstrip("\n")

    meta: dict[str, str | list[str] | bool] = {}
    for line in head.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()

            # Handle boolean values
            if value.lower() in ("true", "yes", "1"):
                meta[key] = True
            elif value.lower() in ("false", "no", "0"):
                meta[key] = False
            else:
                meta[key] = value

    # Parse categories as list
    if "categories" in meta and isinstance(meta["categories"], str):
        meta["categories"] = [c.strip() for c in meta["categories"].split(",") if c.strip()]

    return meta, body


def parse_date(date_str: str) -> dt.datetime | None:
    """
    Parse a date string into a datetime object.

    Supports multiple formats:
    - YYYY-MM-DD
    - YYYY-MM-DD HH:MM
    - YYYY-MM-DDTHH:MM
    - YYYY-MM-DDTHH:MM:SS
    - ISO 8601 format

    Args:
        date_str: Date string to parse

    Returns:
        datetime object or None if parsing fails
    """
    if not date_str:
        return None

    formats = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%dT%H:%M:%S",
    ]

    for fmt in formats:
        try:
            return dt.datetime.strptime(date_str, fmt)
        except ValueError:
            pass

    try:
        return dt.datetime.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


def slugify(text: str) -> str:
    """
    Convert text to URL-friendly slug.

    Args:
        text: Text to convert

    Returns:
        URL-friendly slug
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return re.sub(r"-{2,}", "-", text) or "uncategorized"


def excerpt_from_md(md_content: str, limit: int = 160) -> str:
    """
    Extract a plain text excerpt from markdown content.

    Args:
        md_content: Markdown content
        limit: Maximum length of excerpt

    Returns:
        Plain text excerpt
    """
    for line in md_content.splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        # Remove inline code
        text = re.sub(r"`(.+?)`", r"\1", text)
        return (text[:limit] + "...") if len(text) > limit else text
    return ""


def collect_entries(
    content_dir: Path,
    include_drafts: bool = False
) -> tuple[list[Post], dict[str, Page]]:
    """
    Collect all posts and pages from the content directory.

    Args:
        content_dir: Path to content directory
        include_drafts: Whether to include draft posts

    Returns:
        Tuple of (list of posts, dict of pages by slug)
    """
    posts: list[Post] = []
    pages: dict[str, Page] = {}

    if not content_dir.exists():
        print(f"[WARN] Content directory not found: {content_dir}")
        return posts, pages

    for file_path in sorted(content_dir.glob("*.md")):
        try:
            raw = file_path.read_text(encoding="utf-8").strip()
        except IOError as e:
            print(f"[ERROR] Failed to read {file_path}: {e}")
            continue

        meta, body = parse_front_matter(raw)

        # Check for draft
        is_draft = meta.get("draft", False) is True
        if is_draft and not include_drafts:
            print(f"[SKIP] Draft: {file_path.name}")
            continue

        # Get title
        title = meta.get("title", "")
        if not title:
            # Try to get title from first heading
            first_line = body.splitlines()[0] if body else ""
            if first_line.startswith("# "):
                title = first_line[2:].strip()
            else:
                title = file_path.stem

        subtitle = str(meta.get("subtitle", ""))

        # Check if it's a page
        page_kind = str(meta.get("page", "")).lower()
        is_page = (
            page_kind in ("about", "page", "true")
            or meta.get("page") is True
            or file_path.stem.lower() == "about"
        )

        # Parse date
        date_str = str(meta.get("date", ""))
        date_obj = parse_date(date_str)
        if date_obj is None:
            date_obj = dt.datetime.fromtimestamp(file_path.stat().st_mtime)
        formatted_date = date_obj.strftime("%Y-%m-%d")

        # Get categories
        cats = meta.get("categories", [])
        if isinstance(cats, str):
            cats = [c.strip() for c in cats.split(",") if c.strip()]

        # Thumbnail settings
        thumbnail = str(meta.get("thumbnail", ""))
        thumbnail_on_article = meta.get("thumbnail_on_article", False) is True

        # Author and reading time
        min_read = str(meta.get("min_read", ""))
        author = str(meta.get("author", ""))

        if is_page:
            pages[file_path.stem.lower()] = Page(
                slug=file_path.stem.lower(),
                title=str(title),
                md=body,
                date_obj=date_obj,
                date_str=formatted_date,
                draft=is_draft,
                file_path=file_path,
            )
        else:
            posts.append(Post(
                slug=file_path.stem,
                title=str(title),
                subtitle=subtitle,
                md=body,
                categories=cats if isinstance(cats, list) else [],
                categories_slug=[slugify(c) for c in (cats if isinstance(cats, list) else [])],
                excerpt=excerpt_from_md(body),
                date_obj=date_obj,
                date_str=formatted_date,
                thumbnail=thumbnail,
                thumbnail_on_article=thumbnail_on_article,
                min_read=min_read,
                author=author,
                draft=is_draft,
                file_path=file_path,
            ))

    return posts, pages
