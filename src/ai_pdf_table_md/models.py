"""Data models for extracted tables and headings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

__all__ = ["TableCell", "Table", "Heading", "ExtractedDocument"]


@dataclass(frozen=True, slots=True)
class TableCell:
    """A single table cell."""

    text: str
    row: int
    col: int
    rowspan: int = 1
    colspan: int = 1

    def is_empty(self) -> bool:
        return not self.text or not self.text.strip()


@dataclass(frozen=True, slots=True)
class Table:
    """An extracted table with metadata."""

    rows: list[list[TableCell]]
    page_start: int
    page_end: int
    bbox: tuple[float, float, float, float] | None = None
    heading: str | None = None
    heading_level: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def num_rows(self) -> int:
        return len(self.rows)

    @property
    def num_cols(self) -> int:
        return max((len(row) for row in self.rows), default=0)

    def to_markdown(self, format: str = "gfm") -> str:
        """Convert table to Markdown."""
        if not self.rows:
            return ""

        # Build header row
        header_cells = self.rows[0]
        header = [cell.text.strip() for cell in header_cells]

        # Determine alignment from second row if available
        alignments: list[str] = []
        if len(self.rows) > 1:
            for cell in self.rows[1]:
                text = cell.text.strip()
                # Heuristic: numeric columns right-aligned
                if text.replace(",", "").replace(".", "").replace("-", "").isdigit():
                    alignments.append("right")
                else:
                    alignments.append("left")
        else:
            alignments = ["left"] * len(header)

        if format == "gfm":
            return self._to_gfm(header, self.rows[1:], alignments)
        return self._to_simple(header, self.rows[1:])

    def _to_gfm(
        self,
        header: list[str],
        data_rows: list[list[TableCell]],
        alignments: list[str],
    ) -> str:
        lines = []

        # Header
        lines.append("| " + " | ".join(header) + " |")

        # Alignment row
        align_markers = []
        for align in alignments:
            if align == "right":
                align_markers.append("---:")
            elif align == "center":
                align_markers.append(":---:")
            else:
                align_markers.append(":---")
        lines.append("| " + " | ".join(align_markers) + " |")

        # Data rows
        for row in data_rows:
            cells = [cell.text.strip().replace("|", "\\|") for cell in row]
            # Pad if needed
            while len(cells) < len(header):
                cells.append("")
            lines.append("| " + " | ".join(cells[: len(header)]) + " |")

        return "\n".join(lines)

    def _to_simple(self, header: list[str], data_rows: list[list[TableCell]]) -> str:
        lines = [" | ".join(header)]
        for row in data_rows:
            cells = [cell.text.strip() for cell in row]
            while len(cells) < len(header):
                cells.append("")
            lines.append(" | ".join(cells[: len(header)]))
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class Heading:
    """A document heading."""

    text: str
    level: int  # 1 = h1, 2 = h2, etc.
    page: int
    y_position: float


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """Complete extracted document with tables and headings."""

    tables: list[Table]
    headings: list[Heading]
    source_path: str
    page_count: int
