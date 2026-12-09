"""Configuration for PDF table extraction."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ExtractionOptions"]


@dataclass(frozen=True, slots=True)
class ExtractionOptions:
    """Options controlling table extraction and Markdown output."""

    include_headings: bool = True
    heading_level_offset: int = 0
    merge_multi_page: bool = True
    min_table_rows: int = 2
    min_table_cols: int = 2
    include_metadata_comments: bool = True
    table_format: str = "gfm"  # "gfm" or "simple"

    def __post_init__(self) -> None:
        if self.min_table_rows < 1:
            raise ValueError("min_table_rows must be >= 1")
        if self.min_table_cols < 1:
            raise ValueError("min_table_cols must be >= 1")
        if self.table_format not in ("gfm", "simple"):
            raise ValueError(f"unknown table_format: {self.table_format}")
