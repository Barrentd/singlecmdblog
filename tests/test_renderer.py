"""Tests for the renderer module."""

from __future__ import annotations

import pytest

from singlecmdblog.renderer import (
    build_nav,
    build_social_links,
    build_presentation_section,
    render_pagination,
)


class TestBuildNav:
    """Tests for build_nav function."""

    def test_basic_nav(self):
        """Basic navigation is generated."""
        nav = build_nav(
            site_title="My Blog",
            base_url="/",
            categories_sorted=[],
            pages={},
        )
        assert "My Blog" in nav
        assert 'href="/index.html"' in nav
        assert "Home" in nav

    def test_nav_with_pages(self):
        """Pages appear in navigation."""
        pages = {
            "about": {"title": "About Me"},
            "contact": {"title": "Contact"},
        }
        nav = build_nav(
            site_title="My Blog",
            base_url="/",
            categories_sorted=[],
            pages=pages,
        )
        assert 'href="/about.html"' in nav
        assert "About Me" in nav
        assert 'href="/contact.html"' in nav
        assert "Contact" in nav

    def test_nav_with_categories(self):
        """Category dropdown is generated."""
        categories = [("Python", "python"), ("JavaScript", "javascript")]
        nav = build_nav(
            site_title="My Blog",
            base_url="/",
            categories_sorted=categories,
            pages={},
        )
        assert "categorySelect" in nav
        assert 'value="/category/python.html"' in nav
        assert "Python" in nav

    def test_nav_with_base_url(self):
        """Base URL is applied to links."""
        nav = build_nav(
            site_title="My Blog",
            base_url="/blog/",
            categories_sorted=[],
            pages={},
        )
        assert 'href="/blog/index.html"' in nav

    def test_nav_accessibility(self):
        """Navigation has proper ARIA attributes."""
        nav = build_nav(
            site_title="My Blog",
            base_url="/",
            categories_sorted=[],
            pages={},
        )
        assert 'role="navigation"' in nav
        assert 'aria-label' in nav


class TestBuildSocialLinks:
    """Tests for build_social_links function."""

    def test_empty_config(self):
        """Empty config returns empty string."""
        result = build_social_links({}, "/")
        assert result == ""

    def test_basic_links(self):
        """Social links are generated."""
        social = {
            "github": "https://github.com/test",
            "twitter": "https://twitter.com/test",
        }
        result = build_social_links(social, "/")
        assert 'href="https://github.com/test"' in result
        assert 'href="https://twitter.com/test"' in result
        assert "github.svg" in result
        assert "twitter.svg" in result

    def test_empty_values_skipped(self):
        """Empty values are skipped."""
        social = {
            "github": "https://github.com/test",
            "twitter": "",
        }
        result = build_social_links(social, "/")
        assert "github" in result
        assert "twitter" not in result

    def test_security_attributes(self):
        """Links have security attributes."""
        social = {"github": "https://github.com/test"}
        result = build_social_links(social, "/")
        assert 'target="_blank"' in result
        assert 'rel="noopener noreferrer"' in result


class TestBuildPresentationSection:
    """Tests for build_presentation_section function."""

    def test_disabled(self):
        """Disabled presentation returns empty string."""
        result = build_presentation_section(
            enabled=False,
            title="Test",
            text="Text",
            photo="photo.jpg",
            base_url="/",
        )
        assert result == ""

    def test_with_all_elements(self):
        """All elements are rendered."""
        result = build_presentation_section(
            enabled=True,
            title="Welcome",
            text="Hello world",
            photo="assets/photo.jpg",
            base_url="/",
        )
        assert "Welcome" in result
        assert "Hello world" in result
        assert "photo.jpg" in result

    def test_partial_elements(self):
        """Only provided elements are rendered."""
        result = build_presentation_section(
            enabled=True,
            title="Just Title",
            text="",
            photo="",
            base_url="/",
        )
        assert "Just Title" in result
        assert "<img" not in result


class TestRenderPagination:
    """Tests for render_pagination function."""

    def test_single_page(self):
        """Single page returns empty string."""
        result = render_pagination(1, 1, "/")
        assert result == ""

    def test_basic_pagination(self):
        """Basic pagination is rendered."""
        result = render_pagination(2, 5, "/")
        assert "pagination" in result
        assert "Previous" in result
        assert "Next" in result
        assert 'aria-current="page"' in result

    def test_first_page(self):
        """First page has no previous link."""
        result = render_pagination(1, 3, "/")
        assert "Previous" not in result
        assert "Next" in result

    def test_last_page(self):
        """Last page has no next link."""
        result = render_pagination(3, 3, "/")
        assert "Previous" in result
        assert "Next" not in result

    def test_page_links(self):
        """All page numbers are shown."""
        result = render_pagination(2, 4, "/")
        assert ">1<" in result
        assert ">2<" in result
        assert ">3<" in result
        assert ">4<" in result
