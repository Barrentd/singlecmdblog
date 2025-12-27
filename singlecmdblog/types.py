"""Type definitions for SingleCmdBlog."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TypedDict


class FrontMatter(TypedDict, total=False):
    """Front matter metadata from markdown files."""
    title: str
    subtitle: str
    date: str
    categories: list[str]
    author: str
    min_read: str
    thumbnail: str
    thumbnail_on_article: bool
    page: bool
    draft: bool


@dataclass
class Post:
    """Represents a blog post."""
    slug: str
    title: str
    subtitle: str
    md: str
    categories: list[str]
    categories_slug: list[str]
    excerpt: str
    date_obj: datetime
    date_str: str
    thumbnail: str
    thumbnail_on_article: bool
    min_read: str
    author: str
    draft: bool = False
    file_path: Path | None = None


@dataclass
class Page:
    """Represents a static page."""
    slug: str
    title: str
    md: str
    date_obj: datetime
    date_str: str
    draft: bool = False
    file_path: Path | None = None


@dataclass
class Category:
    """Represents a category with its posts."""
    name: str
    slug: str
    posts: list[Post] = field(default_factory=list)


@dataclass
class BuildResult:
    """Result of a build operation."""
    posts_count: int
    pages_count: int
    categories_count: int
    output_dir: Path
    success: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class RenderContext:
    """Context for rendering pages."""
    site_title: str
    site_title_html: str
    site_description: str
    site_url: str
    site_lang: str
    base_url: str
    nav_html: str
    favicon_url: str | None
    theme_css_url: str | None
    palette_css: str
    presentation_html: str
    default_thumb_url: str | None
