"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .extractor import PDFTableExtractor
from .options import ExtractionOptions

__all__ = ["main"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-pdf-table-md",
        description="Extract PDF tables and headings as Markdown.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  ai-pdf-table-md document.pdf --output tables.md\n"
            "  ai-pdf-table-md document.pdf --include-headings --no-merge\n"
            "  ai-pdf-table-md ./pdfs/ --recursive --output-dir ./markdown/\n"
        ),
    )
    parser.add_argument("input", type=Path, help="Input PDF file or directory")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Output Markdown file (default: stdout)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Output directory for split files (one per table)",
    )
    parser.add_argument(
        "--include-headings",
        action="store_true",
        default=True,
        help="Include section headings (default: true)",
    )
    parser.add_argument(
        "--no-headings",
        dest="include_headings",
        action="store_false",
        help="Disable heading inclusion",
    )
    parser.add_argument(
        "--heading-offset",
        type=int,
        default=0,
        help="Adjust heading levels by N (default: 0)",
    )
    parser.add_argument(
        "--no-merge",
        action="store_true",
        help="Disable multi-page table merging",
    )
    parser.add_argument(
        "--min-rows",
        type=int,
        default=2,
        help="Minimum rows for a table (default: 2)",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Process directory recursively",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON with metadata",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        options = ExtractionOptions(
            include_headings=args.include_headings,
            heading_level_offset=args.heading_offset,
            merge_multi_page=not args.no_merge,
            min_table_rows=args.min_rows,
        )

        extractor = PDFTableExtractor(options)
        input_path = args.input

        if input_path.is_dir():
            if not args.recursive:
                print("error: use --recursive for directories", file=sys.stderr)
                return 1

            if args.recursive:
                pdf_files = list(input_path.rglob("*.pdf"))
            else:
                pdf_files = list(input_path.glob("*.pdf"))
            if not pdf_files:
                print("error: no PDF files found", file=sys.stderr)
                return 1

            all_md: list[str] = []
            for pdf_file in pdf_files:
                md = extractor.extract(pdf_file)
                all_md.append(f"<!-- Source: {pdf_file.name} -->\n{md}")

            output = "\n\n".join(all_md)
        else:
            if args.output_dir:
                written = extractor.extract_to_files(input_path, args.output_dir)
                print(f"Extracted {len(written)} tables to {args.output_dir}")
                return 0
            output = extractor.extract(input_path)

        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)

        return 0

    except Exception as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
