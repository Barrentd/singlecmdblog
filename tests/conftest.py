"""Pytest configuration and fixtures."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_content_dir(temp_dir: Path) -> Path:
    """Create a sample content directory with test files."""
    content_dir = temp_dir / "content"
    content_dir.mkdir()

    # Create sample post
    (content_dir / "hello-world.md").write_text("""---
title: Hello World
date: 2024-01-15
categories: blog, test
author: Test Author
---

# Hello World

This is a test post with some content.
""")

    # Create sample page
    (content_dir / "about.md").write_text("""---
title: About
page: true
---

# About This Site

This is the about page.
""")

    # Create draft post
    (content_dir / "draft-post.md").write_text("""---
title: Draft Post
draft: true
---

This is a draft that should not be published.
""")

    return content_dir


@pytest.fixture
def sample_config(temp_dir: Path) -> Path:
    """Create a sample site.json config file."""
    import json

    config_path = temp_dir / "site.json"
    config_path.write_text(json.dumps({
        "title": "Test Blog",
        "site_title": "Test Blog - Full Title",
        "siteUrl": "https://test.example.com",
        "description": "A test blog for testing",
        "lang": "en",
        "favicon": "assets/favicon.ico",
        "webp": {"enabled": False},
        "pagination": {"enabled": False},
        "search": {"enabled": False},
        "rss": {"enabled": True},
    }))

    return config_path


@pytest.fixture
def sample_public_dir(temp_dir: Path) -> Path:
    """Create a sample public directory with assets."""
    public_dir = temp_dir / "public"
    public_dir.mkdir()

    # Create themes directory
    themes_dir = public_dir / "themes"
    themes_dir.mkdir()
    (themes_dir / "default.css").write_text("""
/* Default theme */
:root {
    --bg: #fff;
    --fg: #111;
}
""")

    # Create icons directory
    icons_dir = public_dir / "icons"
    icons_dir.mkdir()
    (icons_dir / "github.svg").write_text('<svg></svg>')

    return public_dir
