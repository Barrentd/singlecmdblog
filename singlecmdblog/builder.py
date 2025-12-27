"""Main build orchestration for SingleCmdBlog."""

from __future__ import annotations

import time
from pathlib import Path

from .cli import CLIArgs
from .config import load_config, SiteConfig
from .image import process_images, copy_assets, update_html_image_references
from .parser import collect_entries, slugify, md_render
from .renderer import (
    build_nav,
    build_ordered_list,
    build_presentation_section,
    build_social_links,
    palette_override,
    render_page,
    render_pagination,
)
from .rss import generate_rss_feed, generate_atom_feed
from .search import generate_search_index, SEARCH_JS, SEARCH_CSS
from .server import run_dev_server
from .sitemap import generate_sitemap, generate_robots_txt
from .types import Category, RenderContext, BuildResult
from .utils import (
    bytes_ok,
    clean_dir,
    ensure_dir,
    escape_html,
    make_asset_url,
    minify_html,
)

def build(args: "CLIArgs") -> BuildResult:
    """
    Build the static site.

    Args:
        args: Command-line arguments

    Returns:
        BuildResult with statistics and status
    """
    errors: list[str] = []
    warnings: list[str] = []

    # Load configuration
    config = load_config(args.site)

    # Clean output if requested
    if args.clean and args.out.exists():
        clean_dir(args.out)

    # Collect content
    posts, pages = collect_entries(args.content, include_drafts=args.include_drafts)
    posts.sort(key=lambda p: p.date_obj, reverse=True)

    if args.verbose:
        print(f"[INFO] Found {len(posts)} posts and {len(pages)} pages")

    # Build category map
    categories: dict[str, Category] = {}
    for post in posts:
        if not post.categories:
            cat_slug = "uncategorized"
            cat_name = "Uncategorized"
            if cat_slug not in categories:
                categories[cat_slug] = Category(name=cat_name, slug=cat_slug)
            categories[cat_slug].posts.append(post)
        else:
            for name in post.categories:
                cat_slug = slugify(name)
                if cat_slug not in categories:
                    categories[cat_slug] = Category(name=name, slug=cat_slug)
                categories[cat_slug].posts.append(post)

    categories_sorted = sorted(
        [(cat.name, cat.slug) for cat in categories.values()],
        key=lambda x: x[0].lower()
    )

    # Build presentation HTML
    presentation_html = build_presentation_section(
        enabled=config.presentation.enabled,
        title=config.presentation.title,
        text=config.presentation.text,
        photo=config.presentation.photo,
        base_url=args.base_url,
    )

    # Build social links
    social_links_html = build_social_links(config.social, args.base_url)

    # Build palette CSS
    palette_css = palette_override(config.palette, config.palette_dark)

    # Add search CSS if enabled
    if config.search.enabled:
        palette_css += SEARCH_CSS

    # Resolve theme CSS
    theme_css_url = _resolve_theme_css(config, args)

    # Build URLs
    favicon_url = make_asset_url(config.favicon, args.base_url)
    default_thumb_url = make_asset_url(config.default_thumbnail, args.base_url)

    # Convert pages dict to expected format for build_nav
    pages_dict = {slug: {"title": page.title} for slug, page in pages.items()}

    # Build navigation
    nav_html = build_nav(
        config.title,
        args.base_url,
        categories_sorted,
        pages_dict,
        social_links_html,
    )

    # Create render context
    ctx = RenderContext(
        site_title=config.title,
        site_title_html=config.site_title,
        site_description=config.description,
        site_url=config.site_url,
        site_lang=config.lang,
        base_url=args.base_url,
        nav_html=nav_html,
        favicon_url=favicon_url,
        theme_css_url=theme_css_url,
        palette_css=palette_css,
        presentation_html=presentation_html,
        default_thumb_url=default_thumb_url,
    )

    # Render all pages
    rendered = _render_all_pages(posts, pages, categories, ctx, config, args)

    # Handle serve mode
    if args.serve:
        watch_dirs = None
        rebuild_callback = None

        if args.watch:
            watch_dirs = [args.content, args.public, args.site.parent]

            def rebuild() -> dict[str, str]:
                result = build(CLIArgs(
                    content=args.content,
                    public=args.public,
                    out=args.out,
                    site=args.site,
                    base_url=args.base_url,
                    max_bytes=args.max_bytes,
                    serve=False,  # Don't start server recursively
                    host=args.host,
                    port=args.port,
                    theme_css=args.theme_css,
                    webp_quality=args.webp_quality,
                    keep_originals=args.keep_originals,
                    no_webp=args.no_webp,
                    watch=False,
                    clean=False,
                    verbose=args.verbose,
                    include_drafts=args.include_drafts,
                ))
                # Re-render pages for in-memory serving
                return _render_all_pages(posts, pages, categories, ctx, config, args)

            rebuild_callback = rebuild

        run_dev_server(
            pages=rendered,
            public_dir=args.public if args.public.exists() else None,
            host=args.host,
            port=args.port,
            verbose=args.verbose,
            watch_dirs=watch_dirs,
            rebuild_callback=rebuild_callback,
        )

        return BuildResult(
            posts_count=len(posts),
            pages_count=len(pages),
            categories_count=len(categories),
            output_dir=args.out,
            success=True,
        )

    # Write files to disk
    ensure_dir(args.out)

    # Process images
    path_mapping = process_images(
        args.public,
        args.out,
        config.webp,
        cli_quality=args.webp_quality if args.webp_quality != 85 else None,
        cli_keep_originals=args.keep_originals if args.keep_originals else None,
        cli_no_webp=args.no_webp,
    )

    # Copy assets if WebP disabled
    if not path_mapping:
        copy_assets(args.public, args.out)

    # Write HTML files
    for route, html_doc in rendered.items():
        # Update image references
        if path_mapping:
            html_doc = update_html_image_references(html_doc, path_mapping)

        out_file = args.out / route.lstrip("/")
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(html_doc, encoding="utf-8")
        is_ok, size, limit = bytes_ok(out_file, args.max_bytes)
        if not is_ok:
            warnings.append(f"{out_file.name} exceeds size limit ({size} > {limit} bytes)")

    # Generate sitemap
    if config.site_url:
        sitemap_xml = generate_sitemap(
            config.site_url,
            posts,
            pages,
            categories,
            args.base_url,
        )
        sitemap_file = args.out / "sitemap.xml"
        sitemap_file.write_text(sitemap_xml, encoding="utf-8")
        url_count = len(posts) + len(pages) + len(categories) + 1
        print(f"[OK] sitemap.xml generated with {url_count} URLs")
    else:
        print("[SKIP] sitemap.xml - no siteUrl defined in site.json")

    # Generate robots.txt
    robots_txt = generate_robots_txt(config.robots_txt, config.site_url, args.base_url)
    robots_file = args.out / "robots.txt"
    robots_file.write_text(robots_txt, encoding="utf-8")
    print("[OK] robots.txt generated")

    # Generate RSS feed
    if config.rss.enabled and config.site_url:
        rss_xml = generate_rss_feed(
            posts,
            config.site_url,
            config.title,
            config.description,
            args.base_url,
            config.rss,
            config.lang,
        )
        rss_file = args.out / "feed.xml"
        rss_file.write_text(rss_xml, encoding="utf-8")
        print("[OK] feed.xml (RSS) generated")

        atom_xml = generate_atom_feed(
            posts,
            config.site_url,
            config.title,
            config.description,
            args.base_url,
            config.rss,
            config.lang,
        )
        atom_file = args.out / "atom.xml"
        atom_file.write_text(atom_xml, encoding="utf-8")
        print("[OK] atom.xml (Atom) generated")
    else:
        if not config.site_url:
            print("[SKIP] RSS/Atom feeds - no siteUrl defined")

    # Generate search index
    if config.search.enabled:
        search_index = generate_search_index(posts, args.base_url)
        search_file = args.out / "search-index.json"
        search_file.write_text(search_index, encoding="utf-8")
        print("[OK] search-index.json generated")

    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[DONE] {len(posts)} post(s), {len(categories)} category page(s) + index @ {timestamp}")

    if path_mapping:
        print(f"[INFO] {len(path_mapping)} image(s) converted to WebP")

    return BuildResult(
        posts_count=len(posts),
        pages_count=len(pages),
        categories_count=len(categories),
        output_dir=args.out,
        success=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )


def _resolve_theme_css(config: SiteConfig, args: "CLIArgs") -> str | None:
    """Resolve the theme CSS URL."""
    theme = config.theme
    if isinstance(theme, str) and theme.strip():
        t = theme.strip()
        if t.startswith(("http://", "https://")):
            return t
        elif t.endswith(".css"):
            theme_rel = t.lstrip("/") if not t.startswith("assets/") else t[len("assets/"):]
        else:
            theme_rel = f"themes/{slugify(t)}.css"
    else:
        theme_rel = "themes/default.css"

    # Check if file exists
    css_path = args.public / theme_rel
    if not css_path.exists():
        print(f"[WARN] Theme CSS file not found: {css_path}")
        return None

    return args.base_url.rstrip("/") + "/assets/" + theme_rel


def _render_all_pages(
    posts: list,
    pages: dict,
    categories: dict[str, Category],
    ctx: RenderContext,
    config: SiteConfig,
    args: "CLIArgs",
) -> dict[str, str]:
    """Render all pages to HTML."""
    rendered: dict[str, str] = {}

    # Handle pagination
    if config.pagination.enabled:
        posts_per_page = config.pagination.posts_per_page
        total_pages = (len(posts) + posts_per_page - 1) // posts_per_page

        for page_num in range(1, total_pages + 1):
            start_idx = (page_num - 1) * posts_per_page
            end_idx = start_idx + posts_per_page
            page_posts = posts[start_idx:end_idx]

            body_html = build_ordered_list(page_posts, args.base_url, ctx.default_thumb_url)
            body_html += render_pagination(page_num, total_pages, args.base_url, "page/")

            route = "/index.html" if page_num == 1 else f"/page/{page_num}.html"

            rendered[route] = minify_html(render_page(
                ctx.site_title_html,
                body_html,
                ctx,
                page_h1=ctx.site_title,
                show_presentation=(page_num == 1),
                search_enabled=config.search.enabled,
                search_placeholder=config.search.placeholder,
            ))
    else:
        # No pagination - render all posts on index
        body_html = build_ordered_list(posts, args.base_url, ctx.default_thumb_url)
        rendered["/index.html"] = minify_html(render_page(
            ctx.site_title_html,
            body_html,
            ctx,
            page_h1=ctx.site_title,
            show_presentation=True,
            search_enabled=config.search.enabled,
            search_placeholder=config.search.placeholder,
        ))

    # Render static pages
    for slug, page in pages.items():
        page_title = f"{page.title} - {ctx.site_title_html}"
        body_html = md_render(page.md)

        rendered[f"/{slug}.html"] = minify_html(render_page(
            page_title,
            body_html,
            ctx,
            page_h1=page.title,
        ))

    # Render posts
    for post in posts:
        # Build meta chips
        chips = " ".join(
            f'<a class="chip" href="{args.base_url}category/{s}.html">{escape_html(n)}</a>'
            for n, s in zip(post.categories, post.categories_slug)
        )

        meta_parts = [f'<span><time datetime="{post.date_str}">{post.date_str}</time></span>']
        if post.author:
            meta_parts.append(f'<span>By {escape_html(post.author)}</span>')
        if post.min_read:
            meta_parts.append(f'<span>{escape_html(str(post.min_read))} min read</span>')
        if chips:
            meta_parts.append(chips)

        head_html = f'<div class="postmeta">{"".join(meta_parts)}</div>'

        # Thumbnail on article
        thumbnail_html = ""
        if post.thumbnail_on_article and post.thumbnail:
            img_url = make_asset_url(post.thumbnail, args.base_url)
            if img_url:
                thumbnail_html = (
                    f'<figure class="article-thumbnail">'
                    f'<img src="{escape_html(img_url)}" alt="" loading="lazy">'
                    f'</figure>'
                )

        body_html = head_html + thumbnail_html + md_render(post.md)
        post_title = f"{post.title} - {ctx.site_title_html}"

        rendered[f"/{post.slug}.html"] = minify_html(render_page(
            post_title,
            body_html,
            ctx,
            page_h1=post.title,
        ))

    # Render category pages
    for cat_slug, category in categories.items():
        sorted_posts = sorted(category.posts, key=lambda p: p.date_obj, reverse=True)
        body_html = build_ordered_list(sorted_posts, args.base_url, ctx.default_thumb_url)

        cat_title = f"Category: {category.name} - {ctx.site_title_html}"

        rendered[f"/category/{cat_slug}.html"] = minify_html(render_page(
            cat_title,
            body_html,
            ctx,
            page_h1=f"Category: {category.name}",
        ))

    return rendered
