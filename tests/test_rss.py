"""Tests for the RSS module."""

from __future__ import annotations

from datetime import datetime

import pytest

from singlecmdblog.config import RSSConfig
from singlecmdblog.rss import generate_rss_feed, generate_atom_feed
from singlecmdblog.types import Post


def make_post(
    slug: str = "test",
    title: str = "Test Post",
    date: datetime = None,
    categories: list[str] = None,
    author: str = "",
    excerpt: str = "Test excerpt",
) -> Post:
    """Create a test post."""
    return Post(
        slug=slug,
        title=title,
        subtitle="",
        md="Test content",
        categories=categories or [],
        categories_slug=[],
        excerpt=excerpt,
        date_obj=date or datetime(2024, 1, 15),
        date_str="2024-01-15",
        thumbnail="",
        thumbnail_on_article=False,
        min_read="",
        author=author,
    )


class TestGenerateRSSFeed:
    """Tests for generate_rss_feed function."""

    def test_disabled(self):
        """Disabled RSS returns empty string."""
        config = RSSConfig(enabled=False)
        result = generate_rss_feed(
            posts=[make_post()],
            site_url="https://example.com",
            site_title="Test",
            site_description="Test",
            base_url="/",
            rss_config=config,
        )
        assert result == ""

    def test_basic_feed(self):
        """Basic RSS feed is generated."""
        config = RSSConfig(enabled=True)
        posts = [make_post(title="First Post"), make_post(title="Second Post")]

        result = generate_rss_feed(
            posts=posts,
            site_url="https://example.com",
            site_title="My Blog",
            site_description="A test blog",
            base_url="/",
            rss_config=config,
        )

        assert '<?xml version="1.0"' in result
        assert "<rss version=" in result
        assert "<channel>" in result
        assert "<title>My Blog</title>" in result
        assert "<link>https://example.com/</link>" in result
        assert "First Post" in result
        assert "Second Post" in result

    def test_post_details(self):
        """Post details are included."""
        config = RSSConfig(enabled=True)
        posts = [make_post(
            slug="my-post",
            title="My Post",
            author="John Doe",
            excerpt="This is the excerpt",
            categories=["python", "tutorial"],
        )]

        result = generate_rss_feed(
            posts=posts,
            site_url="https://example.com",
            site_title="Test",
            site_description="Test",
            base_url="/",
            rss_config=config,
        )

        assert "<title>My Post</title>" in result
        assert "https://example.com/my-post.html" in result
        assert "John Doe" in result
        assert "This is the excerpt" in result
        assert "<category>python</category>" in result
        assert "<category>tutorial</category>" in result

    def test_max_items(self):
        """Max items limit is respected."""
        config = RSSConfig(enabled=True, max_items=2)
        posts = [
            make_post(slug=f"post-{i}", title=f"Post {i}")
            for i in range(5)
        ]

        result = generate_rss_feed(
            posts=posts,
            site_url="https://example.com",
            site_title="Test",
            site_description="Test",
            base_url="/",
            rss_config=config,
        )

        assert "Post 0" in result
        assert "Post 1" in result
        assert "Post 2" not in result


class TestGenerateAtomFeed:
    """Tests for generate_atom_feed function."""

    def test_disabled(self):
        """Disabled Atom returns empty string."""
        config = RSSConfig(enabled=False)
        result = generate_atom_feed(
            posts=[make_post()],
            site_url="https://example.com",
            site_title="Test",
            site_description="Test",
            base_url="/",
            rss_config=config,
        )
        assert result == ""

    def test_basic_feed(self):
        """Basic Atom feed is generated."""
        config = RSSConfig(enabled=True)
        posts = [make_post(title="Test Post")]

        result = generate_atom_feed(
            posts=posts,
            site_url="https://example.com",
            site_title="My Blog",
            site_description="A test blog",
            base_url="/",
            rss_config=config,
        )

        assert '<?xml version="1.0"' in result
        assert "<feed xmlns=" in result
        assert "<title>My Blog</title>" in result
        assert "<entry>" in result
        assert "Test Post" in result

    def test_atom_structure(self):
        """Atom feed has correct structure."""
        config = RSSConfig(enabled=True)
        posts = [make_post(author="Jane Doe")]

        result = generate_atom_feed(
            posts=posts,
            site_url="https://example.com",
            site_title="Test",
            site_description="Test",
            base_url="/",
            rss_config=config,
        )

        assert "<id>" in result
        assert "<updated>" in result
        assert "<author>" in result
        assert "<name>Jane Doe</name>" in result
