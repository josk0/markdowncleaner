"""Detection of ATX headings and fenced code blocks (CommonMark)."""

import re

# ATX heading: up to 3 spaces, 1-6 hashes, then whitespace or end of line (CommonMark)
_ATX_HEADING_REGEX = re.compile(r'^ {0,3}(#{1,6})(?:\s|$)')
# ATX closing sequence, e.g. the trailing ' ##' in '## References ##'
_ATX_CLOSING_REGEX = re.compile(r'\s+#+\s*$')
# Code fence opener/closer (up to 3 spaces of indentation; 4 is indented code):
# group 1 is the fence, group 2 any info string.
# A backtick fence's info string may not contain backticks ('```x```' is inline code).
_CODE_FENCE_REGEX = re.compile(r'^ {0,3}(`{3,}(?=[^`]*$)|~{3,})(.*)$')


def _fence_mask(lines: list[str]) -> list[bool]:
    """Return, for each line, whether it belongs to a fenced code block (fences included).

    A fence that never closes is treated as stray text, so it does not swallow
    the rest of the document.
    """
    mask = [False] * len(lines)
    fence = None
    fence_start = 0
    for idx, raw_line in enumerate(lines):
        fence_match = _CODE_FENCE_REGEX.match(raw_line.rstrip())
        if fence is None:
            if fence_match:
                fence = fence_match.group(1)
                fence_start = idx
        elif fence_match and fence_match.group(1).startswith(fence) and not fence_match.group(2).strip():
            for j in range(fence_start, idx + 1):
                mask[j] = True
            fence = None
    return mask


def _heading_levels(lines: list[str]) -> list[int]:
    """Return the heading level of each line (0 = not a heading).

    A heading needs a space after its hashes ('#tag' is not one), and lines
    inside fenced code blocks are never headings (a '# comment' in code).
    """
    levels = []
    for raw_line, in_fence in zip(lines, _fence_mask(lines)):
        heading_match = None if in_fence else _ATX_HEADING_REGEX.match(raw_line)
        levels.append(len(heading_match.group(1)) if heading_match else 0)
    return levels


# Inline code span on one line: a run of backticks, closed by a run of the same length.
# An escaped backtick opens none.
_CODE_SPAN_REGEX = re.compile(r'(?<![`\\])(`+)(?!`).+?(?<!`)\1(?!`)')
# Starts of private-use ranges for the placeholders of _mask_code (18 characters each)
_MASK_BASES = (0xE000, 0xF000, 0xF100, 0xF700)


def _mask_code(text: str) -> tuple[str, list[str], str]:
    """Replace fenced code lines and inline code spans by placeholders.

    Returns the masked text, the code pieces, and the regex source that finds a
    placeholder (empty if nothing was masked). A placeholder consists of private-use
    characters that occur nowhere in the text, so no cleaning pattern matches it.
    """
    base = next((b for b in _MASK_BASES if not any(chr(b + k) in text for k in range(18))), None)
    if base is None or ('`' not in text and '~~~' not in text):
        return text, [], ''
    pieces: list[str] = []

    def placeholder(code: str) -> str:
        pieces.append(code)
        digits = ''.join(chr(base + 2 + int(d, 16)) for d in format(len(pieces) - 1, 'x'))
        return chr(base) + digits + chr(base + 1)

    lines = text.splitlines(keepends=True)
    masked = []
    for line, in_fence in zip(lines, _fence_mask(lines)):
        body = line.rstrip('\r\n')
        end = line[len(body):]
        if in_fence:
            masked.append(placeholder(body) + end)
        else:
            masked.append(_CODE_SPAN_REGEX.sub(lambda m: placeholder(m.group(0)), body) + end)
    if not pieces:
        return text, [], ''
    pattern = f'{chr(base)}([{chr(base + 2)}-{chr(base + 17)}]+){chr(base + 1)}'
    return ''.join(masked), pieces, pattern


def _placeholder_chars(pattern: str) -> "re.Pattern[str] | None":
    """A regex that finds any character of a placeholder of _mask_code (None if none was made)."""
    if not pattern:
        return None
    base = ord(pattern[0])
    return re.compile(f'[{chr(base)}-{chr(base + 17)}]')


def _unmask_code(text: str, pieces: list[str], pattern: str) -> str:
    """Put the code pieces of _mask_code back."""
    if not pieces:
        return text
    base = ord(pattern[0])

    def restore(m: re.Match) -> str:
        return pieces[int(''.join(format(ord(c) - base - 2, 'x') for c in m.group(1)), 16)]

    return re.sub(pattern, restore, text)
