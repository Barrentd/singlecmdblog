"""HTML rendering and templates for SingleCmdBlog."""

from __future__ import annotations

import html
from typing import TYPE_CHECKING

from .config import PaletteConfig
from .utils import make_asset_url, escape_html

if TYPE_CHECKING:
    from .types import Post, RenderContext


# Early theme boot JavaScript (prevents flash of wrong theme)
THEME_BOOT_JS = (
    "(function(){var d=document,rt=d.documentElement;"
    "rt.setAttribute('data-tb-init','1');"
    "var t=null;try{t=localStorage.getItem('tb-theme')}catch(e){}"
    "if(!t){t=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'}"
    "rt.dataset.theme=t;"
    "var ln=d.createElement('link');ln.id='hljs-theme';ln.rel='stylesheet';"
    "ln.href=(t==='dark'"
    "? 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github-dark.min.css'"
    ": 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github.min.css');"
    "d.head.appendChild(ln);"
    "})();"
)

# Navigation JavaScript (theme toggle, menu toggle, category select)
NAV_JS = (
    "(function(){const d=document,rt=d.documentElement;const KEY='tb-theme';"
    "function setHLJSTheme(t){var ln=d.getElementById('hljs-theme');"
    "if(!ln){ln=d.createElement('link');ln.id='hljs-theme';ln.rel='stylesheet';d.head.appendChild(ln);} "
    "ln.href=(t==='dark'"
    "? 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github-dark.min.css'"
    ": 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github.min.css');}"
    "function apply(t){rt.dataset.theme=t;setHLJSTheme(t);try{localStorage.setItem(KEY,t)}catch(e){}}"
    "function initUI(){"
    " setHLJSTheme(rt.dataset.theme||'light');"
    " var b=d.getElementById('themeToggle');if(b){b.textContent=(rt.dataset.theme==='dark'?'☀️':'🌙');"
    " b.onclick=function(){var v=(rt.dataset.theme==='dark'?'light':'dark');apply(v);b.textContent=(v==='dark'?'☀️':'🌙');}}"
    " var m=d.getElementById('menuToggle');if(m){m.onclick=function(){rt.classList.toggle('menu-open');}}"
    " var sel=d.getElementById('categorySelect');if(sel){sel.onchange=function(){if(sel.value)location.href=sel.value;}}"
    " requestAnimationFrame(function(){rt.removeAttribute('data-tb-init');});"
    "}"
    "if(d.readyState==='loading'){d.addEventListener('DOMContentLoaded',initUI);}else{initUI();}"
    "})();"
)

# Highlight.js enhancement JavaScript
HLJS_JS = (
    "(function(){const d=document;"
    "function enhanceCode(){"
    " var idx=1;"
    " d.querySelectorAll('pre>code').forEach(function(code){"
    "   var pre=code.parentElement;if(pre.dataset.glified==='1')return;pre.dataset.glified='1';"
    "   var lang='';code.classList.forEach(function(c){if(c.indexOf('language-')===0){lang=c.slice(9);}});"
    "   if(!lang){lang=(code.getAttribute('data-lang')||'').toLowerCase();}"
    "   pre.setAttribute('data-canonical-lang',lang||'');"
    "   pre.classList.add('code','highlight','js-syntax-highlight');"
    "   if(lang){pre.classList.add('language-'+lang);}"
    "   if(!pre.id){pre.id='code-'+(idx++);}"
    "   var raw=(code.textContent||'').replace(/\\r\\n?/g,'\\n');"
    "   function esc(s){return s.replace(/[&<>]/g,function(ch){return ch==='&'?'&amp;':(ch==='<'?'&lt;':'&gt;')});}"
    "   var html=esc(raw);"
    "   if(window.hljs){"
    "     try{"
    "       if(lang && hljs.getLanguage && hljs.getLanguage(lang)){"
    "         html=hljs.highlight(raw,{language:lang}).value;"
    "       }else if(hljs.highlightAuto){"
    "         var r=hljs.highlightAuto(raw);html=r.value;}"
    "     }catch(e){}"
    "   }"
    "   var parts=html.split('\\n');"
    "   for(var i=0;i<parts.length;i++){"
    "     parts[i]='<span lang=\"'+(lang||'plaintext')+'\" class=\"line\" id=\"LC'+(i+1)+'\">'+parts[i]+'</span>';"
    "   }"
    "   code.innerHTML=parts.join('\\n');"
    "   var wrap=d.createElement('div');wrap.className='gl-relative markdown-code-block js-markdown-code';"
    "   pre.parentNode.insertBefore(wrap,pre);wrap.appendChild(pre);"
    "   var cpy=d.createElement('copy-code');"
    "   var btn=d.createElement('button');btn.type='button';btn.className='btn btn-sm';"
    "   btn.setAttribute('aria-label','Copy to clipboard');btn.title='Copy to clipboard';btn.textContent='Copy';"
    "   btn.addEventListener('click',function(){"
    "     var txt=raw;"
    "     if(navigator.clipboard&&navigator.clipboard.writeText){"
    "       navigator.clipboard.writeText(txt).then(function(){btn.textContent='Copied';setTimeout(function(){btn.textContent='Copy';},1200);});"
    "     }else{"
    "       var ta=d.createElement('textarea');ta.value=txt;d.body.appendChild(ta);ta.select();try{d.execCommand('copy');}finally{d.body.removeChild(ta);}btn.textContent='Copied';setTimeout(function(){btn.textContent='Copy';},1200);"
    "     }"
    "   });"
    "   cpy.appendChild(btn);wrap.appendChild(cpy);"
    " });"
    "}"
    "if(d.readyState==='loading'){d.addEventListener('DOMContentLoaded',enhanceCode);}else{enhanceCode();}"
    "})();"
)


def palette_override(light: PaletteConfig | None, dark: PaletteConfig | None) -> str:
    """
    Generate CSS for custom color palettes.

    Args:
        light: Light theme palette configuration
        dark: Dark theme palette configuration

    Returns:
        CSS string for palette overrides
    """
    def css_from(prefix: str, pal: PaletteConfig) -> str:
        return (
            f"{prefix}{{--bg:{pal.bg};--fg:{pal.fg};--muted:{pal.muted};"
            f"--link:{pal.link};--accent:{pal.accent};"
            f"--card:{pal.card};--card-border:{pal.card_border}}}"
        )

    css = ""
    if light:
        css += css_from("html[data-theme=light]", light)
    if dark:
        css += css_from("html[data-theme=dark]", dark)
    return css


def build_nav(
    site_title: str,
    base_url: str,
    categories_sorted: list[tuple[str, str]],
    pages: dict[str, dict],
    social_links_html: str = ""
) -> str:
    """
    Build the navigation bar HTML.

    Args:
        site_title: Site title for branding
        base_url: Base URL for links
        categories_sorted: List of (name, slug) tuples for categories
        pages: Dictionary of pages
        social_links_html: Pre-rendered social links HTML

    Returns:
        Navigation bar HTML
    """
    nav_links = [f'<a class="navlink" href="{base_url}index.html">Home</a>']

    # Add all pages to navigation (sorted by title)
    for slug, page_data in sorted(pages.items(), key=lambda x: x[1].get("title", "")):
        title = page_data.get("title", slug)
        nav_links.append(
            f'<a class="navlink" href="{base_url}{slug}.html">{escape_html(title)}</a>'
        )

    links = "".join(nav_links)

    # Category dropdown
    if categories_sorted:
        opts = "".join(
            f'<option value="{base_url}category/{s}.html">{escape_html(n)}</option>'
            for n, s in categories_sorted
        )
        select = (
            f'<select id="categorySelect" class="catselect" aria-label="Categories">'
            f'<option value="">Categories</option>'
            f'<option value="{base_url}index.html">All</option>{opts}</select>'
        )
    else:
        select = ""

    return (
        '<nav class="navbar" role="navigation" aria-label="Main navigation">'
        '<div class="navwrap">'
        f'<a class="brand navlink" href="{base_url}index.html">{escape_html(site_title)}</a>'
        '<span class="spacer"></span>'
        '<button id="menuToggle" class="btn" aria-label="Toggle menu" aria-expanded="false">☰</button>'
        '<button id="themeToggle" class="btn" aria-label="Toggle theme">🌙</button>'
        '</div>'
        '<div class="navwrap menu-panel">'
        f'{links}{select}{social_links_html}'
        '</div>'
        '</nav>'
    )


def build_presentation_section(
    enabled: bool,
    title: str,
    text: str,
    photo: str,
    base_url: str
) -> str:
    """
    Build the header presentation section HTML.

    Args:
        enabled: Whether presentation is enabled
        title: Presentation title
        text: Presentation text
        photo: Photo URL
        base_url: Base URL for assets

    Returns:
        Presentation section HTML
    """
    if not enabled:
        return ""

    photo_url = make_asset_url(photo, base_url)
    if not title and not text and not photo_url:
        return ""

    parts: list[str] = []

    if photo_url:
        parts.append(
            f'<img src="{escape_html(photo_url)}" alt="Profile photo" '
            f'class="presentation-photo" loading="lazy">'
        )
    else:
        # Placeholder with user icon
        parts.append(
            '<div class="presentation-photo-placeholder">'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">'
            '<path d="M12 12c2.7 0 5-2.3 5-5s-2.3-5-5-5-5 2.3-5 5 2.3 5 5 5zm0 2c-3.3 0-10 1.7-10 5v3h20v-3c0-3.3-6.7-5-10-5z"/>'
            '</svg></div>'
        )

    if title:
        parts.append(f'<h1 class="presentation-title">{escape_html(title)}</h1>')

    if text:
        parts.append(f'<p class="presentation-text">{escape_html(text)}</p>')

    return "".join(parts)


def build_social_links(social_config: dict[str, str], base_url: str) -> str:
    """
    Build social media links HTML with SVG icons.

    Args:
        social_config: Dictionary of platform -> URL
        base_url: Base URL for icons

    Returns:
        Social links HTML
    """
    if not social_config:
        return ""

    icon_files = {
        "twitter": "twitter",
        "twitter-x": "twitter-x",
        "x": "twitter-x",
        "github": "github",
        "gitlab": "gitlab",
        "linkedin": "linkedin",
        "facebook": "facebook",
        "instagram": "instagram",
        "youtube": "youtube",
        "discord": "discord",
        "dribbble": "dribbble",
        "medium": "medium",
        "messenger": "messenger",
        "pinterest": "pinterest",
        "quora": "quora",
        "reddit": "reddit",
        "skype": "skype",
        "spotify": "spotify",
        "telegram": "telegram",
        "tiktok": "tiktok",
        "twitch": "twitch",
        "whatsapp": "whatsapp",
    }

    links: list[str] = []
    for platform, url in social_config.items():
        if not url:
            continue

        platform_lower = platform.lower()
        icon_name = icon_files.get(platform_lower, platform_lower)
        icon_url = f"{base_url}assets/icons/{icon_name}.svg"
        title = platform.capitalize()

        links.append(
            f'<a class="social-link" href="{escape_html(url)}" '
            f'title="{escape_html(title)}" target="_blank" rel="noopener noreferrer">'
            f'<img src="{escape_html(icon_url)}" alt="{escape_html(title)}" class="social-icon">'
            f'</a>'
        )

    if not links:
        return ""

    return f'<div class="social-links" role="navigation" aria-label="Social media links">{"".join(links)}</div>'


def build_ordered_list(
    items: list[Post],
    base_url: str,
    default_thumb_url: str | None = None
) -> str:
    """
    Build an ordered list of post cards.

    Args:
        items: List of posts
        base_url: Base URL for links
        default_thumb_url: Default thumbnail URL

    Returns:
        HTML for the post list
    """
    cards: list[str] = []

    for p in items:
        # Thumbnail
        img_url = make_asset_url(p.thumbnail, base_url) or default_thumb_url
        if img_url:
            thumb_html = (
                f'<div class="postthumbnail">'
                f'<img src="{escape_html(img_url)}" alt="" loading="lazy">'
                f'</div>'
            )
        else:
            thumb_html = '<div class="postthumbnail"><div class="postthumbnail-placeholder" aria-hidden="true">📄</div></div>'

        # Category chips
        chips = " ".join(
            f'<span class="chip">{escape_html(n)}</span>'
            for n in p.categories
        )

        # Meta info
        meta_parts = [f'<span><time datetime="{p.date_str}">{p.date_str}</time></span>']
        if p.author:
            meta_parts.append(f'<span>By {escape_html(p.author)}</span>')
        if p.min_read:
            meta_parts.append(f'<span>{escape_html(str(p.min_read))} min read</span>')
        if chips:
            meta_parts.append(chips)
        meta_html = f'<div class="postmeta">{"".join(meta_parts)}</div>'

        # Title with optional subtitle
        title_html = f'<h3 class="posttitle">{escape_html(p.title)}</h3>'
        if p.subtitle:
            title_html += f'<p class="postsubtitle">{escape_html(p.subtitle)}</p>'

        # Post info
        post_info = f'<div class="postinfo">{title_html}{meta_html}</div>'

        # Complete card
        card = (
            f'<li>'
            f'<a class="postcard" href="{base_url}{p.slug}.html">'
            f'<article class="postcontent">{post_info}{thumb_html}</article>'
            f'</a>'
            f'</li>'
        )
        cards.append(card)

    return f'<ol class="postlist" role="list">{"".join(cards)}</ol>'


def render_page(
    doc_title: str,
    body_html: str,
    ctx: "RenderContext",
    page_h1: str = "",
    show_presentation: bool = False,
    search_enabled: bool = False,
    search_placeholder: str = "Search posts..."
) -> str:
    """
    Render a complete HTML page.

    Args:
        doc_title: Document title for <title> tag
        body_html: Main body content HTML
        ctx: Render context with site-wide settings
        page_h1: H1 heading text (defaults to doc_title)
        show_presentation: Whether to show presentation section
        search_enabled: Whether to show search box
        search_placeholder: Placeholder text for search

    Returns:
        Complete HTML document
    """
    favicon_tag = (
        f'<link rel="icon" href="{escape_html(ctx.favicon_url)}">'
        if ctx.favicon_url else ""
    )
    theme_link = (
        f'<link rel="stylesheet" href="{escape_html(ctx.theme_css_url)}">'
        if ctx.theme_css_url else ""
    )
    description_tag = (
        f'<meta name="description" content="{escape_html(ctx.site_description)}">'
        if ctx.site_description else ""
    )

    h1_text = page_h1 if page_h1 else doc_title

    # Header content varies based on whether we show presentation
    if show_presentation and ctx.presentation_html:
        header_content = (
            f'<div class="header-content">'
            f'<div class="presentation">{ctx.presentation_html}</div>'
            f'</div>'
            f'<h2>All posts</h2>'
        )
    else:
        header_content = f'<h1>{escape_html(h1_text)}</h1>'

    # Search box
    search_html = ""
    if search_enabled:
        search_html = (
            f'<div class="search-container">'
            f'<input type="search" id="searchInput" class="search-input" '
            f'placeholder="{escape_html(search_placeholder)}" aria-label="Search posts">'
            f'<div id="searchResults" class="search-results" role="listbox" aria-label="Search results"></div>'
            f'</div>'
        )

    # RSS link
    rss_link = f'<link rel="alternate" type="application/rss+xml" title="{escape_html(ctx.site_title)} RSS Feed" href="{ctx.base_url}feed.xml">'

    return f"""<!DOCTYPE html>
<html lang="{escape_html(ctx.site_lang)}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{escape_html(doc_title)}</title>
    {description_tag}
    <meta name="generator" content="SingleCmdBlog">
    {favicon_tag}
    {rss_link}
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400..800;1,400..800&family=Geist:wght@100..900&family=Ubuntu+Mono:ital,wght@0,400;0,700;1,400;1,700&display=swap" rel="stylesheet">
    {theme_link}
    <script>{THEME_BOOT_JS}</script>
    <style>{ctx.palette_css}</style>
</head>
<body>
    {ctx.nav_html}
    <main id="main-content">
        <header>{header_content}</header>
        {search_html}
        {body_html}
    </main>
    <footer role="contentinfo">
        <p>Powered by <a href="https://github.com/barrentd/singlecmdblog" target="_blank" rel="noopener">SingleCmdBlog</a></p>
    </footer>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/highlight.min.js"></script>
    <script>hljs.highlightAll();</script>
    <script>{HLJS_JS}</script>
    <script>{NAV_JS}</script>
</body>
</html>"""


def render_pagination(
    current_page: int,
    total_pages: int,
    base_url: str,
    prefix: str = ""
) -> str:
    """
    Render pagination controls.

    Args:
        current_page: Current page number (1-indexed)
        total_pages: Total number of pages
        base_url: Base URL for links
        prefix: URL prefix (e.g., "page/")

    Returns:
        Pagination HTML
    """
    if total_pages <= 1:
        return ""

    parts: list[str] = ['<nav class="pagination" aria-label="Page navigation"><ul>']

    # Previous link
    if current_page > 1:
        prev_url = f"{base_url}{prefix}{current_page - 1}.html" if current_page > 2 else f"{base_url}index.html"
        parts.append(f'<li><a href="{prev_url}" aria-label="Previous page">&laquo; Previous</a></li>')

    # Page numbers
    for page in range(1, total_pages + 1):
        if page == current_page:
            parts.append(f'<li><span class="current" aria-current="page">{page}</span></li>')
        else:
            page_url = f"{base_url}{prefix}{page}.html" if page > 1 else f"{base_url}index.html"
            parts.append(f'<li><a href="{page_url}">{page}</a></li>')

    # Next link
    if current_page < total_pages:
        next_url = f"{base_url}{prefix}{current_page + 1}.html"
        parts.append(f'<li><a href="{next_url}" aria-label="Next page">Next &raquo;</a></li>')

    parts.append('</ul></nav>')
    return "".join(parts)
