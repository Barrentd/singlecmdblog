"""Tests for the config module."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from singlecmdblog.config import (
    SiteConfig,
    WebPConfig,
    RobotsTxtConfig,
    PresentationConfig,
    PaginationConfig,
    SearchConfig,
    RSSConfig,
    PaletteConfig,
    load_config,
    ConfigError,
)


class TestWebPConfig:
    """Tests for WebPConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = WebPConfig()
        assert config.enabled is True
        assert config.quality == 85
        assert config.keep_originals is False

    def test_from_dict(self):
        """from_dict parses correctly."""
        data = {"enabled": False, "quality": 75, "keepOriginals": True}
        config = WebPConfig.from_dict(data)
        assert config.enabled is False
        assert config.quality == 75
        assert config.keep_originals is True


class TestRobotsTxtConfig:
    """Tests for RobotsTxtConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = RobotsTxtConfig()
        assert config.user_agent == "*"
        assert config.allow == ["/"]
        assert config.disallow == []
        assert config.sitemap is True

    def test_from_dict_with_lists(self):
        """from_dict handles list values."""
        data = {
            "userAgent": "Googlebot",
            "allow": ["/public/", "/blog/"],
            "disallow": ["/admin/", "/private/"],
        }
        config = RobotsTxtConfig.from_dict(data)
        assert config.user_agent == "Googlebot"
        assert config.allow == ["/public/", "/blog/"]
        assert config.disallow == ["/admin/", "/private/"]

    def test_from_dict_with_strings(self):
        """from_dict handles string values by converting to list."""
        data = {"allow": "/", "disallow": "/admin/"}
        config = RobotsTxtConfig.from_dict(data)
        assert config.allow == ["/"]
        assert config.disallow == ["/admin/"]


class TestPaginationConfig:
    """Tests for PaginationConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = PaginationConfig()
        assert config.enabled is False
        assert config.posts_per_page == 10

    def test_from_dict(self):
        """from_dict parses correctly."""
        data = {"enabled": True, "postsPerPage": 5}
        config = PaginationConfig.from_dict(data)
        assert config.enabled is True
        assert config.posts_per_page == 5


class TestSearchConfig:
    """Tests for SearchConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = SearchConfig()
        assert config.enabled is False
        assert config.placeholder == "Search posts..."

    def test_from_dict(self):
        """from_dict parses correctly."""
        data = {"enabled": True, "placeholder": "Find articles..."}
        config = SearchConfig.from_dict(data)
        assert config.enabled is True
        assert config.placeholder == "Find articles..."


class TestRSSConfig:
    """Tests for RSSConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = RSSConfig()
        assert config.enabled is True
        assert config.max_items == 20

    def test_from_dict(self):
        """from_dict parses correctly."""
        data = {"enabled": False, "title": "My Feed", "maxItems": 10}
        config = RSSConfig.from_dict(data)
        assert config.enabled is False
        assert config.title == "My Feed"
        assert config.max_items == 10


class TestSiteConfig:
    """Tests for SiteConfig."""

    def test_defaults(self):
        """Default values are correct."""
        config = SiteConfig()
        assert config.title == "singlecmdblog"
        assert config.lang == "en"
        assert isinstance(config.webp, WebPConfig)
        assert isinstance(config.rss, RSSConfig)

    def test_from_dict_full(self):
        """from_dict parses a complete config."""
        data = {
            "title": "My Blog",
            "site_title": "My Awesome Blog",
            "siteUrl": "https://example.com",
            "description": "A test blog",
            "lang": "fr",
            "favicon": "assets/favicon.ico",
            "webp": {"enabled": True, "quality": 90},
            "pagination": {"enabled": True, "postsPerPage": 5},
            "search": {"enabled": True},
            "social": {"github": "https://github.com/test"},
        }
        config = SiteConfig.from_dict(data)

        assert config.title == "My Blog"
        assert config.site_title == "My Awesome Blog"
        assert config.site_url == "https://example.com"
        assert config.lang == "fr"
        assert config.webp.quality == 90
        assert config.pagination.enabled is True
        assert config.pagination.posts_per_page == 5
        assert config.search.enabled is True
        assert config.social["github"] == "https://github.com/test"

    def test_validate_success(self):
        """Validation passes for valid config."""
        config = SiteConfig(title="My Blog")
        errors = config.validate()
        assert errors == []

    def test_validate_errors(self):
        """Validation catches invalid values."""
        config = SiteConfig(
            title="",
            webp=WebPConfig(quality=150),
            pagination=PaginationConfig(posts_per_page=0),
            rss=RSSConfig(max_items=0),
        )
        errors = config.validate()
        assert len(errors) == 4
        assert any("title" in e.lower() for e in errors)
        assert any("quality" in e.lower() for e in errors)


class TestLoadConfig:
    """Tests for load_config function."""

    def test_load_valid_config(self):
        """Valid config file loads correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "site.json"
            config_path.write_text(json.dumps({
                "title": "Test Blog",
                "siteUrl": "https://test.com",
            }))

            config = load_config(config_path)

            assert config.title == "Test Blog"
            assert config.site_url == "https://test.com"

    def test_load_missing_file(self):
        """Missing file returns defaults."""
        config = load_config(Path("/nonexistent/site.json"))
        assert config.title == "singlecmdblog"

    def test_load_invalid_json(self):
        """Invalid JSON raises ConfigError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "site.json"
            config_path.write_text("not valid json {{{")

            with pytest.raises(ConfigError) as exc_info:
                load_config(config_path)

            assert "Invalid JSON" in str(exc_info.value)

    def test_load_non_object_json(self):
        """Non-object JSON raises ConfigError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "site.json"
            config_path.write_text('["an", "array"]')

            with pytest.raises(ConfigError) as exc_info:
                load_config(config_path)

            assert "JSON object" in str(exc_info.value)
