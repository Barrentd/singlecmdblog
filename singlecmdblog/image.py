"""Image processing and WebP conversion for SingleCmdBlog."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from .utils import minify_css

if TYPE_CHECKING:
    from .config import WebPConfig

# Check for Pillow availability
try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False
    Image = None  # type: ignore


def is_pillow_available() -> bool:
    """Check if Pillow is available for image processing."""
    return PILLOW_AVAILABLE


def convert_image_to_webp(src_path: Path, dst_path: Path, quality: int = 85) -> bool:
    """
    Convert an image to WebP format.

    Args:
        src_path: Source image path
        dst_path: Destination WebP path
        quality: WebP quality (1-100)

    Returns:
        True if conversion succeeded, False otherwise
    """
    if not PILLOW_AVAILABLE or Image is None:
        return False

    try:
        with Image.open(src_path) as img:
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                if img.mode in ("RGBA", "LA"):
                    alpha = img.split()[-1] if img.mode == "RGBA" else img.split()[1]
                    background.paste(img, mask=alpha)
                    img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            # Save as WebP
            img.save(dst_path, "WebP", quality=quality, optimize=True)
            return True

    except Exception as e:
        print(f"[ERROR] Failed to convert {src_path} to WebP: {e}")
        return False


def should_convert_to_webp(file_path: Path) -> bool:
    """
    Check if a file should be converted to WebP.

    Args:
        file_path: Path to the file

    Returns:
        True if the file is a convertible image format
    """
    image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}
    return file_path.suffix.lower() in image_extensions


def process_images(
    public_dir: Path,
    out_dir: Path,
    webp_config: "WebPConfig",
    cli_quality: int | None = None,
    cli_keep_originals: bool | None = None,
    cli_no_webp: bool = False
) -> dict[str, str]:
    """
    Process images: convert to WebP and copy assets.

    Args:
        public_dir: Source public directory
        out_dir: Output directory
        webp_config: WebP configuration from site.json
        cli_quality: CLI override for quality
        cli_keep_originals: CLI override for keeping originals
        cli_no_webp: CLI flag to disable WebP conversion

    Returns:
        Dictionary mapping old asset paths to new paths
    """
    # Determine if WebP is enabled
    webp_enabled = webp_config.enabled and not cli_no_webp

    if not webp_enabled or not PILLOW_AVAILABLE:
        if not PILLOW_AVAILABLE:
            print("[SKIP] Image conversion disabled - Pillow not available")
        elif not webp_enabled:
            print("[SKIP] WebP conversion disabled by configuration")
        return {}

    # Get conversion parameters (CLI overrides config)
    quality = cli_quality if cli_quality is not None else webp_config.quality
    keep_originals = cli_keep_originals if cli_keep_originals is not None else webp_config.keep_originals

    print(f"[WEBP] Starting conversion with quality={quality}, keepOriginals={keep_originals}")

    path_mapping: dict[str, str] = {}
    assets_dir = out_dir / "assets"

    if not public_dir.exists():
        return path_mapping

    conversion_count = 0

    for src in public_dir.rglob("*"):
        if not src.is_file():
            continue

        rel_path = src.relative_to(public_dir)
        dst = assets_dir / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)

        if should_convert_to_webp(src):
            # Create WebP filename
            webp_name = src.stem + ".webp"
            webp_dst = dst.parent / webp_name
            webp_rel = rel_path.parent / webp_name

            # Convert to WebP
            if convert_image_to_webp(src, webp_dst, quality):
                original_size = src.stat().st_size
                webp_size = webp_dst.stat().st_size
                savings = ((original_size - webp_size) / original_size * 100) if original_size > 0 else 0

                print(f"[WEBP] {rel_path} -> {webp_rel} ({webp_size} bytes, {savings:.1f}% smaller)")
                conversion_count += 1

                # Map old path to new path
                old_url = f"/assets/{rel_path.as_posix()}"
                new_url = f"/assets/{webp_rel.as_posix()}"
                path_mapping[old_url] = new_url

                # Keep original if requested
                if keep_originals:
                    shutil.copy2(src, dst)
                    print(f"[COPY] Original kept: {rel_path}")
            else:
                # Conversion failed, copy original
                shutil.copy2(src, dst)
                print(f"[COPY] Conversion failed, original copied: {rel_path}")
        else:
            # Non-image file
            if src.suffix.lower() == ".css":
                css_content = src.read_text(encoding="utf-8")
                minified_css = minify_css(css_content)
                dst.write_text(minified_css, encoding="utf-8")
                print(f"[MIN] Minified CSS: {rel_path}")
            else:
                shutil.copy2(src, dst)

    if conversion_count > 0:
        print(f"[WEBP] Successfully converted {conversion_count} image(s) to WebP")

    return path_mapping


def copy_assets(public_dir: Path, out_dir: Path) -> None:
    """
    Copy all assets without WebP conversion.

    Args:
        public_dir: Source public directory
        out_dir: Output directory
    """
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    if not public_dir.exists():
        return

    for src in public_dir.rglob("*"):
        if not src.is_file():
            continue

        rel_path = src.relative_to(public_dir)
        dst = assets_dir / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)

        if src.suffix.lower() == ".css":
            css_content = src.read_text(encoding="utf-8")
            minified_css = minify_css(css_content)
            dst.write_text(minified_css, encoding="utf-8")
            print(f"[MIN] Minified CSS: {rel_path}")
        else:
            shutil.copy2(src, dst)


def update_html_image_references(html_content: str, path_mapping: dict[str, str]) -> str:
    """
    Update image references in HTML with new WebP paths.

    Args:
        html_content: HTML content to update
        path_mapping: Dictionary of old paths to new paths

    Returns:
        Updated HTML content
    """
    if not path_mapping:
        return html_content

    def replace_src(match: re.Match[str]) -> str:
        full_match = match.group(0)
        src_value = match.group(1)

        # Clean the URL
        clean_src = src_value.strip("\"'")

        # Skip absolute URLs
        if clean_src.startswith(("http://", "https://")):
            return full_match

        # Try different path variants
        variants = [
            clean_src,
            clean_src.lstrip("/"),
            f"assets/{clean_src}" if not clean_src.startswith("assets/") else clean_src,
        ]

        for variant in variants:
            if variant in path_mapping:
                new_src = path_mapping[variant]
                return full_match.replace(src_value, f'"{new_src}"')

        return full_match

    # Pattern to capture src="..." or src='...'
    return re.sub(r'src=(["\'][^"\']*["\'])', replace_src, html_content)
