"""Extract PDF tables and headings as clean Markdown."""

from __future__ import annotations

from .extractor import PDFTableExtractor
from .models import ExtractedDocument, Heading, Table, TableCell
from .options import ExtractionOptions

__version__ = "0.1.0"

__all__ = [
    "ExtractedDocument",
    "ExtractionOptions",
    "Heading",
    "PDFTableExtractor",
    "Table",
    "TableCell",
    "__version__",
]
