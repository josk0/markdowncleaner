"""Find the reference lists (bibliographies) in a Markdown document.

Pure functions: no I/O, no model. :func:`find_reference_spans` joins two sources:

* the section under a heading that names a list (``## References``), whatever it holds;
* stretches that read as a list by their density of years and citation cues, which covers
  lists without a heading, lists under a plain line ``References``, and the part of a list
  that follows a stray heading (a running head the converter took for one).
"""

from __future__ import annotations

import bisect
import re

from markdowncleaner._markdown import _fence_mask, _heading_levels

#: Width of the window that is tested, and the step between windows, in characters.
WINDOW = 1500
STEP = 250
#: Windows that must look like references, of the (up to) WINDOW // STEP covering a block.
MIN_FLAGGED = 4
#: Shorter stretches are kept as text.
MIN_SPAN = 2000
#: A numbered segment is notes when at least NOTES_MIN_NO_YEAR of its entries have no
#: year, when at least NOTES_MIN_FORMULA open with a citation formula only notes use
#: (``Ibid.``, ``See``, ``Cf.``), or when at least NOTES_MIN_NOTE_OPENING open the way notes
#: do in general (also ``On this``, ``I``, ``It``, which can open a title too). On the
#: evaluation library no numbered reference list had an entry opening with a formula, while
#: endnote sections made almost wholly of dated full citations had one in 5 to 20.
NOTES_MIN_NO_YEAR = 0.2
NOTES_MIN_FORMULA = 0.03
NOTES_MIN_NOTE_OPENING = 0.2

_YEAR = re.compile(r"\b(?:1[89]|20)\d\d[a-z]?\b")
# A page range ends an entry ("123–145.", also glued to a comma: "(1959),121-127."); a
# decimal range ("0.31-0.53", "0,31-0,53") is no cue.
_CUE = re.compile(
    r"\b[Pp]p?\.(?=\s*\d)|\b[Dd][Oo][Ii]\b|University Press|\bPress\b|\b[Vv]ol\.|\bVerlag\b"
    r"|(?<![.\d])(?<!\d,)\d{1,6}\s*[–-]\s*\d{1,6}\.(?!\d)|\([Ee]ds?\.\)|\bJournal of\b"
    r"|\b\d{1,4}\s?\(\d{1,4}\):\s?\d{1,6}\s*[–-]\s*\d"
    r"|(?<![\w.&-])[A-Z][\w.&-]{0,30}\s\d{1,4}\s?\(\d{1,4}\):\s?\d"
    r"|\barXiv\b|\bIn Proc(?:eedings|\.)",
)
# A line that ends with a year, as entries without page numbers do ("..., 31, 2018.").
_YEAR_AT_LINE_END = re.compile(r"\b(?:1[89]|20)\d\d[a-z]?\)?\.?[ \t]*\r?\f?$", re.M)
# An entry that ends with its year, as computer-science entries do ("Authors. Title. Venue,
# 2018."): counted as a cue only on a line that also holds two sentence breaks, the first
# after a list of names, so a timeline ("Founded in Paris, 1990.") does not count.
# The authors' sentence of such an entry: "A, B, and C." or a single name ("[1] Eugene A. Asarin").
_AUTHOR_PARTICLES = frozenset("and & et al al. von van de der den du da di del la le dos bin".split())
_AUTHOR_TOKEN = re.compile(r"[^\W\d_][\w'’.-]{0,30}")
_AUTHOR_LABEL = re.compile(r"[\s*_]*(?:[-+•][ \t]+)?(?:\[[^\]\n]{0,60}\]|\(?\d{1,3}[.)]?)?[\s.*_]*")


def _is_author_list(text: str, a: int, b: int) -> bool:
    """Whether ``text[a:b]`` is a list of names: capitalised words, initials and name
    particles ("von", "and"), after an optional number or bracketed label."""
    a = _AUTHOR_LABEL.match(text, a, b).end()
    tokens = re.split(r"[ \t,]+", text[a:b].strip(" \t,"))
    return 0 < len(tokens) <= 100 and all(
        t in _AUTHOR_PARTICLES or (t[:1].isupper() and _AUTHOR_TOKEN.fullmatch(t)) for t in tokens
    )


_YEAR_LAST = re.compile(r", (?:1[89]|20)\d\d[a-z]?\.[ \t]*(?=\r?\n|\f|\Z)")
# An author initial; place and era abbreviations (U.S., E.U., D.C., B.C.) are not initials.
_INITIAL = re.compile(
    r"(?<![A-Z]\.)\b(?!(?:U\.[SKN]|E\.U|D\.C|A\.D|B\.C|A\.M|P\.M)(?![a-z]))[A-Z]\.(?:\s?[A-Z]\.)?[,\s]"
)
# Headings stand alone on a line; a page break (form feed) also starts one.
_LINE_START = r"(?:^|(?<=\f))"
_LINE_END = r"\r?(?:$|(?=\f))"
# What a Markdown heading carries around its words: the hashes, emphasis or underline marks,
# a section number ("7.", "7", "VII.", "A."), a closing colon, closing hashes.
# (No two neighbouring parts may repeat over the same characters: a long run of spaces
# would then be split between them in every possible way before a match fails.)
_ATX = r" {0,3}#{1,6}[ \t]"
_OPEN = r"[*_ \t]*(?:<u>[*_ \t]*)?"
_NUMBER = r"(?:(?:\d{1,2}(?:\.\d{1,2})*[.)]?|[IVXLC]{1,7}[.)]|[A-Z][.)])[ \t][*_ \t]*)?"
_CLOSE = r"[*_ \t:.,]*(?:</u>[*_ \t:.,]*)?(?:[ \t]#+[ \t]*)?"
# The names of a reference list, for this module. Section removal has its own patterns
# (``sections_to_remove`` in the YAML).
_SURE_LIST_NAMES = (
    r"references|bibliography|reference list|list of references|references cited"
    r"|references and further reading|bibliography and further reading|(?:list of )?works cited"
    r"|literature cited|literaturverzeichnis"
).replace(" ", r"[ \t]+")
# "Literatur" also heads running text about literature: its section goes only when it
# opens with an entry.
_LIST_NAMES = _SURE_LIST_NAMES + r"|literatur"
# Under a Markdown heading also a short phrase that ends in the word ("Selected References",
# "Select Bibliography"), but not "Cross References", and not a phrase about references
# ("How to Cite References"). On a plain line such a phrase is more often part of an entry
# ("... A Selected Bibliography").
_SHORT_LIST_NAME = (
    r"(?!cross\b)(?!notes[ \t]+and[ \t]+references\b)"
    r"(?!(?:[\w'’&]+[ \t]+){0,2}(?:how|to|using|use|cite|citing|about|on|with|without|for|your|cross)\b)"
    r"(?:[^\W\d_][\w'’&]*[ \t]+){1,3}(?:references|bibliography)"
)
_MIXED_NAMES = r"notes[ \t]+and[ \t]+references|references[ \t]+and[ \t]+notes"
_NOTES_NAMES = r"notes|endnotes|anmerkungen"
_ATX_LIST = _ATX + _OPEN + _NUMBER + r"(?:" + _LIST_NAMES + r"|" + _SHORT_LIST_NAME + r")" + _CLOSE
_ATX_MIXED = _ATX + _OPEN + _NUMBER + r"(?:" + _MIXED_NAMES + r")" + _CLOSE
_ATX_LIST_HEADING = re.compile(_ATX_LIST + r"\r?$", re.I)
_ATX_EXACT_LIST_HEADING = re.compile(_ATX + _OPEN + _NUMBER + r"(?:" + _SURE_LIST_NAMES + r")" + _CLOSE + r"\r?$", re.I)
_ATX_LITERATUR_HEADING = re.compile(_ATX + _OPEN + _NUMBER + r"literatur" + _CLOSE + r"\r?$", re.I)
_ATX_MIXED_HEADING = re.compile(_ATX_MIXED + r"\r?$", re.I)
_ATX_NOTES_HEADING = re.compile(_ATX + _OPEN + _NUMBER + r"(?:notes|endnotes|anmerkungen)" + _CLOSE + r"\r?$", re.I)
_LIST_HEADING = re.compile(
    _LINE_START + r"(?:[#*_ \t]*(?:" + _LIST_NAMES + r")[*_ \t:.]*|" + _ATX_LIST + r")" + _LINE_END,
    re.I | re.M,
)
_NOTES_HEADING = re.compile(
    _LINE_START
    + r"(?:[#*_ \t]*(?:" + _NOTES_NAMES + r")[*_ \t:.]*|" + _ATX + _OPEN + _NUMBER + r"(?:" + _NOTES_NAMES + r")" + _CLOSE + r")"
    + _LINE_END,
    re.I | re.M,
)
# A heading that names both: where a stretch starts and where it is cut, but whether it is
# kept is left to its content (it may hold notes or only citations).
_MIXED_HEADING = re.compile(
    _LINE_START + r"(?:[#*_ \t]*(?:" + _MIXED_NAMES + r")[*_ \t:.]*|" + _ATX_MIXED + r")" + _LINE_END,
    re.I | re.M,
)
# A heading that starts something other than a list, with or without hashes. A list found
# by its density ends there.
_STOP_HEADING = re.compile(
    _LINE_START + r"(?:[ \t]*#{1,6}[ \t])?" + _OPEN + _NUMBER + r"(?:(?:"
    r"abstract|introduction|background|related[ \t]+work|literature[ \t]+review|theoretical[ \t]+framework"
    r"|(?:the[ \t]+)?present study|materials?[ \t]+and[ \t]+methods?|methodology|methods?|participants?"
    r"|measures?|procedure|data[ \t]+analys[ei]s|statistical[ \t]+analys[ei]s|results?[ \t]+and[ \t]+discussion"
    r"|results?|findings?|general[ \t]+discussion|discussion|limitations?|implications?|conclusions?"
    r"|acknowledge?ments?|funding|conflicts?[ \t]+of[ \t]+interest"
    r"|(?:appendix|supplementary)(?![a-z])(?![^\n\f]*\b(?:references|bibliography)[^\w\n\f]*\r?(?:$|(?=\f)))[\w \t.:,;&()'’—–-]{0,80}|appendices"
    r"|notes|endnotes|author[ \t]+biograph(?:y|ies)|about[ \t]+the[ \t]+authors?|index|glossary|abbreviations"
    r"|data[ \t]+availability(?:[ \t]+statement)?|author[ \t]+contributions"
    r")" + _CLOSE + r"|"
    # A chapter or part, with or without a title; a title does not end as a sentence does.
    r"(?:chapter|part)[ \t]+(?:\d{1,3}|[ivxlc]{1,7}|one|two|three|four|five|six|seven|eight|nine|ten"
    r"|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\b"
    r"(?:[^\n\f]{0,79}[^\s.,;])?[ \t]*"
    r")" + _LINE_END,
    re.I | re.M,
)
# The stop headings of a short closing statement. A list without a heading often follows
# one directly, so a dense stretch that starts at one is examined after it.
_CLOSING_STOP = re.compile(
    r"(?:[ \t]*#{1,6}[ \t])?" + _OPEN + _NUMBER + r"(?:conclusions?|acknowledge?ments?|funding"
    r"|conflicts?[ \t]+of[ \t]+interest|data[ \t]+availability(?:[ \t]+statement)?|author[ \t]+contributions)"
    + _CLOSE + r"\r?[\n\f]?$",
    re.I,
)
# An entry number at a line start or after whitespace: 1.  1)  [1]  [^1]:  or a bare 1, before a
# capital (any script) or a note's lower-case opening (vgl., ebd., cf., ibid., id., see).
_ENTRY_MARK = re.compile(
    r"(?:^|(?<=\s))(?:\[?\^?(\d{1,3})[\].)]?:?|\(?<sup>(\d{1,3})</sup>\)?)\s+"
    r"(?=[^\W\d_a-z]|[\"“‘*(\[]|(?:vgl|ebd|cf|ibid|id|see|siehe)\b)",
    re.M,
)
# A date for the notes test: any year from 1500 (notes cite old works too), or the marks a
# reference list uses for a work without one, so "n.d." entries do not read as notes.
_ANY_YEAR = re.compile(r"\b(?:1[5-9]|20)\d\d[a-z]?\b|\bn\.\s?d\.|\bforthcoming\b|\bin press\b", re.I)


# A citation formula that opens notes and never a bibliography entry or a title
# ("See, J." is an author named See).
_NOTE_FORMULA = re.compile(
    r"\s*[*_]*(?:see\b(?!,)|but see\b|cf\.|ibid\b|id\.|op\.\s?cit|compare\b|quoted\b|cited\b"
    r"|for (?:example|instance|further|more on|discussions?|an overview|a (?:discussion|critique|review|survey|summary))\b"
    r"|vgl\.|siehe\b|ebd\.)",
    re.I,
)
# How a note opens and a bibliography entry (author or title first) does not.
_NOTE_OPENING = re.compile(
    r"\s*[*_]*(?:see\b|cf\.|ibid\b|id\.|op\.\s?cit|compare\b|quoted\b|cited\b|note\b"
    r"|for (?:a|an|the|further|more|discussion|example|instance)\b|on (?:this|the|that)\b"
    r"|as\b|this\b|that\b|these\b|i\b(?!\.)|it\b|in (?:this|the|my|his|her|their)\b"
    r"|here\b|there\b|but\b|thus\b|vgl\.|siehe\b|ebd\.)",
    re.I,
)


def _block_counts(pattern: re.Pattern[str], text: str, n_blocks: int) -> list[int]:
    """Matches of ``pattern`` per STEP-character block, by start position."""
    counts = [0] * n_blocks
    for m in pattern.finditer(text):
        counts[min(m.start() // STEP, n_blocks - 1)] += 1
    return counts


class _Counts:
    """Years, citation cues and initials per STEP-character block of a text."""

    def __init__(self, text: str) -> None:
        self.n = len(text)
        self.n_blocks = (self.n + STEP - 1) // STEP
        self.years = _block_counts(_YEAR, text, self.n_blocks)
        self.cues = _block_counts(_CUE, text, self.n_blocks)
        for m in _YEAR_LAST.finditer(text):
            floor = max(0, m.start() - _LONG_LINE)
            ls = max(text.rfind("\n", floor, m.start()), text.rfind("\f", floor, m.start())) + 1
            if not ls:  # a long line: drop the name cut by the window
                cut = re.compile(r"[ \t,]+").search(text, floor, m.start())
                ls = cut.end() if cut and floor else floor
            first = text.find(". ", _AUTHOR_LABEL.match(text, ls, m.start()).end(), m.start())
            if first != -1 and text.count(". ", first + 2, m.start()) >= 1 and _is_author_list(text, ls, first):
                self.cues[min(m.start() // STEP, self.n_blocks - 1)] += 1
        self.initials = _block_counts(_INITIAL, text, self.n_blocks)

    def any_signal(self, blk: int) -> bool:
        return bool(self.years[blk] or self.cues[blk] or self.initials[blk])


def _candidate_stretches(c: _Counts) -> list[tuple[int, int]]:
    """Stretches where most windows covering each block look like a reference list."""
    n, n_blocks = c.n, c.n_blocks
    per_window = WINDOW // STEP
    # Window w covers blocks w .. w+per_window-1; windows start at every block that leaves
    # a full window, plus the first block when the text is shorter than one window.
    last_start = max(0, n_blocks - per_window)
    flagged = []
    for w in range(last_start + 1):
        sl = slice(w, w + per_window)
        flagged.append(sum(c.years[sl]) >= 6 and (sum(c.cues[sl]) >= 4 or sum(c.initials[sl]) >= 10))
    out: list[tuple[int, int]] = []
    cur: list[int] | None = None
    for blk in range(n_blocks):
        covering = flagged[max(0, blk - per_window + 1) : min(blk, last_start) + 1]
        is_ref = bool(covering) and sum(covering) >= min(MIN_FLAGGED, len(covering))
        if is_ref and cur is None:
            cur = [blk, blk]
        elif is_ref and cur is not None:
            cur[1] = blk
        elif cur is not None:
            out.append((cur[0], cur[1]))
            cur = None
    if cur is not None:
        out.append((cur[0], cur[1]))
    # The vote reaches a little past a dense stretch: edge blocks without a year, a cue or
    # an initial are not part of a list. _snap_end then cuts the end back to the list's
    # last line, so a short dense footnote does not grow past MIN_SPAN with the body text
    # after it. (Requiring a cue or initial at the start too would lose lists whose entries
    # give full first names and no page numbers.)
    trimmed = []
    for first, last in out:
        while first <= last and not c.any_signal(first):
            first += 1
        while last >= first and not c.any_signal(last):
            last -= 1
        if first <= last:
            trimmed.append((first * STEP, n if last == n_blocks - 1 else (last + 1) * STEP))
    return trimmed


def _line_matches(pattern: re.Pattern[str], text: str, lo: int, hi: int) -> list[re.Match[str]]:
    """Matches of a line-anchored ``pattern`` that start in ``[lo, hi)``, tested against their
    whole line: ``finditer``'s ``endpos`` would let ``$`` match in the middle of a line."""
    n = len(text)
    out = []
    # A heading or an entry's last line is short: a line running past hi + 200 is not one.
    for m in pattern.finditer(text, lo, min(n, hi + 200)):
        if m.start() >= hi:
            break
        if m.end() == n or text[m.end()] in "\r\n\f":
            out.append(m)
    return out


def _headings(pattern: re.Pattern[str], text: str, lo: int, hi: int) -> list[int]:
    """Starts of the headings in ``[lo, hi)``."""
    return [m.start() for m in _line_matches(pattern, text, lo, hi)]


def _snap_start(text: str, a: int, c: _Counts, floor: int = 0) -> int:
    """Move a stretch's start to a list heading close before it, else to the next line start.

    Never before ``floor``, the end of the previous candidate (kept or not), so a stretch
    cannot reach back into one that was kept as notes; and never back across a block with
    no year, cue or initial, which is body text, not a preamble to the list. (Only the
    last heading is tried: an earlier one lies behind the same blocks and more.)
    """
    lo, hi = max(floor, a - WINDOW), min(len(text), a + STEP)
    headings = sorted(_headings(_LIST_HEADING, text, lo, hi) + _headings(_MIXED_HEADING, text, lo, hi))
    if headings:
        h = headings[-1]
        if h >= a or all(c.any_signal(k) for k in range(h // STEP + 1, a // STEP)):
            return h
    if a == 0 or text[a - 1] in "\n\f":
        return a
    # Forward, not back: a few entries left in cost less than body text taken out. The
    # search reaches past a long paragraph that cites in its last lines; only text that
    # runs on without a line break for longer is taken from where it gets dense.
    nl = _LINE_BREAK.search(text, a, a + WINDOW // 2)
    return nl.end() if nl else a


_UPPER = "A-ZÀ-ÖØ-ÞĀĂĄĆČĎĐĒĚĘĞĢĪİĶŁĽŃŇŅŌŐŒŘŚŠŞȘŤȚŪŮŰŲŹŻŽ"
# A line that looks like the heading of what follows a list: short, after a blank line or a
# page break, with no closing full stop or comma ("Appendix", "## Chapter 2").
_HEADING_LIKE = re.compile(
    rf"(?:(?<=\n\n)|(?<=\f)|(?<=\n\r\n))[ \t#*_]*[{_UPPER}0-9](?:[^\n\f]{{0,77}}[^\s.,;:*_])?[ \t*_]*\r?(?:$|(?=\f))", re.M
)
# Where a paragraph starts: after a blank line or a page break.
_PARAGRAPH_BREAK = re.compile(r"\n[ \t\r]*\n|\f")
#: A line longer than this is run-together text, cut at sentences instead of lines.
_LONG_LINE = 400


_RUN_GAP = 300  # most chars between two signs inside run-together entries
_LINE_BREAK = re.compile(r"[\n\f]")
# How an entry opens. A surname may carry particles ("de Waal", "van der Berg") and
# letters beyond ASCII ("Östlund"); an author may be a full name or an organisation.
_PARTICLES = r"(?:(?i:de|del|della|der|den|di|da|dos|du|la|le|ten|ter|van|von|zu|al|el|bin|ibn)[ \t]+){0,3}"
_SURNAME = _PARTICLES + rf"[{_UPPER}][\w'’\u2010\u2011-]+"
_ENTRY_START = re.compile(
    r"[ \t]*(?:[-*+•][ \t]+)?(?:[*_]+[ \t]*)?(?:"
    r"\[?\d{1,3}[\].)]"  # 1.  1)  [1]
    rf"|\d{{1,3}}\s+{_SURNAME}(?:,\s|\s[{_UPPER}]{{1,3}}\b)"  # 1 Smith, John.  1 Smith JA
    rf"|{_SURNAME},\s"  # Smith, J.
    rf"|[{_UPPER}][\w'’.-]+(?: [{_UPPER}][\w'’.-]+){{1,3}},"  # John Smith,
    rf"|{_SURNAME}\s[{_UPPER}]{{1,3}}\b\.?(?:,|\s\()"  # Smith J. (2020)  Smith JA, Jones B
    rf"|[{_UPPER}][\w&'’.-]*(?: [\w&'’.-]+){{0,5}}\.\s\((?:1[89]|20)\d\d"  # World Health Organization. (2019)
    rf"|[{_UPPER}][\w'’-]+(?: [{_UPPER}][\w'’.-]+){{1,2}}\.\s"  # Ada Lovelace. A title.
    r"|\[[^\]\n]{1,60}\]\s"  # [Smith 2019]
    r"|[—–-]{2,}|_{3,}|—)"
)
# The forms that leave little doubt: a number, "Surname, ", "First Last,", a dash for the
# same author. The others (a full name or an organisation before a full stop, a label in
# brackets, initials without a comma) also open sentences.
_SURE_ENTRY_START = re.compile(
    r"[ \t]*(?:[-*+•][ \t]+)?(?:[*_]+[ \t]*)?(?:"
    r"\[?\d{1,3}[\].)]"
    rf"|{_SURNAME},\s"
    rf"|[{_UPPER}][\w'’.-]+(?: [{_UPPER}][\w'’.-]+){{1,3}},"
    r"|[—–-]{2,}|_{3,}|—)"
)
# An entry that names its author first, after an optional bullet or number: "Smith, J.",
# "John Smith,", "Smith JA", a dash for the same author. Not a title or another dated
# item ("3. Regional infrastructure grant (2020).").
_AUTHOR_FIRST = re.compile(
    r"[\s]*(?:[-*+•][ \t]+)?(?:[*_]+[ \t]*)?(?:\[?\d{1,3}[\].)]?[ \t]+)?(?:"
    rf"{_SURNAME},\s"
    rf"|[{_UPPER}][\w'’.-]+(?: [{_UPPER}][\w'’.-]+){{1,3}},"
    rf"|{_SURNAME}\s[{_UPPER}]{{1,3}}\b"
    r"|[—–-]{2,}|_{3,}|—)"
)
# "Smith, J." at the start of a line, and a year set as entries set it: "(2001)." or ", 2018."
_SURNAME_AND_INITIAL = re.compile(rf"[ \t]*(?:[-*+•][ \t]+)?{_SURNAME},\s+[{_UPPER}]\.")
_YEAR_AS_IN_ENTRY = re.compile(r"\((?:1[89]|20)\d\d[a-z]?\)[.,:]|, (?:1[89]|20)\d\d[a-z]?\.")
_SENTENCE_LINE = re.compile(rf"[ \t]*[{_UPPER}][^\n]*[.!?][\"”’)]?[ \t]*\r?\n?$")
# A year as an entry carries it: "(2001)" or "..., 2018." (not "in 2020.").
_ENTRY_YEAR = re.compile(r"\(\s?(?:1[89]|20)\d\d[a-z]?\s?\)|, (?:1[89]|20)\d\d[a-z]?\.")


def _line_end(text: str, pos: int) -> int:
    """End of the line at ``pos``: after its newline or page break, or the text's end.

    Past :data:`_LONG_LINE` characters the line counts as long and the search stops."""
    m = _LINE_BREAK.search(text, pos, pos + _LONG_LINE + 1)
    return m.end() if m else min(len(text), pos + _LONG_LINE + 1)


def _entry_line(text: str, ls: int, le: int, a: int) -> bool:
    """Whether the line ``text[ls:le]`` reads as part of a list entry.

    It needs a cue, an initial, or a year closing the line, and its paragraph needs a year:
    a sentence after a list that cites a page, or ends with a year, is prose. A line whose
    only sign is a closing year also needs the commas or quotes of a citation.
    """
    line = text[ls:le]
    cue = _CUE.search(line) or _INITIAL.search(line)
    if not cue and not _YEAR_AT_LINE_END.search(line):
        return False
    if not cue and line.count(",") < 2 and not any(q in line for q in '*"“”'):
        return False
    lo = max(a, ls - 600)
    breaks = [m.end() for m in _PARAGRAPH_BREAK.finditer(text, lo, ls + 1)]
    para = text[breaks[-1] if breaks else lo : le]
    return bool(_ANY_YEAR.search(para))


def _opens_a_prose_paragraph(text: str, ls: int, le: int, a: int) -> bool:
    """Whether the line ``text[ls:le]`` starts a paragraph of running text: it follows a
    blank line or a page break, does not open as entries do, and is a whole sentence with
    a word of running text near its start ("John Abbott is Professor ..."). An author note
    after a list names a publisher and a year as an entry does ("His book was published
    by Cambridge University Press in 2010.")."""
    return (
        _after_break(text, ls)
        and bool(_SENTENCE_LINE.match(text, ls, le))
        and bool(_PROSE_WORD_ANY_CASE.search(text, ls, min(le, ls + 80)))
        and not _entry_starts(text, ls, a)
    )


def _snap_end(text: str, a: int, b: int) -> int:
    """Move a stretch's end to the end of the list: the end of its last entry line.

    The vote and the block grid reach past a list, or stop a line short of its end. What
    follows a list (a heading, the next chapter's first lines, a sentence that cites a page
    or mentions a year) stays as text. Run-together text is cut after the last sentence
    with a citation sign. When in doubt the end stays where it is or moves back.
    """
    n = len(text)
    # Finish the line the block edge cut, if it ends within a block, then take the lines
    # after it that read as entries (the vote can stop an entry or two short).
    # An entry's continuation lines carry no sign ("of voting',"), so up to two lines
    # without one may come between entry lines.
    eol = _LINE_BREAK.search(text, b, min(n, b + STEP)) if b < n else None
    hi = n if b >= n else (eol.end() if eol else b)
    pos, gap = hi, 0
    while pos < min(n, b + 2 * STEP):
        nle = _line_end(text, pos)
        if nle - pos > _LONG_LINE:
            break
        if _entry_line(text, pos, nle, a) and not _opens_a_prose_paragraph(text, pos, nle, a):
            hi, gap = nle, 0
        elif text[pos:nle].strip():
            if _SENTENCE_LINE.match(text, pos, nle) and not _entry_starts(text, nle, a):
                break  # a whole sentence without a sign is prose
            gap += 1
            if gap > 2:
                break
        pos = nle
    lo = max(a, b - WINDOW)
    end = None
    prose_at = None  # the first of the paragraphs of running text met on the way back
    le = hi
    while le > lo:
        ls = max(text.rfind("\n", lo, le - 1), text.rfind("\f", lo, le - 1)) + 1 if le - 1 > lo else lo
        ls = max(ls, lo)
        if le - ls > _LONG_LINE:
            # Run-together entries: the end of the last sentence holding a sign. A cue may
            # have taken the full stop itself ("123-145."), so look from just before it.
            # Signs past the block edge still count while they come as close as entries do.
            signs = sorted(
                m.end() for pat in (_CUE, _INITIAL, _ENTRY_YEAR) for m in pat.finditer(text, max(ls, lo), le)
            )
            last = -1
            for at in signs:
                if at > b and (last == -1 or at - last > _RUN_GAP or at > b + 2 * STEP):
                    break
                last = at
            if last != -1:
                # The sentence ends with its line at the latest: a full stop further on
                # belongs to the next paragraph.
                limit = min(n, max(b, last) + STEP)
                eol = _LINE_BREAK.search(text, last - 1, limit)
                stop = text.find(". ", last - 1, eol.start() if eol else limit)
                end = stop + 2 if stop != -1 else eol.end() if eol else min(b, le)
            break
        if _entry_line(text, ls, le, a) and (_entry_starts(text, ls, a) or not _after_prose(text, lo, ls)):
            if not _opens_a_prose_paragraph(text, ls, le, a):
                end = le
                break
            prose_at = ls
        le = ls
    if end is None:
        if prose_at is None:
            return min(b, n)
        # No entry line found: the end stays, but not past running text that was met, nor
        # past a heading before it.
        end = prose_at
    # A heading in the last block or past it starts what follows the list, unless the line
    # after it reads as an entry (then it was the wrapped first line of one).
    for m in _line_matches(_HEADING_LIKE, text, max(a, b - STEP), end):
        if _YEAR.search(m.group()):
            continue
        ns = _line_end(text, m.start())
        while ns < n and text[ns] in "\r\n\f":  # blank lines after a running head
            ns += 1
        if ns < n and _entry_line(text, ns, _line_end(text, ns), a):
            continue
        return m.start()
    return end


def _after_prose(text: str, lo: int, ls: int) -> bool:
    """Whether the nearest non-blank line before ``ls`` (not before ``lo``) is a whole
    sentence without a citation sign: a line that follows it and cites a page or a year
    ("As J. K. Abbott showed (p. 5), ...") is prose after the list, not an entry."""
    end = ls
    while end > lo and text[end - 1] in "\r\n\f \t":
        end -= 1
    if end <= lo:
        return False
    start = max(text.rfind("\n", lo, end), text.rfind("\f", lo, end)) + 1 or lo
    line = text[max(start, lo) : end]
    if not _SENTENCE_LINE.match(line) or _CUE.search(line) or _INITIAL.search(line) or _YEAR.search(line):
        return False
    # A title in title case ("Ada Lovelace. A Study of Committees.") is no prose.
    words = re.findall(r"[^\W\d_]+", line)
    return len(words) >= 2 and sum(w[0].islower() for w in words) * 2 >= len(words)


def _entry_starts(text: str, ls: int, a: int, hi: int | None = None) -> bool:
    """Whether a list entry starts on the line at ``ls``: it begins as entries do (a number,
    "Surname, ", "First Last, ", a dash for the same author) and reads as an entry. Text
    from ``hi`` on (the next heading) is not part of it."""
    stop = min(len(text), ls + 200)
    while ls < stop and text[ls] in "\r\n\f":  # blank lines between entries
        ls += 1
    if ls >= len(text) or not _ENTRY_START.match(text, ls):
        return False
    # The entry may wrap before its first sign: look a little past its first line.
    end = ls + 300 if hi is None else max(ls, min(ls + 300, hi))
    return _entry_line(text, ls, _line_end(text, ls), a) or bool(
        _YEAR.search(text, ls, end) and (_CUE.search(text, ls, end) or _INITIAL.search(text, ls, end))
    )


def _chain_marks(marks: list[re.Match[str]]) -> list[re.Match[str]]:
    """The longest chain of entry numbers n, n+1, n+2 ... among ``marks``.

    A number that does not continue a chain (a page cited in a note, a volume, a day of
    the month) is skipped. A link longer than two windows starts a new chain, and a chain
    whose entries average over a window apart is page numbers or volumes, not a list.
    Marks are taken in text order; the same number again replaces the earlier one only
    when it continues a longer chain.
    """
    chains: dict[int, list[re.Match[str]]] = {}
    for m in marks:
        num = int(m.group(1) or m.group(2))
        prev = chains.get(num - 1)
        if prev and m.start() - prev[-1].start() > 2 * WINDOW:
            prev = None
        chain = [*prev, m] if prev else [m]
        if len(chain) > len(chains.get(num, ())):
            chains[num] = chain
    good = [ch for ch in chains.values() if len(ch) >= 4 and (ch[-1].start() - ch[0].start()) / (len(ch) - 1) <= WINDOW]
    return max(good, key=len, default=[])


_BULLET_BEFORE = re.compile(r"(?:^|[\n\f])[ \t]*(?:[-*+•][ \t]+)?$")


def _at_line_start(segment: str, pos: int) -> bool:
    """Whether ``pos`` starts a line of ``segment``, or follows only indentation and a list
    bullet on it."""
    return pos == 0 or segment[pos - 1] in "\n\f" or bool(_BULLET_BEFORE.search(segment, max(0, pos - 40), pos))


def _numbered_entries(segment: str) -> list[str]:
    """The entries of the longest chain of entry numbers 1, 2, 3 ..., or [] below 4 entries.

    Numbers at line starts are tried first, so a number inside an entry that happens to
    continue the count ("Accessed 3 May") does not take the place of the real mark. A
    Markdown list may also number every item alike ("1." throughout).
    """
    marks = list(_ENTRY_MARK.finditer(segment))
    at_line_start = [m for m in marks if _at_line_start(segment, m.start())]
    best = _chain_marks(at_line_start)
    if not best and len(at_line_start) >= 4 and len({m.group(1) or m.group(2) for m in at_line_start}) == 1:
        best = at_line_start
    best = best or _chain_marks(marks)
    entries = []
    for i, m in enumerate(best):
        end = best[i + 1].start() if i + 1 < len(best) else len(segment)
        entries.append(segment[m.end() : end])
    return entries


def _has_entries(text: str, a: int, b: int) -> bool:
    """Whether ``text[a:b]`` holds entries as densely as a list: an entry start ("Surname,
    ", "First Last, ") at a line start, or an entry number, for every 400 characters."""
    line_starts = sum(
        1
        for m in re.finditer(r"(?:^|(?<=[\n\f]))[ \t]*(?=\S)", text[a:b], re.M)
        if _ENTRY_START.match(text, a + m.end())
    )
    marks = sum(1 for _ in _ENTRY_MARK.finditer(text, a, b))
    return max(line_starts, marks) * 400 >= b - a


_YEAR_SET_OFF = re.compile(r"\((?:1[89]|20)\d\d[a-z]?\)[.,:]|, (?:1[89]|20)\d\d[a-z]?[.,:]")


def _shows_entries(text: str, a: int, b: int) -> bool:
    """Whether ``text[a:b]`` shows entries beyond doubt: as densely as :func:`_has_entries`
    asks, and with years set off as entries set them ("(2001)." or ", 2001,"), not as a
    sentence does ("Abbott, J. (2001) argues ..."). Such a stretch is a list whatever
    words of another language its titles hold."""
    return _has_entries(text, a, b) and sum(1 for _ in _YEAR_SET_OFF.finditer(text, a, b)) * 800 >= b - a


def _entry_number_range(segment: str) -> tuple[int, int] | None:
    """First and last number of the segment's longest entry-number chain."""
    marks = list(_ENTRY_MARK.finditer(segment))
    at_line_start = [m for m in marks if _at_line_start(segment, m.start())]
    best = _chain_marks(at_line_start) or _chain_marks(marks)
    if not best:
        return None
    first, last, at = int(best[0].group(1) or best[0].group(2)), int(best[-1].group(1) or best[-1].group(2)), best[-1]
    for m in marks:  # entries run together after the last line-start mark
        if (
            m.start() > at.start()
            and int(m.group(1) or m.group(2)) == last + 1
            and m.start() - at.start() <= 2 * WINDOW
        ):
            last, at = last + 1, m
    return first, last


# A Markdown footnote definition: "[^1]: ...", "[^smith]: ...".
_FOOTNOTE_DEFINITION = re.compile(_LINE_START + r" {0,3}\[\^[^\]\s]{1,40}\]:", re.M)
# A line that opens with a formula only notes use, after an optional bullet and number.
_NOTE_LINE = re.compile(
    _LINE_START + r"[ \t]*(?:[-*+•][ \t]+)?(?:\[?\^?\d{1,3}[\].)]?:?[ \t]+)?[*_]*(?:see\b(?!,)|cf\.|ibid\b|id\.|op\.\s?cit)",
    re.I | re.M,
)


def _is_notes(text: str, a: int, b: int) -> bool:
    """Whether ``text[a:b]`` is an endnote section rather than a reference list."""
    lo, hi = max(0, a - WINDOW), min(b, a + STEP)
    notes_heads = _headings(_NOTES_HEADING, text, lo, hi)
    if notes_heads:
        # A notes heading counts unless a list heading follows it before the segment.
        after = notes_heads[-1] + 1
        if not _headings(_LIST_HEADING, text, after, hi) and not _headings(_MIXED_HEADING, text, after, hi):
            return True
    if len(_FOOTNOTE_DEFINITION.findall(text, a, b)) >= 4:
        return True
    entries = [e for e in _numbered_entries(text[a:b]) if len(e.strip()) >= 3]
    if len(entries) < 4:
        return False
    n = len(entries)
    no_year = sum(not _ANY_YEAR.search(e) for e in entries)
    formula = sum(bool(_NOTE_FORMULA.match(e)) for e in entries)
    opening = sum(bool(_NOTE_OPENING.match(e)) for e in entries)
    return no_year / n >= NOTES_MIN_NO_YEAR or formula / n >= NOTES_MIN_FORMULA or opening / n >= NOTES_MIN_NOTE_OPENING


_NUMBERED_LINE = re.compile(_LINE_START + r"[ \t]*(?:[-*+•][ \t]+)?\[?\^?\d{1,3}[\].):]", re.M)


def _has_note_lines(text: str, a: int, b: int) -> bool:
    """Whether a section too short to count its numbered entries, ``text[a:b]``, shows that
    it holds notes: at least a fifth of its items open as only notes do ("Ibid.", "See").
    With numbered items those are the items (an item may run over several lines);
    without, the lines, and two of them must open so: one "See also ..." line in an
    unnumbered list does not make the list notes."""
    if len(_numbered_entries(text[a:b])) >= 4:
        return False
    numbered = [m.start() for m in _NUMBERED_LINE.finditer(text, a, b)]
    if numbered:
        numbered_notes = sum(1 for pos in numbered if _NOTE_LINE.match(text, pos, b))
        notes = len(_NOTE_LINE.findall(text, a, b))  # also lines without a number
        return notes >= 1 and notes >= NOTES_MIN_NOTE_OPENING * (len(numbered) + notes - numbered_notes)
    notes = len(_NOTE_LINE.findall(text, a, b))
    lines = sum(1 for line in re.split(r"[\n\f]", text[a:b]) if line.strip())
    return notes >= 2 and notes >= NOTES_MIN_NOTE_OPENING * lines


def _segments(text: str, a: int, b: int) -> list[tuple[int, int]]:
    """Cut ``[a, b)`` at the list and notes headings inside it.

    A list heading that follows another with no notes heading between does not cut: it
    is a running head ("References" at the top of each page of the list). It does cut
    when the piece before it or the piece after it reads as notes by itself, so that
    the rest does not make a list of them."""
    lists = set(_headings(_LIST_HEADING, text, a, b))
    others = set(_headings(_NOTES_HEADING, text, a + 1, b)) | set(_headings(_MIXED_HEADING, text, a + 1, b))
    bounds = [a]
    in_list = a in lists
    last = a  # the heading before, also one that did not cut
    cuts = sorted((lists | others) - {a})
    for n, cut in enumerate(cuts):
        after = cuts[n + 1] if n + 1 < len(cuts) else b
        if cut in others:
            in_list = False
        elif in_list and not _is_notes(text, last, cut) and not _is_notes(text, cut, after):
            last = cut
            continue
        else:
            in_list = True
        last = cut
        bounds.append(cut)
    bounds.append(b)
    return [(x, y) for x, y in zip(bounds, bounds[1:]) if y > x]


def _after_break(text: str, pos: int) -> bool:
    """Whether the line at ``pos`` follows a blank line or a page break, or starts the text."""
    before = text[max(0, pos - 200) : pos].rstrip(" \t*#_")
    return pos == 0 or not before or before.endswith("\f") or bool(re.search(r"\n[ \t]*\r?\n$", before))


def _stands_as_heading(text: str, pos: int) -> bool:
    """Whether the heading line at ``pos`` stands apart: after a blank line or a page break,
    or capitalised after a line that ends a sentence or an entry."""
    if _after_break(text, pos):
        return True
    before = text[max(0, pos - 200) : pos].rstrip(" \t*#_")
    first = re.match(r"[\s#*_]*(\w)", text[pos : pos + 40])
    return bool(first and first.group(1).isupper() and re.search(r"[.)\]][ \t]*\r?\n$", before))


#: A stretch is running text, however many citations it holds, when at least this share of
#: its words are ones that titles and author lists rarely use ("is", "that", "we", "not").
PROSE_MIN = 0.06
_PROSE_WORD = re.compile(
    r"\b(?:is|are|was|were|that|this|not|we|it|which|but|they|would|can|could|has|have|there|because|if)\b"
)
# The same at the start of a sentence too ("This", "It", "We").
_PROSE_WORD_ANY_CASE = re.compile(_PROSE_WORD.pattern, re.I)
# German, French and Spanish. Words that are also common in titles or in references in
# another of these languages are left out ("war", "no", "son", "era"). Titles in these
# languages do use some of the rest ("Qu'est-ce que ..."), so they count only for a
# stretch that does not show entries as a list does.
_PROSE_WORD_OTHER = re.compile(
    r"\b(?:ist|sind|waren|dass|daß|nicht|wir|aber|kann|haben|wird|wurde|weil|wenn|sich"
    r"|est|sont|était|qui|que|ne|pas|nous|ils|mais|peut|ont|cette|parce|donc"
    r"|es|pero|puede|porque|sino|está|fue|hemos)\b"
)
_WORD = re.compile(r"\b\w+\b")


def _reads_as_prose(text: str, a: int, b: int, other_languages: bool = False) -> bool:
    """Whether ``text[a:b]`` is citation-dense body text rather than a list, by its share
    of English function words; with ``other_languages`` also of German, French and Spanish
    ones."""
    words = sum(1 for _ in _WORD.finditer(text, a, b))
    n = sum(1 for _ in _PROSE_WORD.finditer(text, a, b))
    if other_languages:
        n += sum(1 for _ in _PROSE_WORD_OTHER.finditer(text, a, b))
    return words > 0 and n >= PROSE_MIN * words


_NOT_A_BREAK = re.compile(r"[^\r\n\f]")
# A row of a pipe table with two columns or more: "| a | b |", also the delimiter row
# "|---|---|". A converter can set a page of a list as a table of one column; that is text.
# (An escaped pipe, "\\|", is text of a cell.)
_TABLE_ROW = re.compile(r"[ \t]*\|(?:[^|\\\n]|\\.)*\|.*(?<!\\)\|[ \t]*\r?$")


class _Markdown:
    """The lines of a text with their offsets, its ATX headings, and its fenced code and
    (``code``), and both with its table rows (``fenced``)."""

    def __init__(self, text: str) -> None:
        # Not splitlines(): offsets must add up. A page break ends a line, as in the patterns.
        self.lines = _LINE_BREAK.split(text)
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.levels = _heading_levels(self.lines)
        #: Offset and level of every ATX heading, and of those that name a list.
        self.heading_at = {self.starts[i]: lv for i, lv in enumerate(self.levels) if lv}
        self.heading_starts = sorted(self.heading_at)
        self.list_heading_at = {
            self.starts[i]: lv
            for i, lv in enumerate(self.levels)
            if lv and (_ATX_LIST_HEADING.match(self.lines[i]) or _ATX_MIXED_HEADING.match(self.lines[i]))
        }
        masked = _fence_mask(self.lines)
        self.code = [(self.starts[i], self.starts[i + 1]) for i, f in enumerate(masked) if f]
        # For the density of a stretch, rows of a table count as fenced code does: a
        # table is no list, whatever years and names its cells hold. One row alone is no
        # table. (What a section under a heading holds is judged with its tables.)
        rows = [bool(_TABLE_ROW.match(line)) and not f for line, f in zip(self.lines, masked)]
        for i, row in enumerate(rows):
            if row and ((i > 0 and rows[i - 1]) or (i + 1 < len(rows) and rows[i + 1])):
                masked[i] = True
        self.fenced = [(self.starts[i], self.starts[i + 1]) for i, f in enumerate(masked) if f]
        self.notes_heading_at = {
            self.starts[i] for i, lv in enumerate(self.levels) if lv and _ATX_NOTES_HEADING.match(self.lines[i])
        }
        #: The sections that list headings own, set by :func:`find_reference_spans`.
        self.sections: list[tuple[int, int]] = []

    def list_level(self, x: int) -> int | None:
        """The level of the list heading at ``x``, or of the one whose section holds ``x``."""
        if x in self.list_heading_at:
            return self.list_heading_at[x]
        i = bisect.bisect_right(self.sections, (x, len(self.starts) + self.starts[-1])) - 1
        if i >= 0 and self.sections[i][0] <= x < self.sections[i][1]:
            return self.list_heading_at.get(self.sections[i][0])
        return None

    def under_notes_heading(self, x: int, list_heads: list[int]) -> bool:
        """Whether ``x`` lies in the section of a notes heading, however far back: the last
        ATX heading before it, or one that heading stands under, is a notes heading, and
        none of ``list_heads`` (the list headings, sorted) lies between."""
        i = bisect.bisect_right(self.heading_starts, x) - 1
        level = 7
        for i in range(i, max(i - 400, -1), -1):
            h = self.heading_starts[i]
            if self.heading_at[h] < level:  # the nearest heading, then each one above it
                level = self.heading_at[h]
                if h in self.notes_heading_at:
                    j = bisect.bisect_right(list_heads, h)
                    return not (j < len(list_heads) and list_heads[j] < x + STEP)
                if level == 1:
                    break
        return False

    def without_fenced(self, text: str, tables: bool = True) -> str:
        """``text`` with the fenced lines blanked, and with ``tables`` the table rows too,
        offsets unchanged: what is in code or in a table is no evidence of a list and
        holds no heading."""
        blank = self.fenced if tables else self.code
        if not blank:
            return text
        pieces, at = [], 0
        for a, b in blank:
            pieces += [text[at:a], _NOT_A_BREAK.sub(" ", text[a:b])]
            at = b
        pieces.append(text[at:])
        return "".join(pieces)

    def first_fenced(self, a: int, b: int) -> int:
        """Where fenced code begins in ``[a, b)``: ``a`` when it lies in a fenced line, else
        the start of the first fenced line before ``b``, else ``b``."""
        i = bisect.bisect_right(self.fenced, (a, len(self.starts) + self.starts[-1]))
        if i > 0 and a < self.fenced[i - 1][1]:
            return a
        return self.fenced[i][0] if i < len(self.fenced) and self.fenced[i][0] < b else b


def _heading_spans(text: str, md: _Markdown) -> list[tuple[int, int]]:
    """The sections under list headings: from the heading to the next heading of the same
    or a higher level. A section headed for both notes and references is left out when its
    content is notes or running text; one under a longer phrase ("Selected References")
    when no entry follows the heading. ``text`` has its fenced code blanked."""
    spans = []
    i, n = 0, len(md.lines)
    while i < n:
        level = md.levels[i]
        mixed = bool(level) and bool(_ATX_MIXED_HEADING.match(md.lines[i]))
        if not level or not (mixed or _ATX_LIST_HEADING.match(md.lines[i])):
            i += 1
            continue
        exact = bool(_ATX_EXACT_LIST_HEADING.match(md.lines[i]))
        j = i + 1
        while j < n and not 0 < md.levels[j] <= level:
            j += 1
        a, b = md.starts[i], min(md.starts[j], len(text))
        if mixed and (
            _is_notes(text, a, b)
            or _reads_as_prose(text, a, b)
            or _has_note_lines(text, md.starts[i + 1] if i + 1 < n else b, b)
        ):
            i += 1  # kept; a list heading inside it still owns its part
        elif (
            not exact
            and not _entries_follow(text, md, i, j, a, b)
            and not (_ATX_LITERATUR_HEADING.match(md.lines[i]) and _opens_with_an_entry(text, md, i, j, b))
        ):
            i += 1  # "Checking References": a phrase that ends in the word, and no entry under it
        else:
            spans.append((a, b))
            i = j
    return spans


# A sentence opener that looks like "Surname, " at the start of a line.
_PROSE_OPENER = re.compile(
    r"[ \t]*(?:[-*+•][ \t]+)?(?:however|moreover|furthermore|nevertheless|nonetheless|thus|hence|therefore"
    r"|indeed|instead|rather|similarly|likewise|finally|first|second|third|here|still|yet|also|again|now|then"
    r"|so|but|and|or|for|in|on|at|as|if|when|while|since|although|though|because|after|before|today"
    r"|according|consider|note|recall|clearly|obviously|importantly|interestingly|unfortunately)\b",
    re.I,
)
# An entry labelled in brackets: "[Agrawal et al., 1993] R Agrawal, ...".
_LABEL_START = re.compile(r"[ \t]*(?:[-*+•][ \t]+)?\[[^\]\n]{1,60}\][ \t]")


def _resumes_list(text: str, ls: int, le: int, a: int, hi: int | None = None) -> bool:
    """Whether the line ``text[ls:le]`` after a heading goes on with the list: it starts as
    an entry does and reads as one, or it reads as one and has none of the words of running
    text (the rest of an entry whose first line became the heading). A sentence that cites
    ("However, Abbott (1987, pp. 3–12) has shown that ...") does not."""
    if _PROSE_OPENER.match(text, ls, le):
        return False
    if _entry_starts(text, ls, a, hi):
        return True
    return _entry_line(text, ls, le, a) and (
        bool(_LABEL_START.match(text, ls, le)) or (le - ls >= 40 and not _PROSE_WORD_ANY_CASE.search(text, ls, le))
    )


def _reads_as_sentence(text: str, ls: int, le: int, a: int) -> bool:
    """Whether the line holds words of running text and no sign of an entry, or so many of
    them that a year or a page cited in it does not make it one."""
    n = sum(1 for _ in _PROSE_WORD_ANY_CASE.finditer(text, ls, le))
    return n >= 3 or (n >= 1 and not _entry_line(text, ls, le, a))


def _entry_under_heading(text: str, ls: int, le: int, a: int, hi: int) -> int:
    """Whether an entry starts on the line ``text[ls:le]`` of the section ``[a, hi)``: 2
    when it opens in a form that leaves little doubt, 1 in another form, 0 when it does
    not or is a sentence that cites ("However, Abbott (2020, pp. 12–14) found no errors.").

    A surname that is also an opening word ("First, M. B.") is told by its initial, and a
    title that holds words of running text by the year set before it ("(2020). What we
    know is not ...")."""
    if _PROSE_OPENER.match(text, ls, le) and not _SURNAME_AND_INITIAL.match(text, ls, le):
        return 0
    if not _entry_starts(text, ls, a, hi):
        return 0
    if _reads_as_sentence(text, ls, le, a) and not _YEAR_AS_IN_ENTRY.search(text, ls, le):
        return 0
    return 2 if _SURE_ENTRY_START.match(text, ls) else 1


def _entries_follow(text: str, md: _Markdown, i: int, j: int, a: int, b: int) -> bool:
    """Whether entries follow the heading on line ``i`` (section ``[a, b)``, lines up to
    ``j``): one in a form that leaves little doubt, or two in any form."""
    found = 0
    for k in range(i + 1, min(j, i + 60)):
        if md.lines[k].strip():
            grade = _entry_under_heading(text, md.starts[k], min(md.starts[k + 1], b), a, b)
            found += grade
            if grade == 2 or found >= 2:
                return True
    return False


def _opens_with_an_entry(text: str, md: _Markdown, i: int, j: int, b: int) -> bool:
    """Whether the first line of text under the heading on line ``i`` opens as an entry
    does, in a form that leaves little doubt, and holds a year. Enough under "Literatur",
    where entries carry none of the English cues ("Becker, Irene (1998), Vergleich ...")."""
    for k in range(i + 1, min(j, i + 60)):
        if md.lines[k].strip():
            ls = md.starts[k]
            return bool(_SURE_ENTRY_START.match(text, ls) and _YEAR.search(text, ls, min(b, md.starts[k + 1], ls + 300)))
    return False


def _heads_the_list(text: str, k: int, x: int, y: int, md: _Markdown) -> bool:
    """Whether the list goes on under the heading on line ``k - 1``: one of the first three
    lines of text after it resumes the list, with no sentence or other plain text before."""
    def cites(lo: int, hi: int) -> bool:
        return bool(_YEAR.search(text, lo, hi) or _CUE.search(text, lo, hi) or _INITIAL.search(text, lo, hi))

    # A heading that is itself a piece of an entry (a year, a page range) is no title.
    hs = md.starts[k - 1]
    title = not cites(hs, min(md.starts[k], hs + _LONG_LINE))
    seen = headings = 0
    while seen < 3 and k < len(md.lines) and md.starts[k] < y:
        ls, le = md.starts[k], min(md.starts[k + 1], len(text))
        k += 1
        if not text[ls:le].strip():
            continue
        if ls in md.heading_at:
            # Headings that follow one another are decided together, up to a few: a
            # longer run shows nothing, and looking through it costs time.
            headings += 1
            if headings > 3:
                return False
            continue
        seen += 1
        if _resumes_list(text, ls, le, x, y):
            return True
        end = min(le, ls + _LONG_LINE)
        if _reads_as_sentence(text, ls, end, x) or (title and not cites(ls, end)):
            return False  # a sentence, or under a title a line with no sign of a citation
    return False


def _skip_leading_text(text: str, x: int, y: int, md: _Markdown) -> int:
    """The start of the list in ``[x, y)``, when the dense stretch began a line or two
    early: at an ATX heading within the first block that no entry line precedes and that
    the list goes on under, else after the lines at its start that do not read as entries
    and hold words of running text or no year, cue or initial (the last sentence before
    the list). Any other line stays: it is more likely an entry in an unusual form.

    A heading that the list does not go on under is a title with text of its own (a short
    document's title and opening paragraph): it is skipped with that text, however long."""
    if x in md.list_heading_at or _headings(_LIST_HEADING, text, x, x + 1) or _headings(_MIXED_HEADING, text, x, x + 1):
        return x
    start, skipping, under_title = x, True, False
    k = bisect.bisect_right(md.starts, x) - 1
    while k < len(md.lines) and md.starts[k] < y and (under_title or md.starts[k] < x + STEP):
        ls, le = max(md.starts[k], x), min(md.starts[k + 1], len(text))
        k += 1
        if le - ls > _LONG_LINE:
            if under_title and skipping and _reads_as_prose(text, ls, le, other_languages=True):
                start = le
                continue
            break
        if not text[ls:le].strip():
            continue
        if ls in md.heading_at:
            if _heads_the_list(text, k, x, y, md):
                return ls
            start, skipping, under_title = le, True, True
            continue
        if under_title and (
            _reads_as_sentence(text, ls, le, x)
            or (_PROSE_OPENER.match(text, ls, le) and not _SURNAME_AND_INITIAL.match(text, ls, le))
        ):
            # A sentence of the title's text, also when it cites or opens with a name and a
            # year ("Abbott, J. (2001): We have not ..."). An entry whose title reads as a
            # sentence is left with it: the cheaper mistake.
            start = le
            continue
        if _entry_starts(text, ls, x) or not _reads_as_sentence(text, ls, le, x) and _entry_line(text, ls, le, x):
            break
        # Skipped: a line with words of running text, or with no sign of a citation at all.
        if skipping and (
            _PROSE_WORD_ANY_CASE.search(text, ls, le)
            or not (_YEAR.search(text, ls, le) or _CUE.search(text, ls, le) or _INITIAL.search(text, ls, le))
        ):
            start = le
        else:
            skipping = False
            if under_title:
                break
    return start if start < y else x


#: A paragraph must be this long to be told as running text by its function words.
_PROSE_PARAGRAPH_MIN = 200


def _skip_leading_prose(text: str, x: int, y: int, md: _Markdown) -> int:
    """The end of the paragraphs of running text that ``[x, y)`` starts with, or ``x``.

    The vote joins paragraphs that cite in every sentence ("as Abbott (1990, p. 12) has
    shown") with a list that follows them. Such a paragraph is told by its function words;
    one that opens as entries do, a short one and a heading are left to the other tests."""
    pos = x
    while pos < y:
        m = _PARAGRAPH_BREAK.search(text, pos, y)
        end = m.end() if m else y
        if text[pos:end].strip():
            if (
                end - pos < _PROSE_PARAGRAPH_MIN
                or pos in md.heading_at
                or _ENTRY_START.match(text, pos)
                or not _reads_as_prose(text, pos, end, other_languages=True)
            ):
                break
        pos = end
    return pos if pos < y else x


def _cut_at_headings(text: str, x: int, y: int, md: _Markdown) -> int:
    """Where the list that starts at ``x`` ends in ``[x, y)``: at ``y``, or at the first ATX
    heading after which the list does not go on.

    Converters turn running heads, page numbers and whole entries into headings, so a
    heading inside a dense stretch does not end the list by itself. It does when it lies
    above the list's own heading, or when none of the first three lines of text after it
    starts an entry, or when a sentence comes before the first that does (unless the
    heading carries a year as entries do). Headings that follow one another directly are
    decided together.
    """
    own_level = md.list_level(x)
    pending = None  # the first of a run of headings with no text between them
    i = bisect.bisect_left(md.heading_starts, x)
    while i < len(md.heading_starts) and md.heading_starts[i] < y:
        h = md.heading_starts[i]
        i += 1
        if h in md.list_heading_at:
            continue
        first = h if pending is None else pending
        if own_level and md.heading_at[h] < own_level:
            return first
        limit = min(y, md.heading_starts[i]) if i < len(md.heading_starts) else y
        seen, resumes = 0, False
        k = bisect.bisect_right(md.starts, h)  # the line after the heading
        is_entry = bool(_ENTRY_YEAR.search(text, h, min(md.starts[k], h + _LONG_LINE)))
        while seen < 3 and k < len(md.lines) and md.starts[k] < limit:
            ls, le = md.starts[k], min(md.starts[k + 1], len(text))
            if le - ls > _LONG_LINE or text[ls:le].strip():
                seen += 1
                if _resumes_list(text, ls, le, x, limit):
                    resumes = True
                    break
                # A heading with an entry's year is an entry: its title may follow.
                if not is_entry and _reads_as_sentence(text, ls, min(le, ls + _LONG_LINE), x):
                    break
            k += 1
        if resumes:
            pending = None
        elif seen or limit == y:
            return first
        else:
            pending = first
    return y


_CONTINUES = re.compile(r"\s*[,;:.)\]]")


def _list_goes_on(text: str, pos: int) -> bool:
    """Whether the line that ends at ``pos`` is a fragment of an entry, not a heading: the
    next line opens with the punctuation that continues an entry (", 10(3): 200–"), and
    what follows still reads as a reference list, with years as often as in one and not
    as running text. A next line that opens with a lower-case word is not enough: body
    text under a real heading can ("pH fell during storage.")."""
    end = min(len(text), pos + WINDOW)
    return (
        bool(_CONTINUES.match(text, pos, end))
        and sum(1 for _ in _YEAR.finditer(text, pos, end)) >= MIN_FLAGGED
        and not _reads_as_prose(text, pos, end)
    )


#: How often what follows a heading that ended a list is examined again, per segment.
_MAX_RESTS = 3


def _density_spans(text: str, md: _Markdown | None = None) -> list[tuple[int, int]]:
    """The stretches of ``text`` that read as a reference list by their density of years
    and citation cues, sorted and disjoint.

    Endnote sections and stretches shorter than :data:`MIN_SPAN` are not included.
    """
    if not text or len(text) < MIN_SPAN:
        return []
    md = md or _Markdown(text)
    text = md.without_fenced(text)
    counts = _Counts(text)
    candidates = _candidate_stretches(counts)
    if not candidates:
        return []
    # A recognised section heading other than a list heading (Appendix, a new chapter) ends
    # a list. A plain line is one only when it stands apart from the lines before it: a
    # lone word inside a list ("introduction" in an entry split one word per line) is not.
    # Nor is one that the rest of its entry follows: a converter that sets every fragment
    # apart with blank lines leaves a word of a title ("Methodology") standing as a heading would.
    stops = sorted(
        pos
        for pos in (m.start() for m in _STOP_HEADING.finditer(text))
        if pos in md.heading_at
        or (
            _stands_as_heading(text, pos)
            and (_after_break(text, pos) or not _entry_starts(text, _line_end(text, pos), max(0, pos - WINDOW)))
            and not _list_goes_on(text, _line_end(text, pos))
        )
    )
    list_heads = sorted(m.start() for p in (_LIST_HEADING, _MIXED_HEADING) for m in p.finditer(text))
    spans: list[tuple[int, int]] = []
    floor = 0
    notes_end = -1  # end of the last stretch found to be notes
    notes_last = 0  # the last note number in it
    for a, raw_b in candidates:
        a = max(_snap_start(text, a, counts, floor), floor)
        b = _snap_end(text, a, raw_b)
        floor = max(floor, b, raw_b)
        # Notes or list is decided on the whole stretch, before its end is refined: the
        # last note ("Ibid.") may be what shows it is notes.
        for x, y in _segments(text, a, max(b, raw_b)):
            # A heading that ends the list is not the end of the stretch: what follows it
            # is examined as a stretch of its own, as a list without a heading would be.
            # It must be long enough by itself, open with an entry that names its author
            # first, and show entries beyond doubt: text under a new heading that cites in
            # every sentence, a bibliographic essay or a numbered register of dated items
            # does not.
            # (A few times only: every round reads the rest of the segment.)
            for rest in range(_MAX_RESTS + 1):
                # A stop where the stretch starts leaves nothing of it, unless it heads a
                # closing statement (funding, data availability): then what follows the
                # statement is examined as the rest after a heading is.
                i = bisect.bisect_left(stops, x)
                strict, closing = rest > 0, False
                x0 = x  # notes are judged from where the segment starts
                if (
                    i < len(stops)
                    and stops[i] < min(x + STEP, y, b)
                    and _CLOSING_STOP.match(text, stops[i], _line_end(text, stops[i]))
                ):
                    x, i, strict, closing = stops[i], i + 1, True, True
                y_cut = min(y, b, stops[i] if i < len(stops) else y)
                # Paragraphs of running text before the list stay. What follows them must then
                # show entries: lines that cite without the words of running text do not.
                after_prose = _skip_leading_prose(text, x, y_cut, md)
                start = _skip_leading_text(text, after_prose, y_cut, md)
                after_heading = min(md.starts[bisect.bisect_right(md.starts, x)], y_cut)
                if strict and start == x:
                    # The heading that ended the list stays, also when entries follow it.
                    start = after_heading
                # Entries right under a closing heading are that section's own (a list of
                # awards under "Funding"): a list of references follows a statement.
                own = closing and not text[after_heading:start].strip()
                # Clipped at fenced code first: what follows the code does not show that a
                # heading before it belongs to the list.
                fenced = md.first_fenced(start, y_cut)
                y_cut = _cut_at_headings(text, start, fenced, md)
                # The size test is on the stretch before its end is refined, so a list just
                # over MIN_SPAN is not lost to an end moved back by a line or two. Trimmed by more
                # than a block, it must show entries as densely as a list: else the trimmed
                # text, not a list, made the stretch long enough.
                # A notes section can break into several dense stretches; one that starts
                # soon after a notes stretch and goes on with its numbering (its first entry
                # follows the last note, up to ten notes missed between), with no list heading
                # between, is notes too.
                carried = (
                    0 <= notes_end
                    and x0 - notes_end <= 2 * WINDOW
                    and notes_last < (_entry_number_range(text[x0:y]) or (0, 0))[0] <= notes_last + 10
                    and not _headings(_LIST_HEADING, text, notes_end, x0 + STEP)
                    and not _headings(_MIXED_HEADING, text, notes_end, x0 + STEP)
                )
                notes = carried or _is_notes(text, x0, y) or md.under_notes_heading(x0, list_heads)
                # A short piece is too little to start a notes run on, but goes on with one.
                if notes and not rest and (carried or y - x0 >= MIN_SPAN):
                    notes_end = y
                    notes_last = (_entry_number_range(text[x0:y]) or (0, notes_last))[1]
                # What is removed, [start, y_cut), is what must be long enough and read as a list.
                kept_len = y_cut - start
                if (
                    y - x >= MIN_SPAN
                    and not own
                    and (kept_len >= MIN_SPAN - STEP or (kept_len >= MIN_SPAN // 2 and _has_entries(text, start, y_cut)))
                    and not notes
                    and (after_prose == x or (_has_entries(text, start, y_cut) and _AUTHOR_FIRST.match(text, start)))
                    and (
                        not strict
                        or (
                            kept_len >= MIN_SPAN - STEP
                            and _AUTHOR_FIRST.match(text, start)
                            and _entry_starts(text, start, x, y_cut)
                            and _shows_entries(text, start, y_cut)
                        )
                    )
                    # What was set apart from text before it is tested in all languages.
                    and not _reads_as_prose(
                        text,
                        start,
                        y_cut,
                        other_languages=strict or after_prose != x or not _shows_entries(text, start, y_cut),
                    )
                ):
                    if spans and spans[-1][1] == start:
                        spans[-1] = (spans[-1][0], y_cut)
                    else:
                        spans.append((start, y_cut))
                # Notes stay notes after a heading inside them.
                if notes or not (x < y_cut < fenced and y_cut in md.heading_at):
                    break
                x = y_cut
    return spans


def find_reference_spans(text: str) -> list[tuple[int, int]]:
    """The ``[start, end)`` ranges of ``text`` that are reference lists, sorted and disjoint."""
    if not text:
        return []
    md = _Markdown(text)
    md.sections = _heading_spans(md.without_fenced(text, tables=False), md)
    spans: list[tuple[int, int]] = []
    for a, b in sorted(md.sections + _density_spans(text, md)):
        if spans and a <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(b, spans[-1][1]))
        else:
            spans.append((a, b))
    return spans
