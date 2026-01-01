"""Search index generation for SingleCmdBlog."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .types import Post


def generate_search_index(posts: list["Post"], base_url: str) -> str:
    """
    Generate a JSON search index for client-side search.

    Args:
        posts: List of posts to index
        base_url: Base URL for links

    Returns:
        JSON string containing the search index
    """
    index: list[dict[str, str | list[str]]] = []

    for post in posts:
        # Extract plain text from markdown for searchable content
        content = _extract_text(post.md)

        entry = {
            "slug": post.slug,
            "url": f"{base_url}{post.slug}.html",
            "title": post.title,
            "subtitle": post.subtitle,
            "excerpt": post.excerpt,
            "content": content[:500],  # Limit content length
            "date": post.date_str,
            "categories": post.categories,
            "author": post.author,
        }
        index.append(entry)

    return json.dumps(index, ensure_ascii=False, separators=(",", ":"))


def _extract_text(markdown: str) -> str:
    """
    Extract plain text from markdown content.

    Args:
        markdown: Markdown content

    Returns:
        Plain text content
    """
    text = markdown

    # Remove code blocks
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`]+`", "", text)

    # Remove headers markers
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)

    # Remove links but keep text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # Remove images
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", "", text)

    # Remove emphasis markers
    text = re.sub(r"[*_]{1,3}([^*_]+)[*_]{1,3}", r"\1", text)

    # Remove blockquotes
    text = re.sub(r"^>\s*", "", text, flags=re.MULTILINE)

    # Remove horizontal rules
    text = re.sub(r"^[-*_]{3,}$", "", text, flags=re.MULTILINE)

    # Collapse whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# Client-side search JavaScript
SEARCH_JS = '''
(function() {
    var searchInput = document.getElementById('searchInput');
    var searchResults = document.getElementById('searchResults');
    var searchIndex = null;

    if (!searchInput || !searchResults) return;

    // Load search index
    fetch('search-index.json')
        .then(function(response) { return response.json(); })
        .then(function(data) { searchIndex = data; })
        .catch(function(err) { console.warn('Search index not available:', err); });

    // Debounce function
    function debounce(fn, delay) {
        var timer = null;
        return function() {
            var args = arguments;
            clearTimeout(timer);
            timer = setTimeout(function() { fn.apply(null, args); }, delay);
        };
    }

    // Simple fuzzy match
    function fuzzyMatch(query, text) {
        if (!text) return false;
        query = query.toLowerCase();
        text = text.toLowerCase();
        return text.indexOf(query) !== -1;
    }

    // Search function
    function search(query) {
        if (!searchIndex || !query || query.length < 2) {
            searchResults.innerHTML = '';
            searchResults.style.display = 'none';
            return;
        }

        var results = searchIndex.filter(function(item) {
            return fuzzyMatch(query, item.title) ||
                   fuzzyMatch(query, item.subtitle) ||
                   fuzzyMatch(query, item.excerpt) ||
                   fuzzyMatch(query, item.content) ||
                   (item.categories && item.categories.some(function(c) { return fuzzyMatch(query, c); }));
        }).slice(0, 5);

        if (results.length === 0) {
            searchResults.innerHTML = '<div class="search-no-results">No results found</div>';
            searchResults.style.display = 'block';
            return;
        }

        var html = results.map(function(item) {
            return '<a href="' + item.url + '" class="search-result-item" role="option">' +
                   '<div class="search-result-title">' + escapeHtml(item.title) + '</div>' +
                   '<div class="search-result-excerpt">' + escapeHtml(item.excerpt || '') + '</div>' +
                   '</a>';
        }).join('');

        searchResults.innerHTML = html;
        searchResults.style.display = 'block';
    }

    function escapeHtml(text) {
        var div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Event listeners
    searchInput.addEventListener('input', debounce(function(e) {
        search(e.target.value.trim());
    }, 200));

    searchInput.addEventListener('focus', function() {
        if (searchInput.value.trim().length >= 2) {
            search(searchInput.value.trim());
        }
    });

    // Close on click outside
    document.addEventListener('click', function(e) {
        if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
            searchResults.style.display = 'none';
        }
    });

    // Keyboard navigation
    searchInput.addEventListener('keydown', function(e) {
        var items = searchResults.querySelectorAll('.search-result-item');
        var active = searchResults.querySelector('.search-result-item.active');
        var index = Array.prototype.indexOf.call(items, active);

        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (active) active.classList.remove('active');
            index = (index + 1) % items.length;
            if (items[index]) items[index].classList.add('active');
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (active) active.classList.remove('active');
            index = index <= 0 ? items.length - 1 : index - 1;
            if (items[index]) items[index].classList.add('active');
        } else if (e.key === 'Enter' && active) {
            e.preventDefault();
            window.location.href = active.href;
        } else if (e.key === 'Escape') {
            searchResults.style.display = 'none';
        }
    });
})();
'''

# Search CSS styles
SEARCH_CSS = '''
.search-container {
    position: relative;
    max-width: 400px;
    margin: 1rem auto;
}

.search-input {
    width: 100%;
    padding: 0.75rem 1rem;
    font-size: 1rem;
    border: 1px solid var(--card-border, #e5e7eb);
    border-radius: 0.5rem;
    background: var(--card, #f8fafc);
    color: var(--fg, #111);
}

.search-input:focus {
    outline: none;
    border-color: var(--accent, #3b82f6);
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.search-results {
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    background: var(--bg, #fff);
    border: 1px solid var(--card-border, #e5e7eb);
    border-radius: 0.5rem;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    display: none;
    z-index: 100;
    max-height: 400px;
    overflow-y: auto;
}

.search-result-item {
    display: block;
    padding: 0.75rem 1rem;
    text-decoration: none;
    color: var(--fg, #111);
    border-bottom: 1px solid var(--card-border, #e5e7eb);
}

.search-result-item:last-child {
    border-bottom: none;
}

.search-result-item:hover,
.search-result-item.active {
    background: var(--card, #f8fafc);
}

.search-result-title {
    font-weight: 600;
    margin-bottom: 0.25rem;
}

.search-result-excerpt {
    font-size: 0.875rem;
    color: var(--muted, #666);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.search-no-results {
    padding: 1rem;
    text-align: center;
    color: var(--muted, #666);
}
'''
