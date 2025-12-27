"""Tests for the utils module."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from singlecmdblog.utils import (
    make_asset_url,
    minify_css,
    minify_html,
    escape_html,
    bytes_ok,
)


class TestMakeAssetUrl:
    """Tests for make_asset_url function."""

    def test_none_input(self):
        """None input returns None."""
        assert make_asset_url(None, "/") is None

    def test_empty_string(self):
        """Empty string returns None."""
        assert make_asset_url("", "/") is None
        assert make_asset_url("   ", "/") is None

    def test_absolute_url(self):
        """Absolute URL is returned unchanged."""
        assert make_asset_url("https://example.com/img.jpg", "/") == "https://example.com/img.jpg"
        assert make_asset_url("http://example.com/img.jpg", "/") == "http://example.com/img.jpg"

    def test_data_url(self):
        """Data URL is returned unchanged."""
        data_url = "data:image/png;base64,abc123"
        assert make_asset_url(data_url, "/") == data_url

    def test_root_relative(self):
        """Root-relative URL is returned unchanged."""
        assert make_asset_url("/assets/img.jpg", "/") == "/assets/img.jpg"

    def test_relative_url(self):
        """Relative URL is prefixed with base URL."""
        assert make_asset_url("img.jpg", "/") == "/img.jpg"
        assert make_asset_url("assets/img.jpg", "/") == "/assets/img.jpg"
        assert make_asset_url("assets/img.jpg", "/blog/") == "/blog/assets/img.jpg"


class TestMinifyCSS:
    """Tests for minify_css function."""

    def test_remove_comments(self):
        """CSS comments are removed."""
        css = "/* comment */ .class { color: red; }"
        result = minify_css(css)
        assert "comment" not in result
        assert "color:red" in result

    def test_remove_whitespace(self):
        """Unnecessary whitespace is removed."""
        css = ".class {\n    color: red;\n    margin: 10px;\n}"
        result = minify_css(css)
        assert "\n" not in result
        assert "color:red" in result

    def test_optimize_values(self):
        """Values are optimized."""
        css = ".class { opacity: 0.5; margin: 0px; }"
        result = minify_css(css)
        assert ".5" in result
        assert ":0}" in result or ":0;" in result


class TestMinifyHTML:
    """Tests for minify_html function."""

    def test_disabled(self):
        """Disabled minification returns original."""
        html = "<p>  text  </p>"
        result = minify_html(html, enable=False)
        assert result == html

    def test_remove_whitespace_between_tags(self):
        """Whitespace between tags is removed."""
        html = "<div>   </div>   <p>   </p>"
        result = minify_html(html)
        assert ">   <" not in result

    def test_preserve_pre_content(self):
        """Content in <pre> tags is preserved."""
        html = "<pre>  code  \n  here  </pre>"
        result = minify_html(html)
        assert "  code  \n  here  " in result

    def test_preserve_code_content(self):
        """Content in <code> tags is preserved."""
        html = "<code>  let x = 1;  </code>"
        result = minify_html(html)
        assert "  let x = 1;  " in result


class TestEscapeHtml:
    """Tests for escape_html function."""

    def test_basic_escaping(self):
        """Basic HTML characters are escaped."""
        assert escape_html("<script>") == "&lt;script&gt;"
        assert escape_html("a & b") == "a &amp; b"
        assert escape_html('"quoted"') == "&quot;quoted&quot;"

    def test_safe_content(self):
        """Safe content is unchanged."""
        assert escape_html("Hello World") == "Hello World"
        assert escape_html("test@example.com") == "test@example.com"


class TestBytesOk:
    """Tests for bytes_ok function."""

    def test_small_file(self):
        """Small file is OK."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            f.write(b"small content")
            f.flush()
            path = Path(f.name)

        is_ok, size, limit = bytes_ok(path)
        assert is_ok is True
        assert size < limit

        path.unlink()

    def test_index_limit(self):
        """Index page has 14KB limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "index.html"
            path.write_bytes(b"x" * 100)

            is_ok, size, limit = bytes_ok(path)
            assert limit == 14 * 1024

    def test_article_limit(self):
        """Article pages have 30KB limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "my-post.html"
            path.write_bytes(b"x" * 100)

            is_ok, size, limit = bytes_ok(path)
            assert limit == 30 * 1024
