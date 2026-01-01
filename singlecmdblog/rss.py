"""RSS/Atom feed generation for SingleCmdBlog."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from .utils import escape_html

if TYPE_CHECKING:
    from .config import RSSConfig
    from .types import Post


def generate_rss_feed(
    posts: list["Post"],
    site_url: str,
    site_title: str,
    site_description: str,
    base_url: str,
    rss_config: "RSSConfig",
    language: str = "en"
) -> str:
    """
    Generate an RSS 2.0 feed.

    Args:
        posts: List of posts (should be sorted by date, newest first)
        site_url: Base site URL
        site_title: Site title
        site_description: Site description
        base_url: Base URL path
        rss_config: RSS configuration
        language: Language code

    Returns:
        RSS XML content
    """
    if not rss_config.enabled:
        return ""

    site_url = site_url.rstrip("/")
    base_path = base_url.rstrip("/")

    # Use config overrides or defaults
    feed_title = rss_config.title or site_title
    feed_description = rss_config.description or site_description or f"RSS feed for {site_title}"

    # Limit posts
    feed_posts = posts[:rss_config.max_items]

    # Build date (now)
    build_date = datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")
    pub_date = feed_posts[0].date_obj.strftime("%a, %d %b %Y %H:%M:%S +0000") if feed_posts else build_date

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">',
        "  <channel>",
        f"    <title>{escape_html(feed_title)}</title>",
        f"    <link>{site_url}{base_path}/</link>",
        f"    <description>{escape_html(feed_description)}</description>",
        f"    <language>{escape_html(language)}</language>",
        f"    <lastBuildDate>{build_date}</lastBuildDate>",
        f"    <pubDate>{pub_date}</pubDate>",
        f'    <atom:link href="{site_url}{base_path}/feed.xml" rel="self" type="application/rss+xml"/>',
        "    <generator>SingleCmdBlog</generator>",
    ]

    for post in feed_posts:
        post_url = f"{site_url}{base_path}/{post.slug}.html"
        post_date = post.date_obj.strftime("%a, %d %b %Y %H:%M:%S +0000")

        lines.append("    <item>")
        lines.append(f"      <title>{escape_html(post.title)}</title>")
        lines.append(f"      <link>{post_url}</link>")
        lines.append(f"      <guid isPermaLink=\"true\">{post_url}</guid>")
        lines.append(f"      <pubDate>{post_date}</pubDate>")

        if post.author:
            lines.append(f"      <author>{escape_html(post.author)}</author>")

        if post.excerpt:
            lines.append(f"      <description>{escape_html(post.excerpt)}</description>")

        for category in post.categories:
            lines.append(f"      <category>{escape_html(category)}</category>")

        lines.append("    </item>")

    lines.append("  </channel>")
    lines.append("</rss>")

    return "\n".join(lines)


def generate_atom_feed(
    posts: list["Post"],
    site_url: str,
    site_title: str,
    site_description: str,
    base_url: str,
    rss_config: "RSSConfig",
    language: str = "en"
) -> str:
    """
    Generate an Atom 1.0 feed.

    Args:
        posts: List of posts (should be sorted by date, newest first)
        site_url: Base site URL
        site_title: Site title
        site_description: Site description
        base_url: Base URL path
        rss_config: RSS configuration
        language: Language code

    Returns:
        Atom XML content
    """
    if not rss_config.enabled:
        return ""

    site_url = site_url.rstrip("/")
    base_path = base_url.rstrip("/")

    feed_title = rss_config.title or site_title
    feed_description = rss_config.description or site_description or f"Feed for {site_title}"

    feed_posts = posts[:rss_config.max_items]

    updated = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    feed_id = f"{site_url}{base_path}/"

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="' + escape_html(language) + '">',
        f"  <title>{escape_html(feed_title)}</title>",
        f"  <subtitle>{escape_html(feed_description)}</subtitle>",
        f'  <link href="{site_url}{base_path}/" rel="alternate"/>',
        f'  <link href="{site_url}{base_path}/atom.xml" rel="self"/>',
        f"  <id>{feed_id}</id>",
        f"  <updated>{updated}</updated>",
        "  <generator>SingleCmdBlog</generator>",
    ]

    for post in feed_posts:
        post_url = f"{site_url}{base_path}/{post.slug}.html"
        post_updated = post.date_obj.strftime("%Y-%m-%dT%H:%M:%SZ")

        lines.append("  <entry>")
        lines.append(f"    <title>{escape_html(post.title)}</title>")
        lines.append(f'    <link href="{post_url}" rel="alternate"/>')
        lines.append(f"    <id>{post_url}</id>")
        lines.append(f"    <updated>{post_updated}</updated>")
        lines.append(f"    <published>{post_updated}</published>")

        if post.author:
            lines.append("    <author>")
            lines.append(f"      <name>{escape_html(post.author)}</name>")
            lines.append("    </author>")

        if post.excerpt:
            lines.append(f"    <summary>{escape_html(post.excerpt)}</summary>")

        for category in post.categories:
            lines.append(f'    <category term="{escape_html(category)}"/>')

        lines.append("  </entry>")

    lines.append("</feed>")

    return "\n".join(lines)
