"""Command-line interface for SingleCmdBlog."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CLIArgs:
    """Parsed command-line arguments."""
    content: Path
    public: Path
    out: Path
    site: Path
    base_url: str
    max_bytes: int
    serve: bool
    host: str
    port: int
    theme_css: str
    webp_quality: int
    keep_originals: bool
    no_webp: bool
    watch: bool
    clean: bool
    verbose: bool
    include_drafts: bool


def parse_args(args: list[str] | None = None) -> CLIArgs:
    """
    Parse command-line arguments.

    Args:
        args: List of arguments (uses sys.argv if None)

    Returns:
        Parsed arguments as CLIArgs dataclass
    """
    parser = argparse.ArgumentParser(
        prog="singlecmdblog",
        description="SingleCmdBlog - A lightweight static blog generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  singlecmdblog                    Build the site
  singlecmdblog --serve            Build and serve locally
  singlecmdblog --serve --watch    Serve with hot reload
  singlecmdblog --clean            Clean output and rebuild
  singlecmdblog --include-drafts   Include draft posts

For more information, visit: https://github.com/barrentd/singlecmdblog
        """,
    )

    # Directory options
    parser.add_argument(
        "--content",
        default="content",
        help="Content directory containing markdown files (default: content)",
    )
    parser.add_argument(
        "--public",
        default="public",
        help="Static assets directory served at /assets/ (default: public)",
    )
    parser.add_argument(
        "--out",
        default="build",
        help="Output directory for generated site (default: build)",
    )
    parser.add_argument(
        "--site",
        default="site.json",
        help="Site configuration file (default: site.json)",
    )

    # URL options
    parser.add_argument(
        "--base-url",
        default="/",
        help="Base URL for the site (default: /)",
    )

    # Size limits
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=14 * 1024,
        help="Size budget per HTML file in bytes (default: 14336)",
    )

    # Server options
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start development server (serves from memory)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Development server host (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Development server port (default: 8080)",
    )

    # Theme options
    parser.add_argument(
        "--theme-css",
        default="assets/css/theme.css",
        help="URL of the theme CSS file (default: assets/css/theme.css)",
    )

    # Image options
    parser.add_argument(
        "--webp-quality",
        type=int,
        default=85,
        help="WebP conversion quality 1-100 (default: 85)",
    )
    parser.add_argument(
        "--keep-originals",
        action="store_true",
        help="Keep original images alongside WebP versions",
    )
    parser.add_argument(
        "--no-webp",
        action="store_true",
        help="Disable WebP conversion",
    )

    # Development options
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch for file changes and rebuild (requires --serve)",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean output directory before building",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output",
    )

    # Content options
    parser.add_argument(
        "--include-drafts",
        action="store_true",
        help="Include draft posts in the build",
    )

    parsed = parser.parse_args(args)

    # Convert to absolute paths
    cwd = Path.cwd()

    return CLIArgs(
        content=cwd / parsed.content,
        public=cwd / parsed.public,
        out=cwd / parsed.out,
        site=cwd / parsed.site,
        base_url=parsed.base_url,
        max_bytes=parsed.max_bytes,
        serve=parsed.serve,
        host=parsed.host,
        port=parsed.port,
        theme_css=parsed.theme_css,
        webp_quality=parsed.webp_quality,
        keep_originals=parsed.keep_originals,
        no_webp=parsed.no_webp,
        watch=parsed.watch,
        clean=parsed.clean,
        verbose=parsed.verbose,
        include_drafts=parsed.include_drafts,
    )


def validate_args(args: CLIArgs) -> list[str]:
    """
    Validate command-line arguments.

    Args:
        args: Parsed arguments

    Returns:
        List of validation error messages
    """
    errors: list[str] = []

    if not args.content.exists():
        errors.append(f"Content directory not found: {args.content}")

    if args.webp_quality < 1 or args.webp_quality > 100:
        errors.append("WebP quality must be between 1 and 100")

    if args.port < 1 or args.port > 65535:
        errors.append("Port must be between 1 and 65535")

    if args.watch and not args.serve:
        errors.append("--watch requires --serve")

    return errors
