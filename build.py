#!/usr/bin/env python3
"""SingleCmdBlog - Lightweight static blog generator."""
from __future__ import annotations
import argparse, datetime as dt, html, importlib.util, json, mimetypes, re, shutil, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

def parse_args():
    p = argparse.ArgumentParser(description="SingleCmdBlog - A lightweight static blog generator")
    p.add_argument("--content", default="content", help="content directory (markdown)")
    p.add_argument("--public", default="public", help="static assets dir served at /assets/")
    p.add_argument("--out", default="build", help="output directory")
    p.add_argument("--site", default="site.json", help="site config")
    p.add_argument("--base-url", default="/", help="base URL")
    p.add_argument("--max-bytes", type=int, default=14*1024, help="size budget per HTML file")
    p.add_argument("--serve", action="store_true", help="serve from memory")
    p.add_argument("--host", default="127.0.0.1", help="dev server host")
    p.add_argument("--port", type=int, default=8080, help="dev server port")
    p.add_argument("--theme-css", default="assets/css/theme.css", help="theme CSS URL")
    p.add_argument("--webp-quality", type=int, default=85, help="WebP quality (1-100)")
    p.add_argument("--keep-originals", action="store_true", help="keep original images")
    p.add_argument("--no-webp", action="store_true", help="disable WebP conversion")
    p.add_argument("--clean", action="store_true", help="clean output directory before building")
    p.add_argument("-v", "--verbose", action="store_true", help="enable verbose output")
    p.add_argument("--include-drafts", action="store_true", help="include draft posts")
    return p.parse_args()

def _markdown_engine():
    if importlib.util.find_spec("markdown"):
        import markdown
        exts = ["extra", "sane_lists", "smarty", "toc", "admonition"]
        for ext in ("pymdownx.tasklist", "pymdownx.tilde", "pymdownx.caret", "pymdownx.emoji", "pymdownx.superfences", "pymdownx.tabbed"):
            if importlib.util.find_spec(ext): exts.append(ext)
        md = markdown.Markdown(extensions=exts, extension_configs={
            "pymdownx.tasklist": {"custom_checkbox": True, "clickable_checkbox": False},
            "pymdownx.tabbed": {"alternate_style": True},
        }, output_format="html")
        return lambda text: md.reset().convert(text)
    return lambda text: f"<p>{html.escape(text)}</p>"

md_render = _markdown_engine()

def parse_front_matter(md: str):
    if not md.startswith("---"): return {}, md
    end = md.find("\n---", 3)
    if end == -1: return {}, md
    head, body = md[3:end].strip(), md[end+4:].lstrip("\n")
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    if "categories" in meta:
        meta["categories"] = [c.strip() for c in meta["categories"].split(",") if c.strip()]
    return meta, body

def parse_date(s: str) -> dt.datetime | None:
    if not s: return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try: return dt.datetime.strptime(s, fmt)
        except ValueError: pass
    try: return dt.datetime.fromisoformat(s)
    except (ValueError, TypeError): return None

def palette_override(light: dict | None, dark: dict | None) -> str:
    def css_from(prefix: str, pal: dict):
        return (f"{prefix}{{--bg:{pal.get('bg','#fff')};--fg:{pal.get('fg','#111')};--muted:{pal.get('muted','#666')};"
                f"--link:{pal.get('link','#0a6cff')};--accent:{pal.get('accent','#3b82f6')};"
                f"--card:{pal.get('card','#f8fafc')};--card-border:{pal.get('cardBorder','#e5e7eb')}}}")
    css = ""
    if light: css += css_from("html[data-theme=light]", light)
    if dark: css += css_from("html[data-theme=dark]", dark)
    return css

THEME_BOOT_JS = "(function(){var d=document,rt=d.documentElement;rt.setAttribute('data-tb-init','1');var t=null;try{t=localStorage.getItem('tb-theme')}catch(e){}if(!t){t=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'}rt.dataset.theme=t;var ln=d.createElement('link');ln.id='hljs-theme';ln.rel='stylesheet';ln.href=(t==='dark'?'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github-dark.min.css':'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github.min.css');d.head.appendChild(ln);})();"

NAV_JS = "(function(){const d=document,rt=d.documentElement;const KEY='tb-theme';function setHLJSTheme(t){var ln=d.getElementById('hljs-theme');if(!ln){ln=d.createElement('link');ln.id='hljs-theme';ln.rel='stylesheet';d.head.appendChild(ln);}ln.href=(t==='dark'?'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github-dark.min.css':'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/styles/github.min.css');}function apply(t){rt.dataset.theme=t;setHLJSTheme(t);try{localStorage.setItem(KEY,t)}catch(e){}}function initUI(){setHLJSTheme(rt.dataset.theme||'light');var b=d.getElementById('themeToggle');if(b){b.textContent=(rt.dataset.theme==='dark'?'☀️':'🌙');b.onclick=function(){var v=(rt.dataset.theme==='dark'?'light':'dark');apply(v);b.textContent=(v==='dark'?'☀️':'🌙');}}var m=d.getElementById('menuToggle');if(m){m.onclick=function(){rt.classList.toggle('menu-open');}}var sel=d.getElementById('categorySelect');if(sel){sel.onchange=function(){if(sel.value)location.href=sel.value;}}requestAnimationFrame(function(){rt.removeAttribute('data-tb-init');});}if(d.readyState==='loading'){d.addEventListener('DOMContentLoaded',initUI);}else{initUI();}})();"

HLJS_JS = "(function(){const d=document;function enhanceCode(){var idx=1;d.querySelectorAll('pre>code').forEach(function(code){var pre=code.parentElement;if(pre.dataset.glified==='1')return;pre.dataset.glified='1';var lang='';code.classList.forEach(function(c){if(c.indexOf('language-')===0){lang=c.slice(9);}});if(!lang){lang=(code.getAttribute('data-lang')||'').toLowerCase();}pre.setAttribute('data-canonical-lang',lang||'');pre.classList.add('code','highlight','js-syntax-highlight');if(lang){pre.classList.add('language-'+lang);}if(!pre.id){pre.id='code-'+(idx++);}var raw=(code.textContent||'').replace(/\\r\\n?/g,'\\n');function esc(s){return s.replace(/[&<>]/g,function(ch){return ch==='&'?'&amp;':(ch==='<'?'&lt;':'&gt;')});}var h=esc(raw);if(window.hljs){try{if(lang&&hljs.getLanguage&&hljs.getLanguage(lang)){h=hljs.highlight(raw,{language:lang}).value;}else if(hljs.highlightAuto){var r=hljs.highlightAuto(raw);h=r.value;}}catch(e){}}var parts=h.split('\\n');for(var i=0;i<parts.length;i++){parts[i]='<span lang=\"'+(lang||'plaintext')+'\" class=\"line\" id=\"LC'+(i+1)+'\">'+parts[i]+'</span>';}code.innerHTML=parts.join('\\n');var wrap=d.createElement('div');wrap.className='gl-relative markdown-code-block js-markdown-code';pre.parentNode.insertBefore(wrap,pre);wrap.appendChild(pre);var cpy=d.createElement('copy-code');var btn=d.createElement('button');btn.type='button';btn.className='btn btn-sm';btn.setAttribute('aria-label','Copy to clipboard');btn.title='Copy to clipboard';btn.textContent='Copy';btn.addEventListener('click',function(){var txt=raw;if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(function(){btn.textContent='Copied';setTimeout(function(){btn.textContent='Copy';},1200);});}else{var ta=d.createElement('textarea');ta.value=txt;d.body.appendChild(ta);ta.select();try{d.execCommand('copy');}finally{d.body.removeChild(ta);}btn.textContent='Copied';setTimeout(function(){btn.textContent='Copy';},1200);}});cpy.appendChild(btn);wrap.appendChild(cpy);});}if(d.readyState==='loading'){d.addEventListener('DOMContentLoaded',enhanceCode);}else{enhanceCode();}})();"

def build_nav(site_title: str, base_url: str, categories_sorted: list, pages: dict, social_links_html: str = "") -> str:
    nav_links = [f'<a class="navlink" href="{base_url}index.html">Home</a>']
    for slug, page_data in sorted(pages.items(), key=lambda x: x[1]["title"]):
        nav_links.append(f'<a class="navlink" href="{base_url}{slug}.html">{html.escape(page_data["title"])}</a>')
    links = "".join(nav_links)
    select = ""
    if categories_sorted:
        opts = "".join(f'<option value="{base_url}category/{s}.html">{html.escape(n)}</option>' for n, s in categories_sorted)
        select = f'<select id="categorySelect" class="catselect" aria-label="Categories"><option value="">Categories</option><option value="{base_url}index.html">All</option>{opts}</select>'
    return (f'<div class="navbar"><div class="navwrap"><a class="brand navlink" href="{base_url}index.html">{html.escape(site_title)}</a>'
            f'<span class="spacer"></span><button id="menuToggle" class="btn" aria-label="Menu" title="Menu">☰</button>'
            f'<button id="themeToggle" class="btn" aria-label="Toggle theme" title="Toggle theme">🌙</button></div>'
            f'<div class="navwrap menu-panel">{links}{select}{social_links_html}</div></div>')

def build_presentation_section(config: dict, base_url: str) -> str:
    if not config or not config.get("enabled", False): return ""
    title, text = config.get("title", ""), config.get("text", "")
    photo_url = make_asset_url(config.get("photo"), base_url)
    if not title and not text and not photo_url: return ""
    parts = []
    if photo_url:
        parts.append(f'<img src="{html.escape(photo_url)}" alt="Photo de profil" class="presentation-photo" loading="lazy">')
    else:
        parts.append('<div class="presentation-photo-placeholder"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M12 12c2.7 0 5-2.3 5-5s-2.3-5-5-5-5 2.3-5 5 2.3 5 5 5zm0 2c-3.3 0-10 1.7-10 5v3h20v-3c0-3.3-6.7-5-10-5z"/></svg></div>')
    if title: parts.append(f'<h1 class="presentation-title">{html.escape(title)}</h1>')
    if text: parts.append(f'<h2 class="presentation-text">{html.escape(text)}</h2>')
    return "".join(parts)

def build_social_links(social_config: dict, base_url: str) -> str:
    if not social_config: return ""
    icons = {"twitter": "twitter", "twitter-x": "twitter-x", "x": "twitter-x", "github": "github", "gitlab": "gitlab",
             "linkedin": "linkedin", "facebook": "facebook", "instagram": "instagram", "youtube": "youtube",
             "discord": "discord", "dribbble": "dribbble", "medium": "medium", "reddit": "reddit", "telegram": "telegram",
             "tiktok": "tiktok", "twitch": "twitch", "whatsapp": "whatsapp", "spotify": "spotify"}
    links = []
    for platform, url in social_config.items():
        if not url: continue
        icon = icons.get(platform.lower(), platform.lower())
        links.append(f'<a class="social-link" href="{html.escape(url)}" title="{html.escape(platform.capitalize())}" target="_blank" rel="noopener"><img src="{base_url}assets/icons/{icon}.svg" alt="{html.escape(platform.capitalize())}" class="social-icon"></a>')
    return f'<div class="social-links">{"".join(links)}</div>' if links else ""

def minify_css(css: str) -> str:
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.DOTALL)
    css = re.sub(r'\s*([{}:;,])\s*', r'\1', css)
    css = re.sub(r';\s*}', '}', css)
    css = re.sub(r'\s+', ' ', css).strip()
    return css

def render_page(doc_title: str, body_html: str, site_title: str, base_url: str, palette_css: str, nav_html: str,
                favicon_url: str | None, theme_css_url: str | None, description: str | None = None,
                presentation_html: str = "", page_h1: str = "", lang: str = "en") -> str:
    favicon_tag = f'<link rel=icon href="{html.escape(favicon_url)}">' if favicon_url else ""
    theme_link = f'<link rel=stylesheet href="{html.escape(theme_css_url)}">' if theme_css_url else ""
    desc_tag = f'<meta name=description content="{html.escape(description)}">' if description else ""
    h1_text = page_h1 or doc_title
    if presentation_html:
        header = f'<div class="header-content"><div class="presentation">{presentation_html}</div></div><h2>All posts</h2>'
    else:
        header = f'<h1>{h1_text}</h1><h2>All posts</h2>'
    return f"""<!doctype html><html lang='{html.escape(lang)}'><head><meta charset=utf-8><title>{html.escape(doc_title)}</title>{desc_tag}<meta name=viewport content='width=device-width,initial-scale=1'><meta name=generator content=singlecmdblog>{favicon_tag}<link rel=preconnect href=https://fonts.googleapis.com><link rel=preconnect href=https://fonts.gstatic.com crossorigin><link href='https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400..800;1,400..800&family=Geist:wght@100..900&family=Ubuntu+Mono:ital,wght@0,400;0,700;1,400;1,700&display=swap' rel=stylesheet>{theme_link}<script>{THEME_BOOT_JS}</script><style>{palette_css}</style></head><body>{nav_html}<main><header>{header}</header>{body_html}</main><footer><p>Powered by <a href="https://github.com/barrentd/singlecmdblog" target="_blank" rel="noopener">SingleCmdBlog</a></p></footer><script src=https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.11.1/highlight.min.js></script><script>hljs.highlightAll();</script><script>{HLJS_JS}</script><script>{NAV_JS}</script></body></html>"""

def minify_html(s: str) -> str:
    keep = []
    def stash(m):
        keep.append(m.group(0))
        return f"<!--__TB_KEEP_{len(keep)-1}__-->"
    s = re.sub(r"(?is)<(pre|code|textarea|script|style)\b.*?>.*?</\1>", stash, s)
    s = re.sub(r">\s+<", "><", s).strip()
    for i, blk in enumerate(keep):
        s = s.replace(f"<!--__TB_KEEP_{i}__-->", blk)
    return s

def read_site(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"title": "singlecmdblog", "description": ""}

def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s) or "uncategorized"

def make_asset_url(u: str | None, base_url: str) -> str | None:
    if not u: return None
    u = u.strip()
    if not u or u.startswith(("http://", "https://", "data:", "/")): return u if u else None
    return base_url.rstrip("/") + "/" + u.lstrip("/")

def excerpt_from_md(md: str, limit: int = 160) -> str:
    for line in md.splitlines():
        t = line.strip()
        if not t or t.startswith("#"): continue
        txt = re.sub(r"`(.+?)`", r"\1", t)
        return (txt[:limit] + "…") if len(txt) > limit else txt
    return ""

def collect_entries(content_dir: Path, include_drafts: bool = False):
    posts, pages = [], {}
    for f in sorted(content_dir.glob("*.md")):
        raw = f.read_text(encoding="utf-8").strip()
        meta, body = parse_front_matter(raw)
        is_draft = str(meta.get("draft", "")).lower() in ("true", "1", "yes")
        if is_draft and not include_drafts:
            print(f"[SKIP] Draft: {f.name}")
            continue
        title = meta.get("title") or (body.splitlines()[0].lstrip("# ").strip() if body else f.stem) or f.stem
        page_kind = (meta.get("page") or "").lower()
        is_page = page_kind in ("about", "page", "true") or str(meta.get("page", "")).lower() in ("true", "1", "yes") or f.stem.lower() == "about"
        date_obj = parse_date(meta.get("date", "")) or dt.datetime.fromtimestamp(f.stat().st_mtime)
        cats = meta.get("categories") or []
        entry = {"slug": f.stem, "title": title, "subtitle": meta.get("subtitle", ""), "md": body,
                 "categories": cats, "categories_slug": [slugify(c) for c in cats],
                 "excerpt": excerpt_from_md(body), "date_obj": date_obj, "date_str": date_obj.strftime("%Y-%m-%d"),
                 "thumbnail": meta.get("thumbnail", ""), "thumbnail_on_article": str(meta.get("thumbnail_on_article", "")).lower() in ("true", "1", "yes"),
                 "min_read": meta.get("min_read", ""), "author": meta.get("author", ""), "draft": is_draft}
        if is_page: pages[f.stem.lower()] = entry
        else: posts.append(entry)
    return posts, pages

def build_ordered_list(items, base_url: str, default_thumb_url: str | None = None) -> str:
    cards = []
    for p in items:
        img_url = make_asset_url(p.get("thumbnail"), base_url) or default_thumb_url
        thumb = f'<div class="postthumbnail"><img src="{html.escape(img_url)}" alt="Thumbnail for {html.escape(p["title"])}" loading="lazy"></div>' if img_url else '<div class="postthumbnail"><div class="postthumbnail-placeholder">📄</div></div>'
        chips = " ".join(f'<span class="chip">{html.escape(n)}</span>' for n in p["categories"])
        meta_parts = [f'<span>{p["date_str"]}</span>']
        if p.get("author"): meta_parts.append(f'<span>👤 By {html.escape(p["author"])}</span>')
        if p.get("min_read"): meta_parts.append(f'<span>⌛ {html.escape(str(p["min_read"]))} min read</span>')
        if chips: meta_parts.append(chips)
        title_html = f'<h3 class="posttitle">{html.escape(p["title"])}</h3>'
        if p.get("subtitle"): title_html += f'<h4 class="postsubtitle">{html.escape(p["subtitle"])}</h4>'
        cards.append(f'<li><a class="postcard" href="{base_url}{p["slug"]}.html"><div class="postcontent"><div class="postinfo">{title_html}<div class="postmeta">{"".join(meta_parts)}</div></div>{thumb}</div></a></li>')
    return '<ol class="postlist">' + "".join(cards) + "</ol>"

def bytes_ok(path: Path, limit: int):
    size = path.stat().st_size
    limits = {"index.html": 14 * 1024, "article": 30 * 1024, "default": limit}
    threshold = limits["index.html"] if path.name == "index.html" else (limits["article"] if path.name.endswith(".html") and path.parent.name != "category" else limits["default"])
    status = "OK" if size <= threshold else "WARN"
    print(f"[{status}] {path.name} = {size} bytes" + (f" > {threshold} bytes" if status == "WARN" else ""))

class _MemHandler(BaseHTTPRequestHandler):
    pages: dict[str, str] = {}
    public_dir: Path | None = None
    def do_GET(self):
        route = self.path
        if route == "/" or route.endswith("/"): route = "/index.html"
        if route.startswith("//"): route = route[1:]
        page = self.pages.get(route)
        if page is not None:
            self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8")
            self.send_header("cache-control", "no-store, max-age=0"); self.end_headers()
            self.wfile.write(page.encode("utf-8")); return
        if route.startswith("/assets/") and self.public_dir:
            fs = (self.public_dir / route[len("/assets/"):]).resolve()
            if fs.is_file() and str(fs).startswith(str(self.public_dir.resolve())):
                ctype = mimetypes.guess_type(str(fs))[0] or "application/octet-stream"
                self.send_response(200); self.send_header("content-type", ctype)
                self.send_header("cache-control", "no-store, max-age=0"); self.end_headers()
                with fs.open("rb") as f: shutil.copyfileobj(f, self.wfile); return
        self.send_response(404); self.send_header("content-type", "text/plain; charset=utf-8")
        self.end_headers(); self.wfile.write(b"404")

def generate_sitemap(site_url: str, posts: list, pages: dict, categories: dict, base_url: str) -> str:
    site_url = site_url.rstrip('/')
    entries = [{'loc': site_url + base_url.rstrip('/') + '/', 'lastmod': posts[0]['date_obj'].strftime('%Y-%m-%d') if posts else None, 'changefreq': 'daily', 'priority': '1.0'}]
    for post in posts:
        entries.append({'loc': f"{site_url}{base_url.rstrip('/')}/{post['slug']}.html", 'lastmod': post['date_obj'].strftime('%Y-%m-%d'), 'changefreq': 'monthly', 'priority': '0.8'})
    for slug, page_data in pages.items():
        entries.append({'loc': f"{site_url}{base_url.rstrip('/')}/{slug}.html", 'lastmod': page_data['date_obj'].strftime('%Y-%m-%d'), 'changefreq': 'yearly', 'priority': '0.6'})
    for cat_slug, (_, cat_posts) in categories.items():
        if cat_posts:
            latest = max(cat_posts, key=lambda p: p['date_obj'])
            entries.append({'loc': f"{site_url}{base_url.rstrip('/')}/category/{cat_slug}.html", 'lastmod': latest['date_obj'].strftime('%Y-%m-%d'), 'changefreq': 'weekly', 'priority': '0.4'})
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for e in entries:
        lines.append('  <url>')
        lines.append(f'    <loc>{html.escape(e["loc"])}</loc>')
        if e.get('lastmod'): lines.append(f'    <lastmod>{e["lastmod"]}</lastmod>')
        if e.get('changefreq'): lines.append(f'    <changefreq>{e["changefreq"]}</changefreq>')
        if e.get('priority'): lines.append(f'    <priority>{e["priority"]}</priority>')
        lines.append('  </url>')
    lines.append('</urlset>')
    return '\n'.join(lines)

def generate_robots_txt(config: dict, site_url: str, base_url: str) -> str:
    if not config:
        return f"User-agent: *\nAllow: /\n\nSitemap: {site_url.rstrip('/')}{base_url.rstrip('/')}/sitemap.xml"
    lines = [f"User-agent: {config.get('userAgent', '*')}"]
    for rule in ([config.get("allow")] if isinstance(config.get("allow"), str) else config.get("allow", [])):
        lines.append(f"Allow: {rule}")
    for rule in ([config.get("disallow")] if isinstance(config.get("disallow"), str) else config.get("disallow", [])):
        lines.append(f"Disallow: {rule}")
    if "crawlDelay" in config: lines.append(f"Crawl-delay: {config['crawlDelay']}")
    if lines: lines.append("")
    if config.get("sitemap", True) and site_url:
        lines.append(f"Sitemap: {site_url.rstrip('/')}{base_url.rstrip('/')}/sitemap.xml")
    return "\n".join(lines)

def convert_image_to_webp(src: Path, dst: Path, quality: int = 85) -> bool:
    if not PILLOW_AVAILABLE: return False
    try:
        with Image.open(src) as img:
            if img.mode in ('RGBA', 'LA', 'P'):
                bg = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P': img = img.convert('RGBA')
                if img.mode in ('RGBA', 'LA'):
                    bg.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else img.split()[1])
                    img = bg
            elif img.mode != 'RGB': img = img.convert('RGB')
            img.save(dst, 'WebP', quality=quality, optimize=True)
            return True
    except Exception as e:
        print(f"[ERROR] Failed to convert {src}: {e}")
        return False

def process_images(public_dir: Path, out_dir: Path, webp_config: dict, quality: int = 85, keep_originals: bool = False, no_webp: bool = False) -> dict:
    webp_enabled = not no_webp and (webp_config.get("enabled", True) if webp_config else True)
    if not webp_enabled or not PILLOW_AVAILABLE:
        print("[SKIP] WebP conversion disabled" if webp_enabled else "[SKIP] Pillow not available")
        return {}
    if webp_config:
        quality = webp_config.get("quality", quality)
        keep_originals = webp_config.get("keepOriginals", keep_originals)
    print(f"[WEBP] quality={quality}, keepOriginals={keep_originals}")
    path_mapping, assets_dir = {}, out_dir / "assets"
    if not public_dir.exists(): return path_mapping
    image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    for src in public_dir.rglob("*"):
        if not src.is_file(): continue
        rel = src.relative_to(public_dir)
        dst = assets_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() in image_exts:
            webp_dst = dst.parent / (src.stem + '.webp')
            if convert_image_to_webp(src, webp_dst, quality):
                orig_size, webp_size = src.stat().st_size, webp_dst.stat().st_size
                print(f"[WEBP] {rel} -> {rel.parent / (src.stem + '.webp')} ({(orig_size - webp_size) / orig_size * 100:.1f}% smaller)")
                path_mapping[f"/assets/{rel.as_posix()}"] = f"/assets/{(rel.parent / (src.stem + '.webp')).as_posix()}"
                if keep_originals: shutil.copy2(src, dst)
            else: shutil.copy2(src, dst)
        elif src.suffix.lower() == '.css':
            dst.write_text(minify_css(src.read_text(encoding="utf-8")), encoding="utf-8")
        else: shutil.copy2(src, dst)
    return path_mapping

def update_html_refs(content: str, mapping: dict) -> str:
    if not mapping: return content
    def replace_src(m):
        src = m.group(1).strip('"\'')
        if src.startswith(('http://', 'https://')): return m.group(0)
        for v in [src, src.lstrip('/'), f"assets/{src}" if not src.startswith('assets/') else src]:
            if v in mapping: return m.group(0).replace(m.group(1), f'"{mapping[v]}"')
        return m.group(0)
    return re.sub(r'src=(["\'][^"\']*["\'])', replace_src, content)

def build(args):
    root, content_dir, public_dir, out_dir = Path.cwd(), Path.cwd() / args.content, Path.cwd() / args.public, Path.cwd() / args.out
    if args.clean and out_dir.exists():
        shutil.rmtree(out_dir)
        print(f"[CLEAN] Removed {out_dir}")
    if args.verbose: print(f"[INFO] Content: {content_dir}, Public: {public_dir}, Output: {out_dir}")
    site = read_site(root / args.site)
    site_title, site_title_html = site.get("title", "singlecmdblog"), site.get("site_title", site.get("title", "singlecmdblog"))
    site_url, site_lang = site.get("siteUrl", ""), site.get("lang", "en")
    presentation_html = build_presentation_section(site.get("presentation", {}), args.base_url)
    social_links_html = build_social_links(site.get("social", {}), args.base_url)
    pal_css = palette_override(site.get("palette"), site.get("paletteDark"))
    favicon_url = make_asset_url(site.get("favicon"), args.base_url)
    default_thumb_url = make_asset_url(site.get("defaultThumbnail"), args.base_url)
    theme_css_url, theme_rel = None, None
    theme = site.get("theme")
    if isinstance(theme, str) and theme.strip():
        t = theme.strip()
        if t.startswith(("http://", "https://")): theme_css_url = t
        elif t.endswith(".css"): theme_rel = t.lstrip("/") if not t.startswith("assets/") else t[len("assets/"):]
        else: theme_rel = f"themes/{slugify(t)}.css"
    else:
        theme_rel = site.get("themeCss", "themes/default.css")
        if theme_rel.startswith(("http://", "https://")): theme_css_url, theme_rel = theme_rel, None
        elif theme_rel: theme_rel = theme_rel.lstrip("/"); theme_rel = theme_rel[len("assets/"):] if theme_rel.startswith("assets/") else theme_rel
    if theme_rel:
        theme_css_url = args.base_url.rstrip("/") + "/assets/" + theme_rel
        if not (public_dir / theme_rel).exists():
            print(f"[WARN] Theme CSS not found: {public_dir / theme_rel}")
            theme_css_url = None
    posts, pages = collect_entries(content_dir, include_drafts=args.include_drafts)
    posts.sort(key=lambda p: p["date_obj"], reverse=True)
    if args.verbose: print(f"[INFO] Found {len(posts)} posts and {len(pages)} pages")
    cat_map = {}
    for p in posts:
        if not p["categories"]: cat_map.setdefault("uncategorized", ("Uncategorized", []))[1].append(p)
        else:
            for name, slug in zip(p["categories"], p["categories_slug"]):
                cat_map.setdefault(slug, (name, []))[1].append(p)
    categories_sorted = sorted([(v[0], k) for k, v in cat_map.items()], key=lambda x: x[0].lower())
    nav_html = build_nav(site_title, args.base_url, categories_sorted, pages, social_links_html)
    rendered = {}
    rendered["/index.html"] = minify_html(render_page(site_title_html, build_ordered_list(posts, args.base_url, default_thumb_url), site_title, args.base_url, pal_css, nav_html, favicon_url, theme_css_url, site.get("description", ""), presentation_html, site_title, lang=site_lang))
    for slug, pd in pages.items():
        rendered[f"/{slug}.html"] = minify_html(render_page(f"{pd['title']} - {site_title_html}", md_render(pd["md"]), site_title, args.base_url, pal_css, nav_html, favicon_url, theme_css_url, site.get("description", ""), "", pd['title'], lang=site_lang))
    for p in posts:
        chips = " ".join(f'<a class="chip" href="{args.base_url}category/{s}.html">{html.escape(n)}</a>' for n, s in zip(p["categories"], p["categories_slug"]))
        meta_parts = [f'<span>{p["date_str"]}</span>']
        if p.get("author"): meta_parts.append(f'<span>👤 By {html.escape(p["author"])}</span>')
        if p.get("min_read"): meta_parts.append(f'<span>⌛ {html.escape(str(p["min_read"]))} min read</span>')
        if chips: meta_parts.append(chips)
        head = f'<div class="postmeta">{"".join(meta_parts)}</div>'
        thumb_html = ""
        if p.get("thumbnail_on_article") and p.get("thumbnail"):
            img_url = make_asset_url(p["thumbnail"], args.base_url)
            if img_url: thumb_html = f'<div class="article-thumbnail"><img src="{html.escape(img_url)}" alt="Thumbnail for {html.escape(p["title"])}" loading="lazy"></div>'
        rendered[f"/{p['slug']}.html"] = minify_html(render_page(f"{p['title']} - {site_title_html}", head + thumb_html + md_render(p["md"]), site_title, args.base_url, pal_css, nav_html, favicon_url, theme_css_url, site.get("description", ""), "", p['title'], lang=site_lang))
    for slug, (name, plist) in cat_map.items():
        plist_sorted = sorted(plist, key=lambda p: p["date_obj"], reverse=True)
        rendered[f"/category/{slug}.html"] = minify_html(render_page(f"Category · {name} - {site_title_html}", build_ordered_list(plist_sorted, args.base_url, default_thumb_url), site_title, args.base_url, pal_css, nav_html, favicon_url, theme_css_url, site.get("description", ""), "", f"Category · {name}"))
    if args.serve:
        _MemHandler.pages, _MemHandler.public_dir = rendered, public_dir if public_dir.exists() else None
        srv = HTTPServer((args.host, args.port), _MemHandler)
        print(f"[SERVE] http://{args.host}:{args.port}")
        try: srv.serve_forever()
        except KeyboardInterrupt: print("\n[STOP]"); srv.server_close()
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    path_mapping = process_images(public_dir, out_dir, site.get("webp", {}), args.webp_quality, args.keep_originals, args.no_webp)
    if not path_mapping and public_dir.exists():
        (out_dir / "assets").mkdir(parents=True, exist_ok=True)
        for src in public_dir.rglob("*"):
            if src.is_file():
                rel, dst = src.relative_to(public_dir), out_dir / "assets" / src.relative_to(public_dir)
                dst.parent.mkdir(parents=True, exist_ok=True)
                if src.suffix.lower() == '.css': dst.write_text(minify_css(src.read_text(encoding="utf-8")), encoding="utf-8")
                else: shutil.copy2(src, dst)
    for route, doc in rendered.items():
        if path_mapping: doc = update_html_refs(doc, path_mapping)
        out_file = out_dir / route.lstrip("/")
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(doc, encoding="utf-8")
        bytes_ok(out_file, args.max_bytes)
    if site_url:
        (out_dir / "sitemap.xml").write_text(generate_sitemap(site_url, posts, pages, cat_map, args.base_url), encoding="utf-8")
        print(f"[OK] sitemap.xml generated with {len(posts) + len(pages) + len(cat_map) + 1} URLs")
    else: print("[SKIP] sitemap.xml - no siteUrl")
    (out_dir / "robots.txt").write_text(generate_robots_txt(site.get("robotsTxt", {}), site_url, args.base_url), encoding="utf-8")
    print("[OK] robots.txt generated")
    print(f"[DONE] {len(posts)} post(s), {len(cat_map)} category page(s) @ {time.strftime('%Y-%m-%d %H:%M:%S')}")
    if path_mapping: print(f"[INFO] {len(path_mapping)} image(s) converted to WebP")

if __name__ == "__main__":
    build(parse_args())
