"""Sitemap and robots.txt generation for SingleCmdBlog."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .utils import escape_html

if TYPE_CHECKING:
    from .config import RobotsTxtConfig
    from .types import Post, Page, Category


def generate_sitemap(
    site_url: str,
    posts: list["Post"],
    pages: dict[str, "Page"],
    categories: dict[str, "Category"],
    base_url: str
) -> str:
    """
    Generate a sitemap.xml file.

    Args:
        site_url: Base site URL (e.g., https://example.com)
        posts: List of posts
        pages: Dictionary of pages
        categories: Dictionary of categories
        base_url: Base URL path (e.g., / or /blog/)

    Returns:
        XML content for sitemap
    """
    site_url = site_url.rstrip("/")
    base_path = base_url.rstrip("/")

    entries: list[dict[str, str | None]] = []

    # Home page - highest priority
    entries.append({
        "loc": f"{site_url}{base_path}/",
        "lastmod": posts[0].date_obj.strftime("%Y-%m-%d") if posts else None,
        "changefreq": "daily",
        "priority": "1.0",
    })

    # Posts - high priority
    for post in posts:
        entries.append({
            "loc": f"{site_url}{base_path}/{post.slug}.html",
            "lastmod": post.date_obj.strftime("%Y-%m-%d"),
            "changefreq": "monthly",
            "priority": "0.8",
        })

    # Static pages - medium priority
    for slug, page in pages.items():
        entries.append({
            "loc": f"{site_url}{base_path}/{slug}.html",
            "lastmod": page.date_obj.strftime("%Y-%m-%d"),
            "changefreq": "yearly",
            "priority": "0.6",
        })

    # Category pages - lower priority
    for cat_slug, category in categories.items():
        if category.posts:
            latest_post = max(category.posts, key=lambda p: p.date_obj)
            entries.append({
                "loc": f"{site_url}{base_path}/category/{cat_slug}.html",
                "lastmod": latest_post.date_obj.strftime("%Y-%m-%d"),
                "changefreq": "weekly",
                "priority": "0.4",
            })

    # Build XML
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]

    for entry in entries:
        lines.append("  <url>")
        lines.append(f'    <loc>{escape_html(entry["loc"] or "")}</loc>')

        if entry.get("lastmod"):
            lines.append(f'    <lastmod>{entry["lastmod"]}</lastmod>')
        if entry.get("changefreq"):
            lines.append(f'    <changefreq>{entry["changefreq"]}</changefreq>')
        if entry.get("priority"):
            lines.append(f'    <priority>{entry["priority"]}</priority>')

        lines.append("  </url>")

    lines.append("</urlset>")

    return "\n".join(lines)


def generate_robots_txt(
    robots_config: "RobotsTxtConfig",
    site_url: str,
    base_url: str
) -> str:
    """
    Generate a robots.txt file.

    Args:
        robots_config: Robots.txt configuration
        site_url: Base site URL
        base_url: Base URL path

    Returns:
        robots.txt content
    """
    lines: list[str] = []

    # Add comments first
    for comment in robots_config.comments:
        lines.append(f"# {comment}")

    if lines:
        lines.append("")

    # User-Agent
    lines.append(f"User-agent: {robots_config.user_agent}")

    # Allow rules
    for rule in robots_config.allow:
        lines.append(f"Allow: {rule}")

    # Disallow rules
    for rule in robots_config.disallow:
        lines.append(f"Disallow: {rule}")

    # Crawl-delay
    if robots_config.crawl_delay is not None:
        lines.append(f"Crawl-delay: {robots_config.crawl_delay}")

    # Sitemap
    if robots_config.sitemap and site_url:
        lines.append("")
        sitemap_url = f"{site_url.rstrip('/')}{base_url.rstrip('/')}/sitemap.xml"
        lines.append(f"Sitemap: {sitemap_url}")

    return "\n".join(lines)
