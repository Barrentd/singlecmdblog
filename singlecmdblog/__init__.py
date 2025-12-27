"""
SingleCmdBlog - A lightweight static blog generator.

Write it in markdown, build it in one command, ship it.
"""

__version__ = "2.0.0"
__author__ = "Bertrand Vlt"
__license__ = "MIT"

from .builder import build
from .config import SiteConfig, load_config
from .parser import parse_front_matter, parse_date

__all__ = [
    "build",
    "SiteConfig",
    "load_config",
    "parse_front_matter",
    "parse_date",
    "__version__",
]
