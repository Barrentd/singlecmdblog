# SingleCmdBlog

> Write it in markdown, build it in one command, ship it - The only three steps between your brilliant ideas and the internet.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## What is this?

SingleCmdBlog is a lightweight static blog generator written in Python. No databases, no complex build systems, no "oops I broke my site by updating a plugin" moments.

**Features:**

- Write in Markdown with full syntax support
- Dark/Light theme toggle with system preference detection
- Categories
- Mobile-friendly responsive design
- Fast as lightning (14KB page limit enforced!)
- RSS and Atom feeds
- Client-side search
- Pagination support
- Draft posts
- Hot reload development server
- WebP image conversion
- SEO-friendly (sitemap, robots.txt, meta tags)

## Live Demo

### **[View Live Demo](https://barrentd.github.io/singlecmdblog/)**

## Quick Start

```bash
# Clone the repository
git clone https://github.com/barrentd/singlecmdblog.git
cd singlecmdblog

# Install dependencies
pip install -r requirements.txt
```

### Write some content

Create a file in `content/my-first-post.md`:

```markdown
---
title: My First Post
date: 2024-01-01
categories: blog, thoughts
author: Your Name
---

This is easier than assembling IKEA furniture.
```

### Build and serve

```bash
python3 build.py --serve
```

Open http://localhost:8080 and you have a blog!

---

## Two Ways to Use SingleCmdBlog

### Option 1: Single File (Simple)

Use `build.py` - everything in one file, easy to understand and modify.

```bash
# Build the site
python3 build.py

# Build and serve locally
python3 build.py --serve

# Clean build with verbose output
python3 build.py --clean --verbose

# Include draft posts
python3 build.py --include-drafts
```

**Best for:** Quick setup, simple blogs, easy customization.

### Option 2: Modular Package (Advanced)

Use the `singlecmdblog` package - structured code with hot reload and more features.

```bash
# Build the site
python3 -m singlecmdblog

# Build and serve with hot reload
python3 -m singlecmdblog --serve --watch

# Clean build with verbose output
python3 -m singlecmdblog --clean --verbose
```

**Best for:** Larger projects, contributors, developers who want to extend the codebase.

---

## Command Line Options

### build.py (Single File)

| Option | Default | Description |
|--------|---------|-------------|
| `--content` | `content` | Content directory containing markdown files |
| `--public` | `public` | Static assets directory |
| `--out` | `build` | Output directory for generated site |
| `--site` | `site.json` | Site configuration file |
| `--base-url` | `/` | Base URL for the site |
| `--serve` | - | Start development server |
| `--clean` | - | Clean output directory before building |
| `--verbose` | - | Enable verbose output |
| `--include-drafts` | - | Include draft posts in the build |
| `--no-webp` | - | Disable WebP conversion |
| `--webp-quality` | `85` | WebP conversion quality (1-100) |
| `--keep-originals` | - | Keep original images alongside WebP |
| `--host` | `127.0.0.1` | Development server host |
| `--port` | `8080` | Development server port |

### singlecmdblog package (Modular)

All options from build.py plus:

| Option | Description |
|--------|-------------|
| `--watch` | Watch for file changes and auto-rebuild (requires --serve) |

---

## Configuration

Edit `site.json` to customize your blog:

```json
{
  "title": "My Blog",
  "site_title": "My Awesome Blog",
  "siteUrl": "https://example.com",
  "description": "A blog about things",
  "lang": "en",
  "favicon": "assets/favicon.ico",
  "defaultThumbnail": "assets/default-thumb.webp",
  "theme": "default",

  "social": {
    "github": "https://github.com/username",
    "twitter": "https://twitter.com/username",
    "linkedin": "https://linkedin.com/in/username"
  },

  "presentation": {
    "enabled": true,
    "title": "Welcome to my blog",
    "text": "I write about technology and life.",
    "photo": "assets/profile.webp"
  },

  "pagination": {
    "enabled": true,
    "postsPerPage": 10
  },

  "search": {
    "enabled": true,
    "placeholder": "Search posts..."
  },

  "rss": {
    "enabled": true,
    "maxItems": 20
  },

  "webp": {
    "enabled": true,
    "quality": 85,
    "keepOriginals": false
  },

  "robotsTxt": {
    "userAgent": "*",
    "allow": "/",
    "disallow": ["/admin/", "/private/"],
    "sitemap": true
  }
}
```

---

## Writing Posts

Create a `.md` file in `content/`. Start with front matter:

```markdown
---
title: Why Cats Rule the Internet
subtitle: A philosophical exploration
date: 2024-01-15
categories: cats, philosophy
author: Jane Doe
min_read: 5
thumbnail: assets/cat.webp
thumbnail_on_article: true
draft: false
---

# Your Content Here

Write your brilliant content using markdown...
```

### Front Matter Options

| Field | Required | Description |
|-------|----------|-------------|
| `title` | Yes | Post title |
| `subtitle` | No | Optional subtitle |
| `date` | No | Publication date (YYYY-MM-DD) |
| `categories` | No | Comma-separated categories |
| `author` | No | Author name |
| `min_read` | No | Estimated reading time in minutes |
| `thumbnail` | No | Thumbnail image path |
| `thumbnail_on_article` | No | Show thumbnail on article page |
| `draft` | No | Set to `true` to exclude from build |
| `page` | No | Set to `true` for static pages (not blog posts) |

### Creating Pages

For static pages (About, Contact, etc.), add `page: true`:

```markdown
---
title: About Me
page: true
---

# About

Information about you...
```

---

## Themes

SingleCmdBlog comes with three built-in themes:

- `default` - Clean, modern light/dark theme
- `forest` - Nature-inspired green tones
- `rose-pine` - Soft, warm color palette

Set your theme in `site.json`:

```json
{
  "theme": "rose-pine"
}
```

Or create custom themes in `public/themes/`.

---

## Project Structure

```
singlecmdblog/
├── build.py              # Single-file version (Option 1)
├── singlecmdblog/        # Modular package (Option 2)
│   ├── __init__.py
│   ├── __main__.py       # CLI entry point
│   ├── builder.py        # Build orchestration
│   ├── cli.py            # Argument parsing
│   ├── config.py         # Configuration handling
│   ├── image.py          # Image processing
│   ├── parser.py         # Markdown/front matter
│   ├── renderer.py       # HTML rendering
│   ├── rss.py            # Feed generation
│   ├── search.py         # Search index
│   ├── server.py         # Dev server with hot reload
│   ├── sitemap.py        # Sitemap generation
│   ├── types.py          # Type definitions
│   └── utils.py          # Utilities
├── content/              # Your markdown files
├── public/               # Static assets
│   ├── themes/           # CSS themes
│   └── icons/            # Social media icons
├── build/                # Generated output
├── tests/                # Test suite
├── site.json             # Configuration
└── requirements.txt      # Dependencies
```

---

## Docker

```bash
# Build the image
docker build -f Dockerfile -t singlecmdblog .

# Run it
docker run -p 8080:80 singlecmdblog
```

---

## Deployment

### GitHub Pages

The included GitHub Actions workflow automatically deploys to GitHub Pages:

1. Push your changes to `main`
2. The site builds automatically
3. Available at `https://username.github.io/repo-name/`

### Netlify

1. Build the site: `python3 build.py`
2. Drag and drop the `build/` folder to Netlify

### Any Static Host

Upload the contents of the `build/` directory to your hosting provider.

---

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Run with coverage
pytest --cov=singlecmdblog
```

### Type Checking

```bash
mypy singlecmdblog
```

### Linting

```bash
ruff check singlecmdblog
```

---

## Size Limits

SingleCmdBlog enforces page size limits for optimal performance:

| Page Type | Limit |
|-----------|-------|
| Index page | 14KB |
| Article pages | 30KB |
| Other pages | 14KB |

---

## Troubleshooting

### "Theme CSS file not found"

Create the theme file in `public/themes/` or use an existing theme:

```json
{
  "theme": "default"
}
```

### Images not converting to WebP

Install Pillow:

```bash
pip install Pillow
```

### Hot reload not working

Use the modular package with both `--serve` and `--watch`:

```bash
python3 -m singlecmdblog --serve --watch
```

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Credits

Created by [Bertrand Vlt](https://github.com/barrentd)

---

*Write it in markdown, build it in one command, ship it.*
