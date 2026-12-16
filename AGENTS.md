# AGENTS.md

This file provides guidance to coding agents when working with code in this repository.

## Build & Test Commands

```bash
# Install in development mode
pip install -e .

# Run all tests
python -m pytest tests/

# Run a single test file
python -m pytest tests/test_cleaner.py

# Run a specific test
python -m pytest tests/test_cleaner.py::TestMarkdownCleaner::test_remove_short_lines

# Use the CLI after installation
markdowncleaner input.md -o output.md
```

## Architecture

This is a Python package for cleaning markdown documents, particularly academic papers converted from PDF.

### Core Components

- **`src/markdowncleaner/markdowncleaner.py`**: Main `MarkdownCleaner` class and `CleanerOptions` dataclass. The `clean_markdown_string()` method applies cleaning operations in this order:
  1. Encoding fixes (ftfy)
  2. Heuristic reference-list removal (`remove_references_heuristically`, `reference_lists.find_reference_spans`); first, because later steps delete the lines a list is recognised by
  3. Multiple space reduction (always applied, outside fenced code)
  4. Quote normalization
  5. Short line removal
  6. Bad line pattern removal
  7. Section removal (Acknowledgements, References, Funding, etc.)
  8. Duplicate headline removal
  9. Text replacements (GLYPH fixes, etc.)
  10. Footnote removal
  11. Inline pattern removal
  12. Line break crimping (rejoining PDF-broken lines)
  13. Empty line contraction

- **`src/markdowncleaner/reference_lists.py`**: `find_reference_spans(text)` returns the character ranges of reference lists: the sections under list headings, joined with stretches found by their density of years and citation cues (ported from the zotero-mcp detector; its tests are `tests/test_reference_lists.py`, the Markdown-specific ones `tests/test_reference_spans.py`). Reference headings are named in two places: for this step in `_SURE_LIST_NAMES`, `_LIST_NAMES` (adds `Literatur`, which needs an entry under it), `_SHORT_LIST_NAME` and `_MIXED_NAMES`, and for section removal in the YAML (`sections_to_remove`). By default the YAML patterns remove a matching section whatever this step decided

- **`src/markdowncleaner/_markdown.py`**: `_fence_mask()` and `_heading_levels()`, `_mask_code()` and `_unmask_code()`

- **`src/markdowncleaner/config/loader.py`**: `CleaningPatterns` dataclass that loads regex patterns from YAML. Uses `get_default_patterns()` with caching.

- **`src/markdowncleaner/config/default_cleaning_patterns.yaml`**: Default regex patterns for sections, inline patterns, whole lines, footnotes, and character replacements.

- **`src/markdowncleaner/cli.py`**: Command-line interface using argparse. Maps CLI flags to `CleanerOptions`.

### Key Design Patterns

- Patterns are compiled once and cached via `_cached_patterns` global; `get_default_patterns()` returns fresh containers, so callers can modify their copy
- Headings and code blocks are detected in one place: `_fence_mask()` (fenced code, fences included) and `_heading_levels()` (CommonMark ATX headings outside code). Line-based steps use these instead of `startswith('#')`. The three inline steps (replacements, footnotes, inline patterns) run on text in which `_mask_code()` has set aside fenced code and inline code spans
- Default patterns are compiled with `re.IGNORECASE`; a rule that depends on case must scope it, e.g. `(?-i:^[A-Z\s]+$)`
- Keep the package lean: rule-based cleaning, few small dependencies, no NLP/ML models
- All cleaning operations are toggleable via `CleanerOptions` booleans
- Line crimping handles both hyphenated word breaks and justified text reflow
