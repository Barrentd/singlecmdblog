"""Development server with hot reload for SingleCmdBlog."""

from __future__ import annotations

import mimetypes
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Callable


class DevHandler(BaseHTTPRequestHandler):
    """HTTP request handler for development server."""

    pages: dict[str, str] = {}
    public_dir: Path | None = None
    verbose: bool = False

    def log_message(self, format: str, *args) -> None:
        """Override to control logging based on verbose flag."""
        if self.verbose:
            super().log_message(format, *args)

    def do_GET(self) -> None:
        """Handle GET requests."""
        route = self.path

        # Normalize route
        if route == "/" or route.endswith("/"):
            route = "/index.html"
        if route.startswith("//"):
            route = route[1:]

        # Try to serve from in-memory pages
        page = self.pages.get(route)
        if page is not None:
            self._send_html(page)
            return

        # Try to serve static files from /assets/
        if route.startswith("/assets/") and self.public_dir:
            rel_path = route[len("/assets/"):]
            file_path = (self.public_dir / rel_path).resolve()

            # Security check: ensure file is within public_dir
            if file_path.is_file() and str(file_path).startswith(str(self.public_dir.resolve())):
                self._send_file(file_path)
                return

        # 404
        self._send_404()

    def _send_html(self, content: str) -> None:
        """Send HTML response."""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))

    def _send_file(self, path: Path) -> None:
        """Send file response."""
        content_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.end_headers()
        with path.open("rb") as f:
            shutil.copyfileobj(f, self.wfile)

    def _send_404(self) -> None:
        """Send 404 response."""
        self.send_response(404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"404 Not Found")


class FileWatcher:
    """Watch files for changes and trigger callbacks."""

    def __init__(
        self,
        directories: list[Path],
        callback: Callable[[], None],
        extensions: set[str] | None = None,
        interval: float = 1.0
    ):
        """
        Initialize file watcher.

        Args:
            directories: Directories to watch
            callback: Function to call when files change
            extensions: File extensions to watch (None = all)
            interval: Check interval in seconds
        """
        self.directories = directories
        self.callback = callback
        self.extensions = extensions or {".md", ".json", ".css", ".html"}
        self.interval = interval
        self._stop = False
        self._thread: threading.Thread | None = None
        self._file_times: dict[Path, float] = {}

    def start(self) -> None:
        """Start watching for file changes."""
        self._stop = False
        self._file_times = self._get_file_times()
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop watching for file changes."""
        self._stop = True
        if self._thread:
            self._thread.join(timeout=2.0)

    def _get_file_times(self) -> dict[Path, float]:
        """Get modification times for all watched files."""
        times: dict[Path, float] = {}
        for directory in self.directories:
            if not directory.exists():
                continue
            for file_path in directory.rglob("*"):
                if file_path.is_file() and file_path.suffix in self.extensions:
                    try:
                        times[file_path] = file_path.stat().st_mtime
                    except OSError:
                        pass
        return times

    def _watch_loop(self) -> None:
        """Main watch loop."""
        while not self._stop:
            time.sleep(self.interval)
            new_times = self._get_file_times()

            # Check for changes
            changed = False
            for path, mtime in new_times.items():
                if path not in self._file_times or self._file_times[path] != mtime:
                    changed = True
                    print(f"[WATCH] Changed: {path}")
                    break

            # Check for deleted files
            if not changed:
                for path in self._file_times:
                    if path not in new_times:
                        changed = True
                        print(f"[WATCH] Deleted: {path}")
                        break

            if changed:
                self._file_times = new_times
                try:
                    self.callback()
                except Exception as e:
                    print(f"[ERROR] Rebuild failed: {e}")


def run_dev_server(
    pages: dict[str, str],
    public_dir: Path | None,
    host: str = "127.0.0.1",
    port: int = 8080,
    verbose: bool = False,
    watch_dirs: list[Path] | None = None,
    rebuild_callback: Callable[[], dict[str, str]] | None = None
) -> None:
    """
    Run the development server.

    Args:
        pages: Dictionary of route -> HTML content
        public_dir: Directory for static assets
        host: Server host
        port: Server port
        verbose: Whether to log all requests
        watch_dirs: Directories to watch for changes (enables hot reload)
        rebuild_callback: Function to call to rebuild (should return new pages dict)
    """
    DevHandler.pages = pages
    DevHandler.public_dir = public_dir
    DevHandler.verbose = verbose

    server = HTTPServer((host, port), DevHandler)

    # Set up file watcher if directories provided
    watcher: FileWatcher | None = None
    if watch_dirs and rebuild_callback:
        def on_change() -> None:
            print("[REBUILD] Rebuilding site...")
            try:
                new_pages = rebuild_callback()
                DevHandler.pages = new_pages
                print("[REBUILD] Done! Refresh your browser.")
            except Exception as e:
                print(f"[ERROR] Rebuild failed: {e}")

        watcher = FileWatcher(watch_dirs, on_change)
        watcher.start()
        print(f"[WATCH] Watching for changes in: {', '.join(str(d) for d in watch_dirs)}")

    print(f"[SERVE] http://{host}:{port}")
    print(f"[SERVE] HTML from memory; static from {public_dir}/ at /assets/")
    print("[SERVE] Press Ctrl+C to stop")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[STOP] Shutting down...")
    finally:
        if watcher:
            watcher.stop()
        server.server_close()
        print("[STOP] Server stopped")
