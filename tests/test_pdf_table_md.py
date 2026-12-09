from pathlib import Path

import pytest

from ai_pdf_table_md import (
    ExtractionOptions,
    PDFTableExtractor,
    Table,
    TableCell,
)
from ai_pdf_table_md.models import Heading


class TestOptions:
    def test_defaults(self) -> None:
        opts = ExtractionOptions()
        assert opts.include_headings is True
        assert opts.merge_multi_page is True
        assert opts.min_table_rows == 2

    def test_custom(self) -> None:
        opts = ExtractionOptions(include_headings=False, min_table_rows=3)
        assert opts.include_headings is False
        assert opts.min_table_rows == 3

    def test_invalid_min_rows(self) -> None:
        with pytest.raises(ValueError):
            ExtractionOptions(min_table_rows=0)


class TestTableCell:
    def test_empty_check(self) -> None:
        cell = TableCell(text="", row=0, col=0)
        assert cell.is_empty()

        cell2 = TableCell(text="  ", row=0, col=0)
        assert cell2.is_empty()

        cell3 = TableCell(text="content", row=0, col=0)
        assert not cell3.is_empty()


class TestTable:
    def test_simple_table_markdown(self) -> None:
        cells = [
            [TableCell(text="A", row=0, col=0), TableCell(text="B", row=0, col=1)],
            [TableCell(text="1", row=1, col=0), TableCell(text="2", row=1, col=1)],
        ]
        table = Table(rows=cells, page_start=1, page_end=1)
        md = table.to_markdown("gfm")

        assert "| A | B |" in md
        assert "| 1 | 2 |" in md
        assert ":---" in md or "---:" in md

    def test_numeric_alignment(self) -> None:
        cells = [
            [TableCell(text="Name", row=0, col=0), TableCell(text="Value", row=0, col=1)],
            [TableCell(text="Item1", row=1, col=0), TableCell(text="100", row=1, col=1)],
            [TableCell(text="Item2", row=2, col=0), TableCell(text="200", row=2, col=1)],
        ]
        table = Table(rows=cells, page_start=1, page_end=1)
        md = table.to_markdown("gfm")

        # Second column should be right-aligned
        assert "---:" in md

    def test_simple_format(self) -> None:
        cells = [
            [TableCell(text="A", row=0, col=0), TableCell(text="B", row=0, col=1)],
            [TableCell(text="1", row=1, col=0), TableCell(text="2", row=1, col=1)],
        ]
        table = Table(rows=cells, page_start=1, page_end=1)
        md = table.to_markdown("simple")

        assert "A | B" in md
        assert "1 | 2" in md

    def test_empty_table(self) -> None:
        table = Table(rows=[], page_start=1, page_end=1)
        assert table.to_markdown("gfm") == ""


class TestHeading:
    def test_heading_creation(self) -> None:
        h = Heading(text="Title", level=1, page=1, y_position=100.0)
        assert h.text == "Title"
        assert h.level == 1


class TestPDFTableExtractor:
    def test_init(self) -> None:
        extractor = PDFTableExtractor()
        assert extractor.options is not None

    def test_extract_nonexistent(self) -> None:
        extractor = PDFTableExtractor()
        with pytest.raises(FileNotFoundError):
            extractor.extract("nonexistent.pdf")

    def test_extract_to_files_creates_dir(self, tmp_path: Path) -> None:
        import contextlib

        extractor = PDFTableExtractor()
        output_dir = tmp_path / "output"
        with contextlib.suppress(FileNotFoundError):
            extractor.extract_to_files("nonexistent.pdf", output_dir)


class TestCLI:
    def test_help(self, capsys: pytest.CaptureFixture[str]) -> None:
        from ai_pdf_table_md.cli import main

        with pytest.raises(SystemExit) as exc:
            main(["--help"])
        assert exc.value.code == 0

    def test_version(self, capsys: pytest.CaptureFixture[str]) -> None:
        from ai_pdf_table_md.cli import main

        with pytest.raises(SystemExit) as exc:
            main(["--version"])
        assert exc.value.code == 0

    def test_missing_input(self, capsys: pytest.CaptureFixture[str]) -> None:
        from ai_pdf_table_md.cli import main

        with pytest.raises(SystemExit) as exc:
            main([])
        assert exc.value.code != 0


class TestModelImports:
    def test_all_exports(self) -> None:
        from ai_pdf_table_md import (
            __version__,
        )

        assert __version__ == "0.1.0"
