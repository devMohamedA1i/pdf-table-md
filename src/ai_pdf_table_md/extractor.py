"""Core extraction logic using pdfplumber and pypdf."""

from __future__ import annotations

from pathlib import Path

import pdfplumber
import pypdf

from .models import ExtractedDocument, Heading, Table, TableCell
from .options import ExtractionOptions

__all__ = ["PDFTableExtractor"]


class PDFTableExtractor:
    """Extract tables and headings from PDF and render as Markdown."""

    def __init__(self, options: ExtractionOptions | None = None) -> None:
        self.options = options or ExtractionOptions()

    def extract(self, pdf_path: str | Path) -> str:
        """Extract tables and return as Markdown string."""
        doc = self.extract_document(pdf_path)
        return self._render_markdown(doc)

    def extract_document(self, pdf_path: str | Path) -> ExtractedDocument:
        """Extract full document structure."""
        path = Path(pdf_path)

        # Extract tables with pdfplumber
        tables = self._extract_tables(path)

        # Extract headings with pypdf
        headings = self._extract_headings(path)

        # Associate tables with headings
        if self.options.include_headings:
            tables = self._associate_headings(tables, headings)

        # Merge multi-page tables
        if self.options.merge_multi_page:
            tables = self._merge_multi_page_tables(tables)

        # Filter by size
        tables = [
            t
            for t in tables
            if t.num_rows >= self.options.min_table_rows
            and t.num_cols >= self.options.min_table_cols
        ]

        # Get page count
        with pdfplumber.open(path) as pdf:
            page_count = len(pdf.pages)

        return ExtractedDocument(
            tables=tables,
            headings=headings,
            source_path=str(path),
            page_count=page_count,
        )

    def extract_to_files(self, pdf_path: str | Path, output_dir: str | Path) -> list[Path]:
        """Extract tables and write each to a separate Markdown file."""
        path = Path(pdf_path)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        doc = self.extract_document(path)
        written: list[Path] = []

        for i, table in enumerate(doc.tables):
            md = self._render_table_markdown(table, doc.headings)
            out_file = output_path / f"{path.stem}_table_{i + 1}.md"
            out_file.write_text(md, encoding="utf-8")
            written.append(out_file)

        return written

    def _extract_tables(self, path: Path) -> list[Table]:
        tables: list[Table] = []

        with pdfplumber.open(path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                extracted = page.extract_tables()
                if not extracted:
                    continue

                for table_data in extracted:
                    if not table_data or len(table_data) < self.options.min_table_rows:
                        continue

                    # Convert to TableCell objects
                    rows: list[list[TableCell]] = []
                    for row_idx, row in enumerate(table_data):
                        cells: list[TableCell] = []
                        for col_idx, cell_text in enumerate(row):
                            text = cell_text or ""
                            cells.append(TableCell(text=text, row=row_idx, col=col_idx))
                        rows.append(cells)

                    # Get table bbox if available
                    bbox = None
                    try:
                        page_tables = page.find_tables()
                        if page_tables:
                            bbox = page_tables[0].bbox
                    except Exception:
                        pass

                    tables.append(
                        Table(
                            rows=rows,
                            page_start=page_num,
                            page_end=page_num,
                            bbox=bbox,
                        )
                    )

        return tables

    def _extract_headings(self, path: Path) -> list[Heading]:
        """Extract headings using pypdf's outline/font analysis."""
        headings: list[Heading] = []

        try:
            reader = pypdf.PdfReader(str(path))
            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                if not text:
                    continue

                # Simple heuristic: lines that are short, title-case, or all caps
                lines = text.split("\n")
                y_pos = 0.0  # Approximate
                for line in lines:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    if self._looks_like_heading(stripped):
                        level = self._estimate_heading_level(stripped)
                        headings.append(
                            Heading(
                                text=stripped,
                                level=level,
                                page=page_num,
                                y_position=y_pos,
                            )
                        )
                    y_pos += 1
        except Exception:
            pass

        return headings

    def _looks_like_heading(self, text: str) -> bool:
        """Heuristic to detect heading-like text."""
        if len(text) > 100:
            return False
        if len(text) < 3:
            return False
        # Title case or all caps
        if text.istitle() or text.isupper():
            return True
        # Ends with colon (common in PDFs)
        return bool(text.endswith(":"))

    def _estimate_heading_level(self, text: str) -> int:
        """Estimate heading level from text properties."""
        if text.isupper():
            return 1
        if text.istitle():
            return 2
        return 3

    def _associate_headings(self, tables: list[Table], headings: list[Heading]) -> list[Table]:
        """Associate each table with the nearest preceding heading."""
        if not headings:
            return tables

        # Sort headings by page then y_position
        sorted_headings = sorted(headings, key=lambda h: (h.page, h.y_position))

        updated_tables = []
        for table in tables:
            # Find the last heading before or on the same page as table start
            associated: Heading | None = None
            for heading in sorted_headings:
                if heading.page <= table.page_start:
                    associated = heading
                else:
                    break

            if associated:
                new_table = Table(
                    rows=table.rows,
                    page_start=table.page_start,
                    page_end=table.page_end,
                    bbox=table.bbox,
                    heading=associated.text,
                    heading_level=associated.level + self.options.heading_level_offset,
                    metadata=table.metadata,
                )
                updated_tables.append(new_table)
            else:
                updated_tables.append(table)

        return updated_tables

    def _merge_multi_page_tables(self, tables: list[Table]) -> list[Table]:
        """Merge tables that appear to be continuations across pages."""
        if not tables:
            return tables

        # Sort by page
        sorted_tables = sorted(tables, key=lambda t: t.page_start)
        merged: list[Table] = []
        current = sorted_tables[0]

        for next_table in sorted_tables[1:]:
            if self._should_merge(current, next_table):
                current = self._merge_tables(current, next_table)
            else:
                merged.append(current)
                current = next_table

        merged.append(current)
        return merged

    def _should_merge(self, table1: Table, table2: Table) -> bool:
        """Determine if two tables should be merged."""
        # Must be on consecutive pages
        if table2.page_start != table1.page_end + 1:
            return False

        # Must have same number of columns
        if table1.num_cols != table2.num_cols:
            return False

        # Headers should match (first row)
        if table1.rows and table2.rows:
            header1 = [c.text.strip() for c in table1.rows[0]]
            header2 = [c.text.strip() for c in table2.rows[0]]
            if header1 != header2:
                return False

        return True

    def _merge_tables(self, table1: Table, table2: Table) -> Table:
        """Merge two tables."""
        # Skip header of second table
        merged_rows = table1.rows + table2.rows[1:]

        return Table(
            rows=merged_rows,
            page_start=table1.page_start,
            page_end=table2.page_end,
            bbox=table1.bbox,
            heading=table1.heading,
            heading_level=table1.heading_level,
            metadata=table1.metadata,
        )

    def _render_markdown(self, doc: ExtractedDocument) -> str:
        """Render full document as Markdown."""
        parts: list[str] = []

        if doc.tables:
            # Group tables by heading
            heading_groups: dict[str | None, list[Table]] = {}
            for table in doc.tables:
                key = table.heading
                if key not in heading_groups:
                    heading_groups[key] = []
                heading_groups[key].append(table)

            for heading_text, tables in heading_groups.items():
                if heading_text and self.options.include_headings:
                    level = max(1, tables[0].heading_level) if tables else 1
                    parts.append("#" * level + f" {heading_text}\n")

                for i, table in enumerate(tables):
                    if self.options.include_metadata_comments:
                        pages = f"{table.page_start}"
                        if table.page_end != table.page_start:
                            pages += f"-{table.page_end}"
                        parts.append(f"<!-- Table {i + 1}: Page {pages} -->")

                    parts.append(table.to_markdown(self.options.table_format))
                    parts.append("")  # Blank line between tables

        return "\n".join(parts).strip() + "\n"

    def _render_table_markdown(self, table: Table, headings: list[Heading]) -> str:
        """Render a single table with its heading as Markdown."""
        parts: list[str] = []

        if table.heading and self.options.include_headings:
            level = max(1, table.heading_level)
            parts.append("#" * level + f" {table.heading}\n")

        if self.options.include_metadata_comments:
            pages = f"{table.page_start}"
            if table.page_end != table.page_start:
                pages += f"-{table.page_end}"
            parts.append(f"<!-- Table: Page {pages} -->")

        parts.append(table.to_markdown(self.options.table_format))

        return "\n".join(parts).strip() + "\n"
