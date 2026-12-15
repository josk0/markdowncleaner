"""Reference lists in Markdown: headings, stray headings, stops, fenced code.

All text here is synthetic.
"""

from __future__ import annotations

import time

import pytest

from markdowncleaner.reference_lists import find_reference_spans

from .test_reference_lists import SURNAMES, author_year_entry, body, endnotes, numbered_bibliography


def entries(n: int, start: int = 0, sep: str = "\n\n", bullet: str = "") -> str:
    return sep.join(bullet + author_year_entry(start + i) for i in range(n))


def citing_prose(n: int, sep: str = "\n") -> str:
    """Sentences that cite as densely as a list does, one to a line."""
    return sep.join(
        f"{SURNAMES[i % 16]}, J. K. ({1980 + i}, pp. {10 + i}–{20 + i}) reported the same in the "
        f"Journal of Applied Inquiry, vol. {i + 1}."
        for i in range(n)
    )


def removed(text: str) -> str:
    return "".join(text[a:b] for a, b in find_reference_spans(text))


def kept(text: str) -> str:
    pieces, at = [], 0
    for a, b in find_reference_spans(text):
        pieces.append(text[at:a])
        at = b
    pieces.append(text[at:])
    return "".join(pieces)


TWO = "Abbott, J. (2001). A title. Some Press.\n\nBarker, M. (2003). Another title. Other Press.\n\n"
MARK = "decision making under constraint"  # in every generated entry


class TestHeadedLists:
    """A reference heading is enough: its section goes, whatever its length or content."""

    @pytest.mark.parametrize(
        "heading",
        [
            "## References",
            "# REFERENCES",
            "## 7. References",
            "## 7 References",
            "## References.",
            "## References:",
            "## References ##",
            "## Bibliography",
            "## Works Cited",
            "## List of Works Cited",
            "## Literature Cited",
            "## Selected References",
            "## Further References",
            "## Select Bibliography",
            "### A. References",
            "## **VII. Reference List:** ##",
            "## <u>References</u>",
            "## *References*",
            "## References and Further Reading",
            "## Literaturverzeichnis",
            "## Literatur",
        ],
    )
    def test_a_short_section_under_a_list_heading_is_removed(self, heading):
        before, after = "# Title\n\nSome body text.\n\n", "# Appendix\n\nMore text.\n"
        assert kept(before + heading + "\n\n" + TWO + after) == before + after

    def test_a_heading_without_content_at_the_end(self):
        assert kept("# Title\n\nBody.\n\n## References") == "# Title\n\nBody.\n\n"
        assert kept("# Title\n\nBody.\n\n## References\n") == "# Title\n\nBody.\n\n"

    @pytest.mark.parametrize(
        "heading",
        [
            "## Cross-References",
            "## Cross References",
            "## Annotated Bibliography of Committee Studies",
            "## Preferences",
            "## References to earlier work",
            "## A Long Heading That Ends With References",
            "## Self-References",
            "#References",
            "    ## References",
            "## Bibliography and Index",
        ],
    )
    def test_other_headings_are_kept(self, heading):
        text = "# Title\n\nSome body text.\n\n" + heading + "\n\n" + TWO + "## Appendix\n\nMore text.\n"
        assert find_reference_spans(text) == []

    def test_the_section_runs_to_the_next_heading_of_its_level_or_above(self):
        text = "# T\n\nBody.\n\n## References\n\n" + TWO + "### Further Reading\n\n" + TWO
        assert kept(text + "## Next\n\nText.\n") == "# T\n\nBody.\n\n## Next\n\nText.\n"
        assert kept(text + "# Next\n\nText.\n") == "# T\n\nBody.\n\n# Next\n\nText.\n"
        assert kept(text + "#### Deeper\n\nText.\n") == "# T\n\nBody.\n\n"

    def test_a_list_heading_owns_its_section_even_when_it_reads_as_notes(self):
        notes = endnotes(40, heading=False).strip() + "\n\n"
        text = "# T\n\n" + body(3000) + "\n\n## References\n\n" + notes + "## Next\n\nText.\n"
        assert "Ibid." not in kept(text)
        assert kept(text).endswith("\n\n## Next\n\nText.\n")

    def test_a_deeper_notes_heading_goes_with_the_list_section(self):
        text = "# T\n\nBody.\n\n## References\n\n" + TWO + "### Notes\n\n1. See above.\n\n## Next\n\nText.\n"
        assert kept(text) == "# T\n\nBody.\n\n## Next\n\nText.\n"

    def test_a_notes_heading_of_the_same_level_ends_the_section(self):
        text = "# T\n\nBody.\n\n## References\n\n" + TWO + "## Notes\n\n1. See above.\n"
        assert kept(text) == "# T\n\nBody.\n\n## Notes\n\n1. See above.\n"

    def test_a_heading_inside_fenced_code_is_no_heading(self):
        text = "# T\n\nBody.\n\n```\n# References\n\n" + TWO + "```\n\nMore.\n"
        assert find_reference_spans(text) == []

    def test_two_chapters_with_their_own_lists(self):
        ch1, ch2 = body(4000, 1), body(4000, 5)
        text = (
            "# Chapter One: Committees\n\n" + ch1 + "\n\n## References\n\n" + entries(30) + "\n\n"
            "# Chapter Two: Procedures\n\n" + ch2 + "\n\n## References\n\n" + entries(30, 50) + "\n"
        )
        assert kept(text) == "# Chapter One: Committees\n\n" + ch1 + "\n\n# Chapter Two: Procedures\n\n" + ch2 + "\n\n"

    def test_crlf_and_form_feeds_outside_the_list_are_untouched(self):
        before = "# T\r\n\r\nBody one.\fBody two.\r\n\r\n"
        after = "## Appendix\r\n\r\nText.\fMore.\r\n"
        assert kept(before + "## References\r\n\r\n" + TWO.replace("\n", "\r\n") + after) == before + after


class TestMixedHeadings:
    """``References and Notes``: removed unless the content reads as notes."""

    @pytest.mark.parametrize("heading", ["## References and Notes", "## Notes and References", "## REFERENCES AND NOTES"])
    @pytest.mark.parametrize("n", [4, 40])
    def test_a_list_is_removed(self, heading, n):
        before, after = "# T\n\n" + body(3000) + "\n\n", "## Appendix\n\nMore text.\n"
        text = before + heading + "\n\n" + numbered_bibliography(n, "dot").strip() + "\n\n" + after
        assert kept(text) == before + after

    @pytest.mark.parametrize("heading", ["## References and Notes", "## Notes and References"])
    def test_notes_are_kept_whole(self, heading):
        text = "# T\n\n" + body(3000) + "\n\n" + heading + "\n\n" + endnotes(40, heading=False).strip() + "\n"
        assert find_reference_spans(text) == []


class TestStrayHeadings:
    """A running head or a DOI that the converter made a heading does not end a list."""

    @pytest.mark.parametrize("stray", ["## 16 A. Author", "## s11023-010-9191-1", "## Data", "### Journal of Things"])
    @pytest.mark.parametrize("bullet", ["", "- "])
    def test_the_list_goes_on_after_a_stray_heading(self, stray, bullet):
        b0, tail = body(3000), body(1500, 3)
        text = (
            b0 + "\n\n## References\n\n" + entries(15, bullet=bullet) + "\n\n" + stray + "\n\n"
            + entries(25, 15, bullet=bullet) + "\n\n## Appendix\n\n" + tail + "\n"
        )
        k = kept(text)
        assert MARK not in k and stray not in k
        assert k.startswith(b0) and k.endswith("## Appendix\n\n" + tail + "\n")

    def test_a_heading_above_the_list_heading_ends_the_list(self):
        rest = "# The Committee in Practice\n\n" + entries(25, 15) + "\n"
        text = body(3000) + "\n\n## References\n\n" + entries(15) + "\n\n" + rest
        assert kept(text).endswith(rest)

    def test_a_wrapped_entry_after_the_stray_heading(self):
        wrapped = "of voting and deliberation in small committees and\nlarge assemblies under uncertainty about outcomes\n"
        text = (
            body(3000) + "\n\n## References\n\n" + entries(15, sep="\n") + "\n\n## Data\n\n" + wrapped
            + entries(25, 15, sep="\n") + "\n\n## Appendix\n\nMore text.\n"
        )
        k = kept(text)
        assert MARK not in k and "## Data" not in k
        assert k.endswith("## Appendix\n\nMore text.\n")

    def test_an_entry_that_became_a_heading_with_its_rest_on_the_next_lines(self):
        broken = (
            "## . C. 2008. Quorum responses and consen\n\ndecision-making. Philosophical Transactions of the Society:\n\n"
            "Series B, in press. Surowiecki, J. 2004. The wisdom of crowds. London: Little, Brown.\n\n"
            "and Company, 2nd edn 2005, with a new afterword.\n\n"
        )
        text = body(3000) + "\n\n" + entries(20) + "\n\n" + broken + entries(20, 20) + "\n\n## Appendix\n\nMore text.\n"
        k = kept(text)
        assert "wisdom of crowds" not in k and "part 39" not in k
        assert k.endswith("## Appendix\n\nMore text.\n")

    def test_an_entry_with_a_typographic_hyphen_in_the_name(self):
        text = (
            body(3000) + "\n\n" + entries(20) + "\n\n## Morality and moral thinking\n\n"
            "Shafer\u2010Landau, R. 2015. The Fundamentals of Ethics, 3rd ed. Oxford: Oxford University Press.\n\n"
            "## Paternalism\n\n" + entries(20, 20) + "\n"
        )
        assert "part 39" not in kept(text)

    def test_two_stray_headings_in_a_row(self):
        text = (
            body(3000) + "\n\n## References\n\n" + entries(15) + "\n\n## 16 A. Author\n\n## Minds and Machines\n\n"
            + entries(25, 15) + "\n\n## Appendix\n\nMore text.\n"
        )
        k = kept(text)
        assert MARK not in k and "Minds and Machines" not in k
        assert k.endswith("## Appendix\n\nMore text.\n")

    def test_a_running_head_after_every_few_entries(self):
        pages = "\n\n## 16 A. Author\n\n".join(entries(6, 6 * i) for i in range(7))
        text = body(3000) + "\n\n## References\n\n" + pages + "\n\n## Appendix\n\nMore text.\n"
        k = kept(text)
        assert MARK not in k and "A. Author" not in k
        assert k.endswith("## Appendix\n\nMore text.\n")

    def test_a_short_list_tail_after_a_stray_heading_before_a_real_one(self):
        tail = body(1500, 3)
        text = (
            body(3000) + "\n\n## References\n\n" + entries(30) + "\n\n## 16 A. Author\n\n" + entries(2, 30)
            + "\n\n## Results\n\n" + tail + "\n"
        )
        k = kept(text)
        assert MARK not in k
        assert k.endswith("## Results\n\n" + tail + "\n")

    def test_bibliography_subheadings_do_not_end_an_unheaded_list(self):
        text = (
            body(3000) + "\n\n" + entries(20) + "\n\n## Secondary Sources\n\n" + entries(20, 20) + "\n\n"
            + "## Appendix\n\n" + body(1500, 3) + "\n"
        )
        assert "Secondary Sources" not in kept(text)
        assert removed(text).count(MARK) >= 38


class TestHeadingsAfterAList:
    """A real heading after a list ends it, also when its text cites as densely as a list."""

    @pytest.mark.parametrize(
        "heading",
        [
            "## Results",
            "## Glossary",
            "## Data availability",
            "## Data Availability Statement",
            "## Appendix A. Proofs",
            "## Appendix B: Further Tables",
            "## Supplementary Material",
            "## Author Contributions",
            "## About the Authors",
            "## 5. Discussion",
            "## Acknowledgments",
            "# Chapter Five: Methods",
            "## Chapter 5",
            "# Part II: Institutions",
        ],
    )
    @pytest.mark.parametrize("unheaded", [False, True])
    def test_citing_prose_under_a_heading_after_a_list_is_kept(self, heading, unheaded):
        section = heading + "\n\n" + citing_prose(40) + "\n\n" + body(1500, 3) + "\n"
        start = "\n\n" if unheaded else "\n\n## References\n\n"
        text = body(3000) + start + entries(30) + "\n\n" + section
        k = kept(text)
        assert k.endswith(section)
        assert removed(text).count(MARK) >= 27  # an unheaded list may lose its first entries

    @pytest.mark.parametrize("unheaded", [False, True])
    def test_any_heading_ends_the_list_when_no_entry_follows_it(self, unheaded):
        opening = "The committee met again in the spring.\nIt considered the procedure once more.\nNothing changed.\n"
        section = "## The Committee in Practice\n\n" + opening + citing_prose(40) + "\n\n" + body(1500, 3) + "\n"
        start = "\n\n" if unheaded else "\n\n## References\n\n"
        text = body(3000) + start + entries(30) + "\n\n" + section
        assert kept(text).endswith(section)
        assert removed(text).count(MARK) >= 27

    def test_citing_lines_right_after_an_unknown_heading_go_with_the_list(self):
        # A known limit: lines that cite like entries, under a heading that is not recognised.
        section = "## The Committee in Practice\n\n" + citing_prose(40) + "\n\n"
        text = body(3000) + "\n\n## References\n\n" + entries(30) + "\n\n" + section + "## Appendix\n\n" + body(1500, 3) + "\n"
        assert "reported the same" not in kept(text)

    @pytest.mark.parametrize("opening", ["Little is known of", "However, little is known of", "Abbott's account of"])
    def test_citing_body_text_after_an_unknown_heading_is_kept(self, opening):
        para = (
            opening + " the committee (fl. 1350–73), which met in Oxford. Its members wrote a commentary, parts "
            "of which have been edited by Z. Kaluza (1987, pp. 3–12).\n\n"
        )
        section = "## The Committee in Practice\n\n" + para * 3 + citing_prose(30) + "\n\n" + body(1500, 3) + "\n"
        text = body(3000) + "\n\n" + entries(30) + "\n\n" + section
        assert kept(text).endswith(section)

    def test_a_stop_heading_where_the_dense_stretch_starts(self):
        text = "Appendix B\n\n" + entries(30, sep="\n") + "\n\n" + body(3000) + "\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("line", ["Chapter 7 of this volume.", "Part 2, reprinted in the same series,"])
    def test_a_line_of_an_entry_that_opens_like_a_chapter_does_not_end_the_list(self, line):
        rows = entries(20) + "\n\n" + line + "\n\n" + entries(20, 20)
        text = body(3000) + "\n\n" + rows + "\n\n## Appendix\n\n" + body(1500, 3) + "\n"
        assert "part 39" in removed(text)

    def test_a_plain_chapter_line_ends_an_unheaded_list(self):
        section = "Chapter Six\n\n" + citing_prose(40) + "\n\n" + body(1500, 3) + "\n"
        text = body(3000) + "\n\n" + entries(30, sep="\n") + "\n\n" + section
        assert kept(text).endswith(section)


class TestDensityInMarkdown:
    @pytest.mark.parametrize("bullet", ["", "- ", "* "])
    def test_an_unheaded_list_is_removed(self, bullet):
        b0 = body(3000)
        text = b0 + "\n\n" + entries(25, bullet=bullet) + "\n"
        assert kept(text).startswith(b0)
        assert removed(text).count(MARK) >= 22

    def test_an_unheaded_list_at_the_start(self):
        tail = body(3000)
        text = entries(25, sep="\n") + "\n\n" + tail + "\n"
        assert kept(text).endswith(tail + "\n")
        assert removed(text).count(MARK) >= 24

    @pytest.mark.parametrize("pad", range(0, 250, 25))
    def test_a_line_before_the_heading_of_an_unrecognised_list_is_kept(self, pad):
        lead = body(3000) + "x" * pad + "\n\nContinue or conclude the dialogue.\n\n"
        text = lead + "## SELECTED READINGS\n\n" + entries(30) + "\n"
        assert kept(text).startswith(lead)
        assert removed(text).count(MARK) >= 27

    @pytest.mark.parametrize("pad", range(0, 250, 25))
    def test_a_long_paragraph_before_an_unheaded_list_is_kept_whole(self, pad):
        # One line of some 500 characters that cites only towards its end.
        last = "x" * pad + " " + body(270, 2).replace("\n\n", " ") + " " + citing_prose(2, sep=" ")
        lead = body(3000) + "\n\n" + last + "\n"
        text = lead + "\n" + entries(30) + "\n"
        assert kept(text).startswith(lead)

    @pytest.mark.parametrize("pad", range(0, 250, 25))
    def test_a_paragraph_after_run_together_entries_is_kept(self, pad):
        # The last entry ends with its line; the next full stop belongs to the body text.
        rows = "\n\n".join(entries(4, 4 * i, sep=" ") for i in range(8))
        after = (
            "The story of the committee from 1582 to 1773 spans the last decades of one dynasty (1368–1644) and "
            "most of the next (1644–1911) from its advent to its height. For almost two centuries its members "
            "put the procedure in the service of the court.\n\n" + body(1500, 3) + "\n"
        )
        text = body(3000) + "x" * pad + "\n\n" + rows + "\n\n" + after
        assert kept(text).endswith(after)
        assert removed(text).count(MARK) >= 28

    @pytest.mark.parametrize("pad", range(0, 250, 25))
    @pytest.mark.parametrize(
        "last",
        [
            "To sum up: such assertions may come naturally to us, but they can do much harm.",
            "It is worth stressing that this is no part of my project; indeed, Abbott (2016) draws on the same work.",
        ],
    )
    def test_the_sentence_before_an_unheaded_list_is_kept(self, pad, last):
        lead = body(3000) + "x" * pad + "\n\n" + last + "\n"
        text = lead + "\n" + entries(30) + "\n"
        assert kept(text).startswith(lead)
        assert removed(text).count(MARK) >= 27

    @pytest.mark.parametrize("pad", range(0, 250, 25))
    @pytest.mark.parametrize(
        "first",
        [
            "Jonathan Baxter. Learning Internal Representations. PhD Thesis, The Flinders University. 1995.",
            "Kamm Frances Myrna (1983) Killing and letting die: methodological issues Pacific Quarterly, 64: 297-312",
            "Allen, Colin, Iva Smit, and Wendell Wallach. 2005. Artificial Morality. Ethics and Technology 7, no.",
        ],
    )
    def test_an_odd_first_entry_is_not_taken_for_text(self, pad, first):
        lead = body(3000) + "x" * pad + "\n\n"
        text = lead + first + "\n\n" + entries(30) + "\n"
        from markdowncleaner.reference_lists import _candidate_stretches, _Counts

        # Where the dense stretch begins before the odd entry, the entry goes with the list.
        dense_from = _candidate_stretches(_Counts(text))[0][0]
        assert dense_from > len(lead) or first in removed(text)
        assert pad or dense_from <= len(lead)  # the case does occur

    def test_a_short_unheaded_list_is_kept(self):
        assert find_reference_spans(body(3000) + "\n\n" + entries(12) + "\n\n" + body(3000, 2)) == []

    def test_a_plain_heading_line_starts_the_list(self):
        b0, tail = body(3000), body(1500, 3)
        text = b0 + "\n\nReferences\n\n" + entries(25) + "\n\n## Appendix\n\n" + tail + "\n"
        k = kept(text)
        assert MARK not in k and "References" not in k
        assert k.startswith(b0) and k.endswith("## Appendix\n\n" + tail + "\n")

    def test_a_plain_line_that_ends_in_bibliography_is_no_list_heading(self):
        # The line belongs to an entry; as a heading it would split the list in two.
        rows = entries(12, sep="\n") + "\nA Selected Bibliography\n" + entries(12, 12, sep="\n")
        text = body(3000) + "\n\n" + rows + "\n"
        assert len(find_reference_spans(text)) == 1
        assert removed(text).count(MARK) >= 23

    @pytest.mark.parametrize(
        "style",
        [
            "- [{i}] {s} Name, Other Person, and Third Author. A study of things, part {i}. In Proceedings of KDD, {y}.",
            "- {s} Name and Other Person. A study of things, part {i}. arXiv preprint arXiv:16{i:02d}.06565, {y}.",
            "- {i}. {s} Name, Other Person. A study of things, part {i}. Computing Surveys, {y}.",
            "- {s} R ({y}) A study of things, part {i}. Philos Technol {v}({i}):543-556",
            "{i}. {s} R, Other P. A study of things, part {i}. Lancet. {y};{v}({i}):543-556.",
        ],
    )
    def test_bulleted_and_numbered_styles(self, style):
        rows = [style.format(s=SURNAMES[i % 16], i=i, y=1990 + i, v=10 + i) for i in range(1, 41)]
        text = body(6000) + "\n\n" + "\n".join(rows) + "\n"
        assert "part 20" in removed(text) and "part 40" in removed(text)

    def test_bulleted_numbered_notes_are_kept(self):
        notes = "\n".join("- " + line for line in endnotes(60, heading=False).strip().split("\n"))
        assert find_reference_spans(body(9000) + "\n\n" + notes + "\n") == []

    def test_unnumbered_discursive_notes_are_kept(self):
        notes = "\n\n".join(
            f"This is not what {SURNAMES[i % 16]} ({1980 + i}, pp. {10 + i}–{20 + i}) had in mind, but it is "
            f"what we would expect if the committee was right; see the Journal of Applied Inquiry, vol. {i + 1}."
            for i in range(30)
        )
        assert find_reference_spans(body(3000) + "\n\n" + notes + "\n") == []

    def test_unnumbered_notes_made_only_of_citations_are_removed(self):
        # A known limit: without numbers or prose, nothing tells these notes from a list.
        notes = "\n\n".join(
            f"{SURNAMES[i % 16]}, The Limits of Procedure (Oxford: Oxford University Press, {1980 + i}), pp. {10 + i}–{20 + i}."
            for i in range(40)
        )
        assert "Limits of Procedure" in removed(body(3000) + "\n\n" + notes + "\n")


class TestFencedCode:
    def test_a_list_inside_fenced_code_is_kept(self):
        text = body(3000) + "\n\n```\n" + entries(30, sep="\n") + "\n```\n\n" + body(1500, 2) + "\n"
        assert find_reference_spans(text) == []

    def test_a_list_is_cut_at_fenced_code(self):
        fence = "```\nprint('Abbott, J. K. (1990). Journal of Applied Inquiry, 3, 100–120.')\n```\n"
        text = body(3000) + "\n\n" + entries(30, sep="\n") + "\n" + fence + entries(30, 30, sep="\n") + "\n"
        ((a, b),) = find_reference_spans(text)
        assert text[a:b].count(MARK) >= 29
        assert b <= text.index("```")

    def test_an_unclosed_fence_is_text(self):
        text = body(3000) + "\n\n```\n\n" + entries(30, sep="\n") + "\n"
        assert removed(text).count(MARK) >= 27


class TestSpans:
    def test_spans_are_sorted_disjoint_and_not_touching(self):
        text = (
            body(3000) + "\n\n## References\n\n" + entries(15) + "\n\n## 16 A. Author\n\n" + entries(25, 15)
            + "\n\n## Next\n\n" + body(3000, 2) + "\n\n## Bibliography\n\n" + TWO
        )
        spans = find_reference_spans(text)
        assert len(spans) == 2
        assert all(0 <= a < b <= len(text) for a, b in spans)
        assert all(b1 < a2 for (_, b1), (a2, _) in zip(spans, spans[1:]))

    def test_run_time_grows_with_the_text_not_faster(self):
        def seconds(text: str) -> float:
            best = 1e9
            for _ in range(3):
                t0 = time.perf_counter()
                find_reference_spans(text)
                best = min(best, time.perf_counter() - t0)
            return best

        doc = body(40000) + "\n\n## References\n\n" + entries(300) + "\n\n## 16 A. Author\n\n" + entries(300, 300) + "\n\n"
        many = "## References\n\n" + TWO
        for unit, reps in ((doc, 4), (many, 1250)):
            t1, t4 = seconds(unit * reps), seconds(unit * reps * 4)
            assert t4 < 6 * max(t1, 0.01)


class TestPipeline:
    """The cleaner's step, its option, the patterns file and the command-line flag."""

    BODY = "# Title\n\n" + body(3000) + "\n\n"
    SHORT = entries(2) + "\n\n"
    HEADED = BODY + "## References\n\n" + SHORT + "## Cross References\n\n" + body(600, 2) + "\n"
    UNHEADED = BODY + entries(30) + "\n"

    @staticmethod
    def clean(text: str, patterns=None, **options) -> str:
        from markdowncleaner import CleanerOptions, MarkdownCleaner

        return MarkdownCleaner(patterns=patterns, options=CleanerOptions(**options)).clean_markdown_string(text)

    def test_default_removes_headed_and_unheaded_lists(self):
        out = self.clean(self.HEADED)
        assert "## References" not in out and MARK not in out
        assert "## Cross References" in out and "The reply is that procedures" in out
        # Without a heading the first entries stay: the dense stretch starts a few lines in.
        assert self.clean(self.UNHEADED).count(MARK) <= 2

    def test_without_the_step_the_scorer_still_deletes_scoring_lines(self):
        on = dict(remove_reference_lists=False, remove_references_heuristically=True)
        out = self.clean(self.HEADED, **on)
        assert "## References" in out
        out = self.clean(self.UNHEADED, **on)
        assert out.count(MARK) < 5

    def test_the_line_scorer_is_off_by_default(self):
        from markdowncleaner import CleanerOptions

        assert CleanerOptions().remove_references_heuristically is False
        assert self.UNHEADED.strip() in self.clean(self.UNHEADED, remove_reference_lists=False, crimp_linebreaks=False)

    def test_the_cli_switches_the_line_scorer_on(self, tmp_path):
        from markdowncleaner.cli import main

        source, target = tmp_path / "in.md", tmp_path / "out.md"
        source.write_text(self.UNHEADED, encoding="utf-8")
        assert main([str(source), "-o", str(target), "--keep-references"]) == 0
        assert target.read_text(encoding="utf-8").count(MARK) == 30
        assert main([str(source), "-o", str(target), "--keep-references", "--remove-reference-lines"]) == 0
        assert target.read_text(encoding="utf-8").count(MARK) < 5

    def test_with_both_off_a_list_survives_verbatim(self):
        off = dict(remove_reference_lists=False, remove_references_heuristically=False)
        assert self.SHORT in self.clean(self.HEADED, **off)
        assert self.UNHEADED.strip() in self.clean(self.UNHEADED, crimp_linebreaks=False, **off)

    def test_the_step_does_not_depend_on_section_removal(self):
        out = self.clean(self.HEADED, remove_sections=False)
        assert MARK not in out and "## References" not in out

    def test_the_step_alone_changes_nothing_else(self):
        from markdowncleaner import CleanerOptions

        off = {k: False for k, v in vars(CleanerOptions()).items() if isinstance(v, bool)}
        off["remove_reference_lists"] = True
        text = "# T\r\n\r\nBody one.\fBody two.\r\n\r\n## References\r\n\r\nAbbott, J. (2001). A title.\r\n\r\n# Next\r\n\r\nx\r\n"
        assert self.clean(text, **off) == "# T\r\n\r\nBody one.\fBody two.\r\n\r\n# Next\r\n\r\nx\r\n"

    def test_a_list_cut_inside_a_line_leaves_a_line_break(self):
        from markdowncleaner import MarkdownCleaner
        from markdowncleaner import markdowncleaner as module

        text = "Body text. References one two. More body."
        original = module.find_reference_spans
        module.find_reference_spans = lambda _: [(11, 31)]
        try:
            assert MarkdownCleaner()._remove_reference_lists(text) == "Body text. \nMore body."
        finally:
            module.find_reference_spans = original

    def test_reference_patterns_in_a_custom_file_keep_the_old_heading_rule(self):
        from markdowncleaner.config.loader import get_default_patterns

        patterns = get_default_patterns()
        assert not [p for p in patterns.sections_to_remove if "References" in p or "Bibliography" in p or "Cited" in p]
        patterns.sections_to_remove.append(r"References\s?\.?$")
        out = self.clean(self.HEADED, patterns=patterns, remove_reference_lists=False, remove_references_heuristically=False)
        assert "References" not in out and MARK not in out

    def test_unheaded_notes_are_kept_by_the_step(self):
        from markdowncleaner import MarkdownCleaner

        text = self.BODY + endnotes(60, heading=False).strip() + "\n"
        assert MarkdownCleaner()._remove_reference_lists(text) == text

    def test_keep_references_keeps_headed_and_unheaded_lists(self, tmp_path):
        from markdowncleaner.cli import main

        for name, text in (("headed", self.HEADED), ("unheaded", self.UNHEADED)):
            source, target = tmp_path / f"{name}.md", tmp_path / f"{name}-out.md"
            source.write_text(text, encoding="utf-8")
            assert main([str(source), "-o", str(target), "--keep-references"]) == 0
            out = target.read_text(encoding="utf-8")
            assert out.count(MARK) == (2 if name == "headed" else 30)
            assert main([str(source), "-o", str(target)]) == 0
            assert target.read_text(encoding="utf-8").count(MARK) <= (0 if name == "headed" else 2)


NOTES = "1. See the introduction.\n2. See the previous chapter.\n3. See the discussion above.\n4. See the appendix.\n"


class TestTextThatMustStay:
    """Inputs on which an earlier version removed body text or notes."""

    def test_citations_in_fenced_code_do_not_make_the_text_before_it_a_list(self):
        sentence = "Abbott, J. (1990) reported differences in the Journal of Applied Inquiry."
        text = (sentence.ljust(219) + "\n") * 5 + "```\n" + "Barker, M. (2003). A title. University Press.\n" * 80 + "```\n"
        assert find_reference_spans(text) == []

    def test_a_heading_inside_fenced_code_names_no_list(self):
        text = body(3000) + "\n\n```\nReferences\n```\n\n" + endnotes(60, heading=False).strip() + "\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("mark", ["[^{}]: ", "1. "])
    def test_markdown_footnotes_and_auto_numbered_notes_are_notes(self, mark):
        notes = "".join(mark.format(i) + "See Abbott, J. K. (1990). A title. University Press.\n" for i in range(1, 61))
        assert find_reference_spans(body(3000) + "\n\n" + notes) == []

    @pytest.mark.parametrize("heading", ["## 7. Notes ##", "## Notes ##", "## 7. Notes", "## **Endnotes**"])
    def test_a_numbered_or_closed_notes_heading_is_a_notes_heading(self, heading):
        text = heading + "\n\n" + "These are endnotes to the preceding chapter.\n" * 60 + "\n"
        text += "".join(f"{i}. Abbott, J. K. (1990). A title. University Press.\n" for i in range(1, 81))
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("heading", ["## Notes  and References", "## Notes\tand References", "## References  and  Notes"])
    def test_a_mixed_heading_with_wide_spaces_is_still_mixed(self, heading):
        text = "# T\n\nBody.\n\n" + heading + "\n\n" + NOTES + "\n## Next\n\nKeep this.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("heading", ["## How to Cite References", "## Using References", "## A Guide to References"])
    def test_a_heading_about_references_names_no_list(self, heading):
        text = "# T\n\nBody.\n\n" + heading + "\n\nPut them at the end.\n\n## Next\n\nKeep this.\n"
        assert find_reference_spans(text) == []

    def test_discursive_text_under_a_mixed_heading_is_kept(self):
        text = "## Notes and References\n\n" + body(1500) + "\n\n## Next\n\nKeep this.\n"
        assert find_reference_spans(text) == []

    def test_a_bibliography_inside_a_kept_mixed_section_is_removed(self):
        text = "## Notes and References\n\n" + NOTES + "\n### Bibliography\n\nAbbott, J. (2001). A title.\n\n## Next\n"
        assert removed(text) == "### Bibliography\n\nAbbott, J. (2001). A title.\n\n"

    @pytest.mark.parametrize("unheaded", [False, True])
    def test_a_sentence_right_after_a_heading_ends_the_list(self, unheaded):
        section = "## The Committee in Practice\n\nThis is a new section and is not a bibliography.\n\n"
        section += citing_prose(40) + "\n"
        text = ("" if unheaded else "## References\n\n") + entries(30) + "\n\n" + section
        assert kept(text).endswith(section)

    def test_an_entry_turned_heading_with_its_title_on_the_next_line_goes_with_the_list(self):
        first = "## Augustine (1998) The City of God against the Pagans, ed.\n\n"
        first += "These Words of the Gospel, 'Compel them to come in, that my house may be full'. London: Darby.\n\n"
        text = body(3000) + "\n\n## References\n\n" + entries(10) + "\n\n" + first + entries(30, 10) + "\n\n## Appendix\n\nx\n"
        assert kept(text).endswith("\n\n## Appendix\n\nx\n") and "Augustine" not in kept(text) and MARK not in kept(text)

    def test_what_follows_the_next_heading_does_not_make_a_line_an_entry(self):
        section = "## A New Section\n\nAbbott, the committee reconvened.\n\n## Appendix\n\n" + entries(40, 30) + "\n"
        assert kept("## References\n\n" + entries(30) + "\n\n" + section) == section

    @pytest.mark.parametrize("first", ["This demonstrates the problem.", "It was not the last word.", "We return to this below."])
    def test_a_sentence_before_a_list_at_the_start_of_the_text(self, first):
        text = first + "\n\n" + entries(40) + "\n"
        assert kept(text).startswith(first)

    @pytest.mark.parametrize("heading", ["## Appendix A — Proofs", "## Appendix B: Tables (continued)", "## Supplementary Material, Part 2"])
    def test_an_appendix_title_with_punctuation_is_a_stop(self, heading):
        section = heading + "\n\n" + citing_prose(40) + "\n"
        assert kept("## References\n\n" + entries(30) + "\n\n" + section).endswith(section)

    def test_a_heading_after_a_page_break_ends_a_headed_list(self):
        text = "## References\n\nAbbott, J. (2001). A title.\f## Chapter 2\n\nKeep this."
        assert kept(text) == "## Chapter 2\n\nKeep this."

    def test_a_list_heading_after_a_page_break(self):
        text = "Body.\f## References\n\nAbbott, J. (2001). A title.\n"
        assert kept(text) == "Body.\f"

    @pytest.mark.parametrize(
        "line",
        [
            "##" + " " * 20000 + "not-a-list",
            "## " + " " * 20000 + "Appendix" + " " * 20000 + "!",
            " " * 20000 + "!",
            "## " + "References " * 4000 + "!",
        ],
    )
    def test_a_long_line_of_spaces_takes_no_time(self, line):
        text = body(3000) + "\n\n" + entries(30) + "\n\n" + (line + "\n") * 3 + "\n" + entries(30, 30) + "\n"
        t0 = time.perf_counter()
        find_reference_spans(text)
        assert time.perf_counter() - t0 < 3.0  # seconds to minutes before the patterns were fixed


R = "Abbott, J. (1990). A title. University Press.\n" * 80
C = "Abbott, J. (1990, pp. 12–16) reported the result.\n" * 80
H = "## References\n\n" + R + "\n"
P = "A prefatory remark without dates.\n" * 140


class TestTextThatMustStayRoundTwo:
    def test_a_subheading_does_not_end_a_notes_section(self):
        assert find_reference_spans("## Notes\n\n### Notes to Chapter One\n\n" + P + "\n" + R) == []

    def test_a_bibliography_after_the_notes_section_is_still_removed(self):
        text = "## Notes\n\n### Chapter One\n\n" + P + "\n## Further Reading\n\n" + P + "\n" + R
        assert removed(text).count("Abbott") >= 70

    def test_a_single_note_under_a_mixed_heading_is_kept(self):
        assert find_reference_spans("## Notes and References\n\n1. Ibid.\n\n## Next\n\nKeep this.\n") == []

    @pytest.mark.parametrize("mark", ["[^source-{}]: ", "  1. ", "   {}. "])
    def test_labelled_footnotes_and_indented_notes_are_notes(self, mark):
        notes = "".join(mark.format(i) + "See Abbott, J. (1990). A title. University Press.\n" for i in range(1, 81))
        assert find_reference_spans(body(3000) + "\n\n" + notes) == []

    def test_numbers_inside_auto_numbered_notes_do_not_pass_for_the_numbering(self):
        notes = "".join(f"1. See Appendix {i} Table A in Abbott, J. (1990). A title. University Press.\n" for i in range(2, 82))
        assert find_reference_spans(body(3000) + "\n\n" + notes) == []

    @pytest.mark.parametrize("unheaded", [False, True])
    def test_a_sentence_that_cites_right_after_a_heading_ends_the_list(self, unheaded):
        opening = "This section is about a decision in 1990 (see pp. 10–12), and it explains why the committee voted.\n\n"
        section = "## The Committee in Practice\n\n" + opening + C
        text = (R if unheaded else H) + "\n" + section
        assert kept(text).endswith(section) and removed(text).count("A title") >= 70

    def test_a_sentence_that_cites_before_an_unheaded_list_is_kept(self):
        opening = "This section is about a decision in 1990 (see pp. 10–12), and it explains why the committee voted.\n\n"
        assert kept(opening + R).startswith(opening.strip()) and "A title" not in kept(opening + R)

    def test_a_heading_before_fenced_code_is_kept_whatever_follows_the_code(self):
        section = "## Code example\n\n```\nprint(1)\n```\n\n"
        assert kept(H + section + R).startswith(section)

    def test_a_heading_above_the_list_heading_ends_the_list_wherever_the_dense_part_starts(self):
        section = "# The Committee in Practice\n\n" + C
        assert kept("## References\n\n" + P + "\n" + R + "\n" + section).endswith(section)

    def test_notes_in_fenced_code_do_not_make_a_mixed_section_notes(self):
        text = "## Notes and References\n\n```\nNotes\n```\n\n" + "Abbott, J. (1990). A title. University Press.\n" * 4
        assert "Abbott" not in kept(text)

    @pytest.mark.parametrize("heading", ["## Data  Availability Statement", "## Appendix A: References in the Dataset", "## Related\tWork"])
    def test_more_stop_headings(self, heading):
        section = heading + "\n\n" + C
        assert kept(H + section).endswith(section)

    def test_a_longer_word_is_not_an_appendix(self):
        from markdowncleaner.reference_lists import _STOP_HEADING

        assert not _STOP_HEADING.search("## Appendixitis\n") and _STOP_HEADING.search("## Appendix\n")

    def test_a_page_break_is_a_line_break_where_the_dense_part_starts(self):
        lead = "x" * 280 + " The committee met in 1990 (pp. 10–12); this finding matters.\f"
        assert kept(lead + R.replace("\n", "\f")).startswith(lead)

    @pytest.mark.parametrize("heading", ["## Checking References", "## Internal Cross References", "## Legal References"])
    def test_a_short_heading_owns_its_section_only_when_entries_follow(self, heading):
        text = "# T\n\nBody.\n\n" + heading + "\n\nVerify each source before publication.\n\n## Next\n\nKeep this.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("first", ["Proceed cautiously.", "Further reading follows", "Sources"])
    def test_a_line_without_any_sign_of_an_entry_before_an_unheaded_list_is_kept(self, first):
        assert kept(first + "\n\n" + R).startswith(first) and "A title" not in kept(first + "\n\n" + R)

    def test_a_mixed_section_that_holds_only_code_is_kept(self):
        text = "## Notes and References\n\n```python\n# This is a comment that we have to keep.\nprint('hello')\n```\n"
        assert find_reference_spans(text) == []

    def test_an_appendix_label_glued_to_its_number_is_a_stop(self):
        section = "## Appendix2\n\n" + C
        assert kept(H + section).endswith(section)

    def test_a_short_line_before_a_page_break_can_end_a_list(self):
        tail = "\nProtocol\fstudy overview\nHowever, we have learned that the vote was misreported (Abbott, 1990, pp. 12–16).\n"
        assert kept(R + tail).endswith(tail.lstrip("\n"))
