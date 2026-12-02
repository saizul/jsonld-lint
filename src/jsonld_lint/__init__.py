"""Lint JSON-LD structured data in HTML pages."""

from .core import RULES, Finding, Result, extract, lint_blocks, lint_html

__all__ = ["RULES", "Finding", "Result", "extract", "lint_blocks", "lint_html"]
__version__ = "0.1.0"
