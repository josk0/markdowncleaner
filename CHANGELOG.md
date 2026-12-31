# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.5.6 - 2026-12-31

### Fixed
- Consecutive blank lines inside fenced code are kept. The contraction of empty lines reduced them to one, which changed multi-line strings and the spacing of code (#10, thanks to @HSrockstar)

## 0.5.5 - 2026-12-17

### Changed
- **The input file is no longer overwritten by default.** `markdowncleaner paper.md -o paper.md` and `--output-dir` set to the input's own folder replaced the original with the cleaned text. `clean_markdown_file` now raises `ValueError` when the output is the input file (also through a relative path or a link), and the CLI exits with status 1. To clean in place, pass `overwrite=True` or `--overwrite`
- **Cleaning is about ten times faster** with the default patterns (62 converted papers: 30 s → 2 s). Two line rules took quadratic time on long lines: the `All rights reserved.` rule, which removed nothing the plain `All rights reserved` rule did not, is gone, and the rule for three or more `GLYPH&lt` codes searches from each code. The footnote-marker patterns check for the period first. Output is unchanged

### Fixed
- **Section patterns match the whole heading.** The default `sections_to_remove` patterns matched anywhere in a heading, so `Funding` removed a section titled `Funding Mechanisms for Public Research`, `Contents` removed `Contents of the Archive`, and `Index` removed `The Consumer Price Index`. Each name now matches only a heading that consists of it, with an optional section number (`6. Funding`, `VII. References`) and a closing `.` or `:`. Named variants are still removed: `Funding information`, `Acknowledgements and Funding`, `Selected References`, `Notes and References`, `Annotated Bibliography`, `Subject Index`, `List of Contributors`, `Preface to the Second Edition`. A heading with other words around a name is kept (`Checking References`, `Annotated Bibliography of Sources`). Custom patterns are matched as before
- **A hyphenated heading no longer removes its section.** One rule removed every section whose heading was a single hyphenated token, meant for DOI fragments: it deleted sections titled `Sense-Data`, `COVID-19` or `Cost-Benefit`, and the text after a stray ID heading. The rule is gone. A heading that is a DOI or ISBN tail (`## s11023-010-9191-1`) or the tail of a perma.cc link (`## GKW2-KN8T].`) loses only its own line
- **The author-year line rule no longer deletes paragraphs that cite with "et al."** It matched any line in which a full stop came before the first `(year)`, so a paragraph opening `Cadamuro et al. (2016) consider ...` was removed whole. The rule now needs the spaced form of a garbled entry or note, initials after a comma and a space before the full stop that follows the year (`Kim , J . (1998) . Mind ...`); `Kim, J. (1998) argues ...` in running text stays.
- **A numbered paragraph that mentions a year is kept.** The footnote rule `^\d{1,3}.*\(\d{4}\)` removed any line that starts with a number and has a year in parentheses, such as a section that the converter merged with its number and title (`4. Operationalism ... Stevens (1946) ...`). The year must now follow a number, as in a legal citation (`435-37 (2017)`). A numbered footnote that cites by author and year (`16 See de Regt and Dieks (2005)`) is no longer removed by this rule
- **A URL, an email address or a mark such as `©` no longer removes a whole paragraph.** The line rules for marks that also occur in running text (URL, email address, DOI, `©`, `®`, `™`, `†`, `‡`, `JSTOR`, `ISSN`, `ISBN`, `Published in`, `Published online`, `Print Publication Date:`, `Correspondence:`, `Key words:`, `Accepted:`, `Received ... accepted`, `Copyright <year> by`, a US ZIP code) apply only to lines of up to 250 characters. A paragraph that ends with a link to its code is kept; a short line of boilerplate is removed as before. Four long notices are removed by their wording: JSTOR's and ACM's permission notices, the SEP's PDF notice, and `To contact the author, please write to`
- **A line that starts with a number glued to a word is removed only before a capitalised word** (`40Ian Hacking, ...`, a footnote). `3D printing`, `20th century` and a body line with a stray digit before a lowercase word (`2to determine whether ...`) are kept
- **Numbered list items are kept.** The rule `^- (\d{1,3})?\.` removed every line of the form `- 3. text`, the form in which a converter writes any numbered list: lists of contributions, numbered exercises, and paragraphs that open with their section number. The rule is gone. A list item that reads as a citing footnote is still removed, because the numbered-footnote rules (`See`, `supra note`, `Id.`, `ibid`, `cf`, a year after a number) now also match after the list dash. Numbered footnotes in list form that discuss without citing stay in the text
- **A numbered footnote over 250 characters is kept.** The numbered-footnote rules (`See`, `Note`, `cf`, `Id.`, `ibid`, `supra note`, a year after a number) apply only to lines of up to 250 characters, like the rules for URLs and ©: a long footnote that discusses as well as cites is text. Long law-review footnotes now stay, and so do numbered sections that a converter fused into one line (`3.1 Perception If you believe ...`)
- The numbered-footnote rules match whole words and forms: `cf` not inside `CFPB`, `See` and `Note` not inside `Seed` and `Notebook`, `Note` only before a number or a title (not `Note, however, ...`), `Id.` only in that spelling, `See`, `Note` and `cf` only before a source (`See Smith`, not `See Figure 2`, `Note that ...` or `cf. Section 3`), and a year only where the citation ends or goes on with a full stop, semicolon or parenthesis (`206 (2001); ...`, not `COVID-19 (2020) spread ...`)
- A footnote marker after a space is removed only on the same line: a line that starts with a number (`12 Samples were excluded`) keeps it and is not joined to the line before
- **Five slashes no longer remove a paragraph.** The path rule counted slashes anywhere in a line, so a paragraph with one long URL, or with a few fractions, was deleted. It now needs a single token with five or more slashes (a path or URL) on a line of up to 250 characters. A line that is only an embedded image (`![...](data:...)`) has a rule of its own, an image with text on its line is removed inline, and three notices that only the path rule caught are removed by their wording: Wiley's `Downloaded from https://...` stamp, the SEP's `pdf version of the entry` line, and `This is an Open Access article, distributed under the terms`
- **Line crimping no longer fuses a cut-off word with the next line.** A line ending in a hyphen was joined to the next line whatever followed, so a word cut by a page break ran into a caption or running head (`rea-` + `The Generic Genome Browser` gave `reaThe Generic ...`). A hyphenated line is now joined only when the next line starts in lower case. A compound broken at one of its hyphens keeps it: `state-of-the-` + `art` gives `state-of-the-art`
- An ellipsis at the very end of the text is kept. The inline rule `\.\.\.$` only ever matched there
- **Code is left alone by the inline steps.** Character replacements, footnote markers and inline patterns ran over fenced code blocks and inline code spans: `scores[12]` lost its index as a citation marker, `n.5` its digit as a footnote number, and `plot(table)` its argument as a cross-reference. Fenced code and code between backticks now come through unchanged, as in the other steps. A match that contains code, or any part of it, is left whole: `(see `scores[12]` for details)` stays
- A number after `Sect.`, `Chap.`, `Tab.`, `n.`, `cf.`, `vs.`, `e.g.` or `i.e.` (and the plurals `Figs.`, `Eqs.`, `Refs.`, `Nos.`) is not taken for a footnote marker: `In Sect. 2 I discuss` keeps its number
- The line rule `^Open Access` matches that capitalisation only, so a sentence that begins `Open access journals ...` is kept
- `Author's Note` and `Licence` headings are removed like `Authors' Note` and `License`
- The GLYPH replacements also cover codes with one bracket escaped (`GLYPH&lt;28>`) and the plain `GLYPH<133>`

## 0.5.0 - 2026-12-16

Heuristic reference removal now finds reference lists as whole stretches of text, in place of the line-by-line scorer. No option, flag or default changes its name or its value. Cleaned output will differ from 0.4.0, and 0.4.0 output cannot be reproduced exactly.

### Changed
- **`remove_references_heuristically` removes reference lists as a whole**, as the first cleaning step (`markdowncleaner.reference_lists.find_reference_spans`). It removes stretches of about 2,000 characters or more that read as a reference list by their density of years and citation cues. This covers lists without a heading, lists under a plain line `References`, and the rest of a list after a stray heading (a running head or DOI that the PDF converter turned into a heading). A list found this way ends at a recognised section heading (`Appendix`, `Results`, `Chapter 5`), at fenced code or a table, and at any heading that no entry follows. Text in fenced code or in a table of two columns or more never counts towards a list
- The step also removes the section under a reference heading, so these go when `remove_sections` is off too: `References`, `Bibliography`, `Reference List`, `List of References`, `References Cited`, `Works Cited`, `List of Works Cited`, `Literature Cited`, `References and Further Reading`, `Literaturverzeichnis`, with or without a section number, emphasis or a closing colon. Headings of up to four words that end in `References` or `Bibliography` (`Selected References`) count when an entry follows them, and `Literatur` when its section opens with an entry
- A section headed `References and Notes` is removed unless its content reads as notes or as running text. 0.4.0 kept the heading and deleted most of its lines one by one
- What the step no longer removes: single lines that look like a reference (in 0.4.0 these were often body sentences and citation footnotes), and a list without a heading in a dense stretch shorter than about 2,000 characters
- The step does not take notes for a reference list: text under a notes heading, or numbered and opening as notes do (`See`, `Cf.`, `Ibid.`) or without years. Under a reference heading the whole section goes, a notes subsection included. The default section and line patterns still remove `Notes` and `Endnotes` sections and numbered note lines, as before
- Running text that cites in nearly every sentence is told from a list by its function words, in English and, where the text does not show entries as a list does, in German, French and Spanish. A page of such text in another language, or in terse English without those words, can still be taken for a list. Paragraphs of such text right before a list without a heading stay

### Removed
- The line scorer behind `remove_references_heuristically` in 0.4.0. There is no option to bring it back

### Unchanged
- `remove_sections`, its default and its patterns. With `remove_references_heuristically=False` (or `--keep-references`) a section under a heading that the default patterns match (`References`, `Bibliography`, `Works Cited`) is still removed, as in 0.4.0; switch `remove_sections` off as well (`--keep-sections`) to keep it

## 0.4.0 - 2026-11-12

This release fixes several default patterns and heuristics that silently damaged or deleted legitimate text. Cleaned output will differ from 0.3.1.

### Fixed
- **Footnote removal no longer corrupts numbers**: decimals and numbered references are kept (`3.14`, `version 3.5`, `Eq. 2 shows`, `Ref. 12 Theorem`); footnote markers such as `claim.12 The` are still removed
- `\footnote{...}` is removed without inserting a sentence break
- **Heading detection**: a heading needs a space after its hashes (`#tag` is text), may be indented up to 3 spaces, and may have a closing sequence (`## References ##`). Completes the heading-level fix from 0.3.1, which covered only one of two places. Applies to section removal, duplicate-headline removal, short-line removal and line joining
- **Code blocks are left intact**: short-line removal, whole-line removal, space collapsing and line joining skip fenced code, so a `# comment` in code no longer starts or ends section removal. A line like ` ```x``` ` does not open a fence, and an unclosed fence is ignored
- **Line joining** keeps en and em dashes (`time—` + `and` → `time—and`), skips at most 2 blank lines, and does not join `---` dividers
- **Quote normalization** converts curly quotes (`‘ ’ “ ”`) again, and leaves backticks alone
- Default patterns that deleted ordinary prose: the ALL-CAPS line rule ignored case, `c \d{4}` matched inside words (`democratic 1960s`), `(see` matched `(seemingly`
- Default patterns that never matched: `ACM Reference Format`, `author(s) received/declared`
- Config loading: empty or null keys load as empty, non-list values raise a clear error, replacement values are no longer stripped, and `get_default_patterns()` returns a fresh copy so callers cannot change each other's patterns

### Changed
- Requires `pyyaml>=6.0.1` (6.0 cannot be built on current Python versions)
- Tested on Python 3.10 to 3.15, and with the lowest allowed dependency versions

## 0.3.1 - 2025-12-28

### Fixed
- **Heading level detection**: Fixed bug in `_remove_sections` that incorrectly counted all `#` characters instead of only leading ones
- Fixed typo in CleanerOptions docstring ("Countainer" → "Container")

### Changed
- **Performance**: Quote normalization regexes now compiled once at module load instead of on each call
- **Code organization**: Moved `_is_list_item` helper to module level; use dataclass constructor in CLI

### Added
- Comprehensive regression test suite for all default patterns (test_pattern_regression.py)
- CONTRIBUTING.md with contribution guidelines

## 0.3.0 - 2025-10-22

### Added
- **Heuristic reference removal**: Automatically detect and remove bibliographic reference lines based on pattern scoring
- **Batch processing script**: Process multiple markdown files in parallel with `scripts/clean_mds_in_folder.py`
- **Footnote pattern removal**: Remove footnote references in text (e.g., `.1`, `.23`)
- **Enhanced linebreak crimping**: Improved algorithm for fixing line break errors from PDF conversion
  - Connective-based crimping for lines ending with `-`, `–`, `—`, or `...`
  - Justified text crimping for adjacent lines of similar length
- **CLI options**:
  - `--keep-references`: Disable heuristic reference detection
  - `--no-crimping`: Disable linebreak crimping
  - Additional fine-grained control options for cleaning operations

### Changed
- **Default patterns**: Updated `default_cleaning_patterns.yaml` with:
  - Improved section removal patterns (e.g., "Authors' Note", "Note on sources")
  - Additional inline patterns (LaTeX footnotes, trailing ellipsis)
  - Refined keyword and conflict of interest patterns
- **API**: `MarkdownCleaner` constructor `patterns` parameter is now annotated as optional (defaults to None for default patterns)
- **Linebreak crimping**: Now enabled by default (`crimp_linebreaks: True`)
- **README**: Updates with new features and examples

### Fixed
- Linebreak crimping logic now properly handles various PDF conversion artifacts. In previous version it crimped together too happily
- Test suite updated to match new implementation, mostly just fixing parameter names; bit lazy on adding tests

## [0.2.0] - 2025-03-03

Initial PyPI release with core markdown cleaning functionality.

### Features
- Remove references, bibliographies, and citations
- Remove copyright notices and legal disclaimers
- Remove acknowledgements and funding information
- Pattern-based text cleaning with customizable YAML configuration
- Command-line interface
- Python API for programmatic use
- Text replacement and pattern removal
- Duplicate headline removal
- Short line removal
- Empty line contraction
- Encoding fix support (mojibake)
- Quotation normalization
