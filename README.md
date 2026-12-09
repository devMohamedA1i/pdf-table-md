# ai-pdf-table-md

Extract multi-page PDF tables and headings into clean, LLM-ready Markdown files with preserved structure.

Built in Python for local AI, LLM, and RAG engineering workflows—designed to run offline with deterministic tests and zero paid API dependencies.

## The problem

PDF tables are notoriously hard to extract cleanly. Multi-page tables get split, headers repeat, and cell formatting is lost. Existing tools output raw CSV or JSON that LLMs struggle to parse. This package extracts tables as properly formatted Markdown with heading context, merging multi-page continuations automatically.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Extract tables from PDF
ai-pdf-table-md document.pdf --output tables.md

# Extract with heading context
ai-pdf-table-md document.pdf --include-headings --output tables.md

# Process directory of PDFs
ai-pdf-table-md ./pdfs/ --recursive --output-dir ./markdown/
```

## Architecture

```
PDF
  │
  ├── pdfplumber (table extraction)
  │       │
  ├── pypdf (heading/text extraction)
  │       │
  ├── Table Detection & Merging
  │       │
  │       ├── Detect tables on each page
  │       ├── Merge multi-page continuations
  │       └── Associate with nearest heading
  │       │
  └── Markdown Renderer
          │
          ├── Headings as # ## ###
          ├── Tables as GFM pipes
          └── Metadata comments
```

### Key features

| Feature | Description |
| --- | --- |
| **Multi-page table merge** | Detects and merges tables that continue across pages |
| **Heading association** | Links tables to their section headings |
| **GFM output** | GitHub-Flavored Markdown pipes with alignment |
| **Cell cleanup** | Normalizes whitespace, handles merged cells |
| **Configurable** | Control heading levels, table formatting, output structure |

## Usage

### Python API

```python
from ai_pdf_table_md import PDFTableExtractor, ExtractionOptions

options = ExtractionOptions(
    include_headings=True,
    heading_level_offset=0,
    merge_multi_page=True,
    min_table_rows=2,
)
extractor = PDFTableExtractor(options)

markdown = extractor.extract("document.pdf")
print(markdown)

# Or extract to files
extractor.extract_to_files("document.pdf", "output_dir/")
```

### CLI

```bash
ai-pdf-table-md [OPTIONS] INPUT
```

| Option | Description |
| --- | --- |
| `--output FILE` | Output Markdown file (default: stdout) |
| `--output-dir DIR` | Directory for split output (one file per table) |
| `--include-headings` / `--no-headings` | Include or omit section headings (default: include). |
| `--heading-offset N` | Adjust heading levels by N (default: 0) |
| `--no-merge` | Disable multi-page table merging |
| `--min-rows N` | Minimum rows for a table (default: 2) |
| `--recursive` | Process directory recursively |
| `--json` | Output JSON with table metadata |

### Output format

```markdown
<!-- Table 1: Page 3-4, Section "Financial Results" -->
## Financial Results

| Metric | Q1 | Q2 | Q3 | Q4 |
|:---|---:|---:|---:|---:|
| Revenue | 100 | 120 | 130 | 150 |
| Expenses | 80 | 85 | 90 | 95 |
```

## License

Apache-2.0. See [LICENSE](LICENSE).