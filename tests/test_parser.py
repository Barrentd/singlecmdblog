"""Tests for the parser module."""

from __future__ import annotations

import datetime as dt
import tempfile
from pathlib import Path

import pytest

from singlecmdblog.parser import (
    parse_front_matter,
    parse_date,
    slugify,
    excerpt_from_md,
    collect_entries,
)


class TestParseFrontMatter:
    """Tests for parse_front_matter function."""

    def test_no_front_matter(self):
        """Content without front matter returns empty dict."""
        content = "# Hello World\n\nThis is a test."
        meta, body = parse_front_matter(content)
        assert meta == {}
        assert body == content

    def test_basic_front_matter(self):
        """Basic front matter is parsed correctly."""
        content = """---
title: My Post
date: 2024-01-15
author: John Doe
---

# Content here
"""
        meta, body = parse_front_matter(content)
        assert meta["title"] == "My Post"
        assert meta["date"] == "2024-01-15"
        assert meta["author"] == "John Doe"
        assert body.strip() == "# Content here"

    def test_categories_parsed_as_list(self):
        """Categories are split into a list."""
        content = """---
title: Test
categories: python, web, tutorial
---
Content
"""
        meta, body = parse_front_matter(content)
        assert meta["categories"] == ["python", "web", "tutorial"]

    def test_boolean_values(self):
        """Boolean values are parsed correctly."""
        content = """---
draft: true
page: false
featured: yes
hidden: no
---
Content
"""
        meta, body = parse_front_matter(content)
        assert meta["draft"] is True
        assert meta["page"] is False
        assert meta["featured"] is True
        assert meta["hidden"] is False

    def test_unclosed_front_matter(self):
        """Unclosed front matter returns empty dict."""
        content = """---
title: Test
author: Someone
Content without closing delimiter
"""
        meta, body = parse_front_matter(content)
        assert meta == {}
        assert body == content


class TestParseDate:
    """Tests for parse_date function."""

    def test_standard_date_format(self):
        """Standard YYYY-MM-DD format works."""
        result = parse_date("2024-01-15")
        assert result == dt.datetime(2024, 1, 15)

    def test_date_with_time(self):
        """Date with time works."""
        result = parse_date("2024-01-15 14:30")
        assert result == dt.datetime(2024, 1, 15, 14, 30)

    def test_iso_format(self):
        """ISO format with T separator works."""
        result = parse_date("2024-01-15T14:30:00")
        assert result == dt.datetime(2024, 1, 15, 14, 30, 0)

    def test_empty_string(self):
        """Empty string returns None."""
        assert parse_date("") is None

    def test_invalid_date(self):
        """Invalid date returns None."""
        assert parse_date("not-a-date") is None
        assert parse_date("2024-13-45") is None


class TestSlugify:
    """Tests for slugify function."""

    def test_basic_slugify(self):
        """Basic text is slugified correctly."""
        assert slugify("Hello World") == "hello-world"

    def test_special_characters(self):
        """Special characters are removed."""
        assert slugify("Hello! World?") == "hello-world"
        assert slugify("C++ Programming") == "c-programming"

    def test_multiple_spaces(self):
        """Multiple spaces become single dash."""
        assert slugify("Hello    World") == "hello-world"

    def test_accented_characters(self):
        """Accented characters are removed."""
        assert slugify("Café Résumé") == "caf-r-sum"

    def test_empty_result(self):
        """Empty result returns 'uncategorized'."""
        assert slugify("!!!") == "uncategorized"
        assert slugify("") == "uncategorized"


class TestExcerptFromMd:
    """Tests for excerpt_from_md function."""

    def test_basic_excerpt(self):
        """Basic paragraph is extracted."""
        md = "# Title\n\nThis is the first paragraph."
        result = excerpt_from_md(md)
        assert result == "This is the first paragraph."

    def test_skip_headings(self):
        """Headings are skipped."""
        md = "# Title\n## Subtitle\n\nActual content here."
        result = excerpt_from_md(md)
        assert result == "Actual content here."

    def test_truncation(self):
        """Long text is truncated."""
        md = "This is a very long paragraph that exceeds the limit."
        result = excerpt_from_md(md, limit=20)
        assert result == "This is a very long ..."

    def test_inline_code_removed(self):
        """Inline code backticks are removed."""
        md = "Use the `print` function to output."
        result = excerpt_from_md(md)
        assert result == "Use the print function to output."


class TestCollectEntries:
    """Tests for collect_entries function."""

    def test_collect_posts_and_pages(self):
        """Posts and pages are collected separately."""
        with tempfile.TemporaryDirectory() as tmpdir:
            content_dir = Path(tmpdir)

            # Create a post
            (content_dir / "my-post.md").write_text("""---
title: My Post
date: 2024-01-15
categories: blog
---
Post content
""")

            # Create a page
            (content_dir / "about.md").write_text("""---
title: About Me
page: true
---
Page content
""")

            posts, pages = collect_entries(content_dir)

            assert len(posts) == 1
            assert posts[0].title == "My Post"
            assert posts[0].categories == ["blog"]

            assert len(pages) == 1
            assert "about" in pages
            assert pages["about"].title == "About Me"

    def test_draft_posts_excluded_by_default(self):
        """Draft posts are excluded by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            content_dir = Path(tmpdir)

            (content_dir / "draft-post.md").write_text("""---
title: Draft Post
draft: true
---
Content
""")

            (content_dir / "published-post.md").write_text("""---
title: Published Post
---
Content
""")

            posts, pages = collect_entries(content_dir)

            assert len(posts) == 1
            assert posts[0].title == "Published Post"

    def test_draft_posts_included_when_requested(self):
        """Draft posts are included when include_drafts=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            content_dir = Path(tmpdir)

            (content_dir / "draft-post.md").write_text("""---
title: Draft Post
draft: true
---
Content
""")

            posts, pages = collect_entries(content_dir, include_drafts=True)

            assert len(posts) == 1
            assert posts[0].title == "Draft Post"
            assert posts[0].draft is True
