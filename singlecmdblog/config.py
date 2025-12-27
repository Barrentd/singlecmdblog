"""Configuration loading and validation for SingleCmdBlog."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    """Raised when there's a configuration error."""
    pass


@dataclass
class WebPConfig:
    """WebP conversion configuration."""
    enabled: bool = True
    quality: int = 85
    keep_originals: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WebPConfig:
        return cls(
            enabled=data.get("enabled", True),
            quality=data.get("quality", 85),
            keep_originals=data.get("keepOriginals", False),
        )


@dataclass
class RobotsTxtConfig:
    """robots.txt configuration."""
    user_agent: str = "*"
    allow: list[str] = field(default_factory=lambda: ["/"])
    disallow: list[str] = field(default_factory=list)
    crawl_delay: int | None = None
    sitemap: bool = True
    comments: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RobotsTxtConfig:
        allow = data.get("allow", ["/"])
        if isinstance(allow, str):
            allow = [allow]

        disallow = data.get("disallow", [])
        if isinstance(disallow, str):
            disallow = [disallow]

        comments = data.get("comments", [])
        if isinstance(comments, str):
            comments = [comments]

        return cls(
            user_agent=data.get("userAgent", "*"),
            allow=allow,
            disallow=disallow,
            crawl_delay=data.get("crawlDelay"),
            sitemap=data.get("sitemap", True),
            comments=comments,
        )


@dataclass
class PresentationConfig:
    """Header presentation configuration."""
    enabled: bool = False
    title: str = ""
    text: str = ""
    photo: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PresentationConfig:
        return cls(
            enabled=data.get("enabled", False),
            title=data.get("title", ""),
            text=data.get("text", ""),
            photo=data.get("photo", ""),
        )


@dataclass
class PaginationConfig:
    """Pagination configuration."""
    enabled: bool = False
    posts_per_page: int = 10

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PaginationConfig:
        return cls(
            enabled=data.get("enabled", False),
            posts_per_page=data.get("postsPerPage", 10),
        )


@dataclass
class SearchConfig:
    """Search configuration."""
    enabled: bool = False
    placeholder: str = "Search posts..."

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SearchConfig:
        return cls(
            enabled=data.get("enabled", False),
            placeholder=data.get("placeholder", "Search posts..."),
        )


@dataclass
class RSSConfig:
    """RSS feed configuration."""
    enabled: bool = True
    title: str = ""
    description: str = ""
    max_items: int = 20

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RSSConfig:
        return cls(
            enabled=data.get("enabled", True),
            title=data.get("title", ""),
            description=data.get("description", ""),
            max_items=data.get("maxItems", 20),
        )


@dataclass
class PaletteConfig:
    """Color palette configuration."""
    bg: str = "#fff"
    fg: str = "#111"
    muted: str = "#666"
    link: str = "#0a6cff"
    accent: str = "#3b82f6"
    card: str = "#f8fafc"
    card_border: str = "#e5e7eb"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PaletteConfig:
        return cls(
            bg=data.get("bg", "#fff"),
            fg=data.get("fg", "#111"),
            muted=data.get("muted", "#666"),
            link=data.get("link", "#0a6cff"),
            accent=data.get("accent", "#3b82f6"),
            card=data.get("card", "#f8fafc"),
            card_border=data.get("cardBorder", "#e5e7eb"),
        )


@dataclass
class SiteConfig:
    """Main site configuration."""
    title: str = "singlecmdblog"
    site_title: str = ""
    site_url: str = ""
    description: str = ""
    lang: str = "en"
    favicon: str = ""
    default_thumbnail: str = ""
    theme: str = ""

    # Sub-configurations
    webp: WebPConfig = field(default_factory=WebPConfig)
    robots_txt: RobotsTxtConfig = field(default_factory=RobotsTxtConfig)
    presentation: PresentationConfig = field(default_factory=PresentationConfig)
    pagination: PaginationConfig = field(default_factory=PaginationConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    rss: RSSConfig = field(default_factory=RSSConfig)
    palette: PaletteConfig | None = None
    palette_dark: PaletteConfig | None = None
    social: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.site_title:
            self.site_title = self.title

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SiteConfig:
        """Create SiteConfig from dictionary."""
        return cls(
            title=data.get("title", "singlecmdblog"),
            site_title=data.get("site_title", data.get("title", "")),
            site_url=data.get("siteUrl", ""),
            description=data.get("description", ""),
            lang=data.get("lang", "en"),
            favicon=data.get("favicon", ""),
            default_thumbnail=data.get("defaultThumbnail", ""),
            theme=data.get("theme", ""),
            webp=WebPConfig.from_dict(data.get("webp", {})),
            robots_txt=RobotsTxtConfig.from_dict(data.get("robotsTxt", {})),
            presentation=PresentationConfig.from_dict(data.get("presentation", {})),
            pagination=PaginationConfig.from_dict(data.get("pagination", {})),
            search=SearchConfig.from_dict(data.get("search", {})),
            rss=RSSConfig.from_dict(data.get("rss", {})),
            palette=PaletteConfig.from_dict(data["palette"]) if "palette" in data else None,
            palette_dark=PaletteConfig.from_dict(data["paletteDark"]) if "paletteDark" in data else None,
            social=data.get("social", {}),
        )

    def validate(self) -> list[str]:
        """Validate configuration and return list of errors."""
        errors: list[str] = []

        if not self.title:
            errors.append("Site title is required")

        if self.webp.quality < 1 or self.webp.quality > 100:
            errors.append("WebP quality must be between 1 and 100")

        if self.pagination.posts_per_page < 1:
            errors.append("Posts per page must be at least 1")

        if self.rss.max_items < 1:
            errors.append("RSS max items must be at least 1")

        return errors


def load_config(path: Path) -> SiteConfig:
    """
    Load site configuration from a JSON file.

    Args:
        path: Path to the site.json file

    Returns:
        SiteConfig object

    Raises:
        ConfigError: If the file cannot be read or parsed
    """
    if not path.exists():
        print(f"[WARN] Config file not found: {path}, using defaults")
        return SiteConfig()

    try:
        content = path.read_text(encoding="utf-8")
    except IOError as e:
        raise ConfigError(f"Failed to read config file {path}: {e}") from e

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON in config file {path}: {e}") from e

    if not isinstance(data, dict):
        raise ConfigError(f"Config file must contain a JSON object, got {type(data).__name__}")

    config = SiteConfig.from_dict(data)

    errors = config.validate()
    if errors:
        for error in errors:
            print(f"[WARN] Config validation: {error}")

    return config
