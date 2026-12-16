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

    @pytest.mark.parametrize("heading", ["## Checking References", "## Checking References:", "## Missing References"])
    @pytest.mark.parametrize(
        "sentence",
        [
            "However, Smith (2020, pp. 12–14) found no errors in the sample of entries.",
            "According to Abbott, J. K. (2001), editors rarely check them at all.",
            "Smith, J. (2020) showed that this is not the case for the entries we checked.",
            "In Abbott, J. (2001, p. 5) the same point is made about journals.",
        ],
    )
    def test_a_sentence_that_cites_is_no_entry_under_a_phrase_that_ends_in_the_word(self, heading, sentence):
        text = "# Title\n\nSome body text.\n\n" + heading + "\n\n" + sentence + "\n\n## Appendix\n\nMore text.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("heading", ["## Selected References", "## Notes and References", "## References and Notes"])
    @pytest.mark.parametrize(
        "opening",
        [
            "Östlund, A. (2019).",
            "Łukasiewicz, J. (2019).",
            "de Waal, F. (2019).",
            "van der Berg, J. (2019).",
            "von Neumann, J., and Morgenstern, O. (2019).",
            "O'Neill, O. (2019).",
            "1 Smith, John. (2019).",
            "Smith J. (2019).",
            "Smith JA, Jones B (2019)",
            "Ada Lovelace. (2019).",
            "World Health Organization. (2019).",
            "OECD. (2019).",
            "[Smith 2019] J. Smith.",
            "[Smi19] J. Smith (2019).",
        ],
    )
    def test_entries_in_other_forms_are_seen_under_a_phrase_or_mixed_heading(self, heading, opening):
        rows = "\n\n".join(f"{opening} A title about committees, part {i}. Journal of Things, {i}(2), 10{i}–12{i}." for i in (1, 2, 3))
        before, after = "# Title\n\nSome body text.\n\n", "## Appendix\n\nMore text.\n"
        assert kept(before + heading + "\n\n" + rows + "\n\n" + after) == before + after

    @pytest.mark.parametrize("heading", ["## Checking References", "## Notes and References"])
    @pytest.mark.parametrize(
        "sentence",
        [
            "World Health Organization. It was founded in 1948 and publishes guidance.",
            "Ada Lovelace. She wrote the notes that are now famous in 1843.",
            "[Editor's note] The following remarks were added in 2019 by the editors.",
            "de Waal has argued (2019) that this is not so.",
        ],
    )
    def test_running_text_that_opens_like_those_forms_is_kept(self, heading, sentence):
        text = "# Title\n\nSome body text.\n\n" + heading + "\n\n" + sentence + "\n\n## Appendix\n\nMore text.\n"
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


    @pytest.mark.parametrize("heading", ["## References and Notes", "## Notes and References"])
    @pytest.mark.parametrize("sep", ["\n", "\r\n", "\f", "\n\f", "\r\n\f"])
    def test_a_note_line_after_a_page_break_is_seen(self, heading, sep):
        notes = sep.join(
            [
                "1. Smith, J. (2020). A study of trust in automation, pp. 3–7, with a comment.",
                "2. Ibid., p. 9, where the same author qualifies the claim.",
                "3. Jones, A. (2019). Machine judgment. Oxford University Press, p. 44.",
            ]
        )
        text = "# T\n\n" + body(3000) + "\n\n" + heading + "\n\n" + notes + "\n\n## Appendix\n\nMore text.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("sep", ["\n", "\f", "\n\f"])
    def test_footnote_definitions_after_page_breaks_are_seen(self, sep):
        notes = sep.join(f"[^{i}]: {SURNAMES[i]}, J. ({2000 + i}). A study of committees, pp. 3–7." for i in range(1, 7))
        text = "# T\n\n" + body(3000) + "\n\n## References and Notes\n\n" + notes + "\n\n## Appendix\n\nMore text.\n"
        assert find_reference_spans(text) == []


    @pytest.mark.parametrize("heading", ["## References and Notes", "## Notes and References"])
    @pytest.mark.parametrize("n", [3, 6, 12])
    @pytest.mark.parametrize("see", ["See also the online supplement at the journal site.", "See Miller (2019) for further sources."])
    @pytest.mark.parametrize("where", ["first", "last"])
    def test_one_see_line_does_not_make_an_unnumbered_list_notes(self, heading, n, see, where):
        before, after = "# T\n\n" + body(3000) + "\n\n", "## Appendix\n\nMore text.\n"
        rows = [see, entries(n)] if where == "first" else [entries(n), see]
        assert kept(before + heading + "\n\n" + "\n\n".join(rows) + "\n\n" + after) == before + after

    @pytest.mark.parametrize("heading", ["## References and Notes", "## Notes and References"])
    @pytest.mark.parametrize(
        "notes",
        [
            "1. Abbott, J. (2001). A title. Some Press, p. 4.\n\n2. Ibid., p. 9.",
            "1. See Abbott, J. (2001), p. 4.\n\n2. Barker, M. (2003). Another title. Other Press.\n\n3. Carver, T. (2005). A third title.",
            "See Abbott (2001, p. 4) for the argument.\n\nCf. Barker (2003), who denies it.\n\nCarver, T. (2005). A third title. Some Press.",
        ],
    )
    def test_a_short_section_with_note_lines_is_kept(self, heading, notes):
        text = "# T\n\n" + body(3000) + "\n\n" + heading + "\n\n" + notes + "\n\n## Appendix\n\nMore text.\n"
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
        rest = "# The Committee in Practice\n\n" + body(1500, 3) + "\n"
        text = body(3000) + "\n\n## References\n\n" + entries(15) + "\n\n" + rest
        assert kept(text).endswith(rest)

    def test_a_heading_above_the_list_heading_stays_and_a_long_list_under_it_goes(self):
        text = body(3000) + "\n\n## References\n\n" + entries(15) + "\n\n# The Committee in Practice\n\n" + entries(25, 15) + "\n"
        assert MARK not in kept(text)
        assert kept(text).rstrip().endswith("# The Committee in Practice")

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


class TestOtherLanguages:
    """Running text that cites densely is told from a list in German, French and Spanish too."""

    PROSE = {
        "fr": [
            "Selon Boltanski et Thévenot ({y}, p. {p}), les acteurs mobilisent des principes qui ne sont pas réductibles à l'intérêt.",
            "Comme le montre Latour ({y}, pp. {p}–{q}), ce cadre est discuté, mais il reste utile pour l'analyse.",
            "Pour Bourdieu ({y}, p. {p}), la distinction opère autrement, parce que les agents ne la perçoivent pas.",
        ],
        "de": [
            "Wie J. K. Abbott ({y}, S. {p}) zeigte, hat die Kommission nicht entschieden, weil die Mitglieder uneinig waren.",
            "Luhmann ({y}, S. {p}–{q}) meint dagegen, dass dies ein Problem der Beobachtung ist und nicht der Handlung.",
            "Nach Habermas ({y}, S. {p}) kann man das auch anders sehen, wenn die Geltungsansprüche geklärt sind.",
        ],
        "es": [
            "Según Ortega ({y}, p. {p}), la masa no es una clase social, sino un modo de ser que se impone.",
            "Como muestra Zambrano ({y}, pp. {p}–{q}), este marco es discutido, pero sigue siendo útil para el análisis.",
            "Para Unamuno ({y}, p. {p}), la cuestión está en otra parte, porque los agentes no la perciben.",
        ],
    }
    ENTRIES = {
        "fr": "{a}, J. ({y}). La justification et l'économie des grandeurs, tome {i}. Revue française de sociologie, {i}(3), {p}–{q}.",
        "de": "{a}, H. ({y}). Die Ordnung der Dinge und das Problem der Begründung, Teil {i}. Zeitschrift für Soziologie, {i}(3), {p}–{q}.",
        "es": "{a}, M. ({y}). La rebelión de las masas y el problema de la técnica, parte {i}. Revista de Occidente, {i}(3), {p}–{q}.",
    }

    def prose(self, lang: str, n: int, sep: str) -> str:
        forms = self.PROSE[lang]
        return sep.join(forms[i % 3].format(y=1970 + i, p=10 + i, q=14 + i) for i in range(n))

    @pytest.mark.parametrize("lang", ["fr", "de", "es"])
    @pytest.mark.parametrize("sep", [" ", "\n", "\n\n"])
    def test_citing_prose_is_kept(self, lang, sep):
        text = "# T\n\n" + body(3000) + "\n\n" + self.prose(lang, 36, sep) + "\n\n" + body(1500, 3) + "\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize("lang", ["fr", "de", "es"])
    @pytest.mark.parametrize("heading", ["", "## Literatur\n\n"])
    def test_a_list_with_titles_in_that_language_is_removed(self, lang, heading):
        rows = "\n\n".join(
            self.ENTRIES[lang].format(a=SURNAMES[i % 16], y=1970 + i, i=i + 1, p=100 + i, q=120 + i) for i in range(30)
        )
        text = "# T\n\n" + body(3000) + "\n\n" + heading + rows + "\n"
        assert removed(text).count("({}).".format(1999)) == 1 and removed(text).count("(3), ") >= 28


class TestReviewRound2:
    """Inputs from the outside review of the fixes above (2026-12-16)."""

    R = "Abbott, J. (1990). A title. University Press.\n" * 80

    def test_an_appendix_of_dated_rows_after_a_plain_heading_is_kept_whole(self):
        table = "".join(f"wave {i:02d} | {1970 + i} | pp. 12–15 | {40 + i} observations\n" for i in range(60))
        text = self.R + "\nAppendix\n\n" + table
        assert kept(text).endswith("Appendix\n\n" + table)
        rows = "\n".join(f"result {2020 + i}: value {i}: 10–20." for i in range(40)) + "\n"
        text = self.R + "\nResults\n\n" + rows
        assert kept(text).endswith("Results\n\n" + rows)

    def test_a_citing_sentence_of_the_introduction_stays_when_the_title_is_skipped(self):
        intro = (
            "# Project profile\n\nThis is a short overview of the archive.\nThe records were digitized in two phases.\n"
            "We describe the remaining work below.\nHowever, Abbott (2020, p. 7) found a gap in the second series.\n"
        )
        text = intro + "\n" + self.R
        assert kept(text).startswith(intro) and "A title" not in kept(text)

    @pytest.mark.parametrize("surname", ["Abbott", "First", "Still", "Now", "For"])
    def test_a_title_and_a_plain_sentence_stay_whatever_the_surnames_in_the_list(self, surname):
        intro = "# Jane Doe\n\nShe teaches philosophy and works on committees.\n"
        rows = "".join(
            f"{surname}, M. B. ({1970 + i}). A study of committees, part {i}. Journal of Things, {i + 1}(2), {100 + i}–{120 + i}.\n"
            for i in range(40)
        )
        assert kept(intro + "\n" + rows) == intro

    def test_citing_prose_whose_lines_open_like_entries_is_kept_in_french(self):
        text = "".join(
            f"Bourdieu, P. ({1970 + i % 30}) soutient que cette analyse est importante pour comprendre "
            "les pratiques sociales et que les institutions ne sont pas neutres.\n"
            for i in range(40)
        )
        assert find_reference_spans(text) == []

    def test_a_french_list_in_the_name_year_title_style_is_removed(self):
        text = "".join(
            f"Durand, J., {1970 + i}, Qu’est-ce que la justice? Ce qui est en jeu, Paris, Seuil, p. {100 + i}–{120 + i}.\n"
            for i in range(40)
        )
        assert kept(text) == ""

    def test_note_lines_without_a_number_count_beside_numbered_items(self):
        notes = "1. Abbott, J. (2001). A title. Journal of Things, 12(3): 45–67.\nSee also the discussion of this archive.\nIbid., p. 9.\n"
        text = "# T\n\nBody.\n\n## References and Notes\n\n" + notes + "\n## Next\n\nText.\n"
        assert find_reference_spans(text) == []

    REFS = "".join(f"Durand, J. ({1940 + i}). A study of voting. Journal of Things, 12(3): 45–67.\n" for i in range(40))

    def test_a_run_of_headings_with_years_before_a_sentence_is_kept(self):
        intro = (
            "# Archive survey 2020\n\n## Scope\n\n### Sources\n\n#### Revisions\n\n"
            "##### Revised inventory (2024)\n\nThis is what we have learned from the archive.\n"
        )
        assert kept(intro + "\n" + self.REFS).startswith(intro)

    def test_a_plain_heading_before_text_that_opens_in_lower_case_ends_the_list(self):
        text = self.REFS + "\nDiscussion\n\npH fell during storage.\n\n" + self.REFS.replace("(19", "(20")
        assert "Discussion\n\npH fell during storage.\n" in kept(text)

    def test_a_speaker_label_with_a_year_under_a_title_is_text(self):
        intro = (
            "# Interview transcripts\n\nWe compared two accounts.\n"
            "Abbott, J. (2001): We have not received the records that were promised.\n"
        )
        assert kept(intro + "\n" + self.REFS).startswith(intro)

    def test_headings_that_follow_one_another_go_with_the_list(self):
        assert kept("## Publications\n\n### Journal Articles\n\n" + self.R) == ""

    @pytest.mark.parametrize("heading", ["## References and Notes", "## Selected References"])
    @pytest.mark.parametrize(
        "sentence",
        [
            "Ada Lovelace. She described the method (1843, p. 7).",
            "[Editor's note] Evidence comes from a manuscript dated 2019 (p. 7).",
            "World Health Organization. (2019) The report summarizes field observations (p. 7).",
            "Ada Lovelace. A Journal of Things report in 2019 described the committee.",
            "World Health Organization. A Journal of Things report in 2019 described the committee.",
        ],
    )
    def test_one_line_in_a_doubtful_form_is_no_list(self, heading, sentence):
        text = "# T\n\nBody text here.\n\n" + heading + "\n\n" + sentence + "\n\n## Next\n\nText.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize(
        "entry",
        [
            "First, M. B. (2004). A title. University Press.",
            "Smith, J. (2020). What we know is not what we do. Journal of Things, 12(3): 45–67.",
        ],
    )
    def test_one_entry_with_a_surname_or_title_of_common_words_is_a_list(self, entry):
        before, after = "# T\n\nBody.\n\n", "## Next\n\nText.\n"
        assert kept(before + "## Selected References\n\n" + entry + "\n\n" + after) == before + after

    def test_numbered_notes_that_wrap_are_counted_by_item(self):
        notes = (
            "1. Abbott, J. (2001). A title.\n   Journal of Things,\n   pp. 4–5.\n2. Ibid., p. 9.\n"
            "3. Barker, M. (2003). Another title.\n   Oxford University Press.\n"
        )
        text = "# T\n\nBody.\n\n## References and Notes\n\n" + notes + "\n## Next\n\nText.\n"
        assert find_reference_spans(text) == []

    @pytest.mark.parametrize(
        "title",
        ["Qu’est-ce que la justice? Ce qui est en jeu.", "Was ist Wissen? Eine Untersuchung.", "¿Qué es la filosofía? Lo que está en juego."],
    )
    def test_a_list_whose_titles_use_function_words_of_another_language_is_removed(self, title):
        text = "".join(
            f"Durand, J. ({1970 + i}). {title} Journal of Things, 12(3): {100 + i}–{120 + i}.\n" for i in range(40)
        )
        assert kept(text) == ""


class TestATitleBeforeAnUnheadedList:
    """A short document: its title and a little text fall inside the dense stretch."""

    @pytest.mark.parametrize("n", [150, 300, 600, 1200, 2500])
    @pytest.mark.parametrize("heading", ["## Publications\n\n", "## Selected Work\n\n", ""])
    def test_the_list_after_a_title_and_some_text_is_removed(self, n, heading):
        intro = "# Jane Doe\n\n" + body(n) + "\n\n"
        text = intro + heading + entries(60) + "\n"
        assert kept(text).startswith(intro.rstrip("\n"))  # a blank line before the list may go with it
        assert removed(text).count(MARK) >= 58

    def test_the_same_without_a_title(self):
        intro = body(150) + "\n\n"
        text = intro + "## Publications\n\n" + entries(60) + "\n"
        assert kept(text).startswith(intro.rstrip("\n")) and removed(text).count(MARK) >= 58

    def test_two_headings_and_text_before_the_list(self):
        intro = "# Jane Doe\n\n## Profile\n\n" + body(150) + "\n\n"
        text = intro + "## Publications\n\n" + entries(60) + "\n"
        assert kept(text).startswith(intro.rstrip("\n")) and removed(text).count(MARK) >= 58


class TestLoneWordsInAList:
    """A converter can put a fragment of a title on a line of its own, between blank lines."""

    @pytest.mark.parametrize("word", ["Methodology", "Results", "Discussion", "Index"])
    @pytest.mark.parametrize("rest", [", 10(3): 200–211.", ": A Reader, Oxford: Some Press.", ". Oxford: Some Press, 2001."])
    def test_a_title_fragment_that_reads_as_a_section_name_does_not_end_the_list(self, word, rest):
        rows = entries(15) + f"\n\n{word}\n\n{rest}\n\n" + entries(15, 15)
        text = "# T\n\n" + body(3000) + "\n\n" + rows + "\n"
        assert removed(text).count(MARK) >= 28

    @pytest.mark.parametrize("word", ["Methodology", "Appendix"])
    def test_the_same_word_before_running_text_ends_it(self, word):
        after = body(2500, 3)
        text = "# T\n\n" + body(3000) + "\n\n" + entries(30) + f"\n\n{word}\n\n" + after + "\n"
        assert after in kept(text) and removed(text).count(MARK) >= 28

    def test_a_plain_stop_before_a_short_table_of_figures_still_ends_it(self):
        table = "\n".join(f"| Wave {i} | 201{i} | {40 + i} | {0.1 * i:.1f} |" for i in range(1, 6))
        text = "# T\n\n" + body(3000) + "\n\n" + entries(30) + "\n\nAppendix\n\n" + table + "\n"
        assert table in kept(text)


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
        # Every entry a heading, after a title with text of its own.
        headed = ["# T\n\n" + body(2000) + "\n\n" + "".join("## " + author_year_entry(i) + "\n\n" for i in range(1500 * k)) for k in (1, 4)]
        assert seconds(headed[1]) < 6 * max(seconds(headed[0]), 0.01)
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
        from markdowncleaner import CleanerOptions

        assert CleanerOptions().remove_references_heuristically is True
        out = self.clean(self.HEADED)
        assert "## References" not in out and MARK not in out
        # Without a heading the first entries stay: the dense stretch starts a few lines in.
        assert self.clean(self.UNHEADED).count(MARK) <= 2

    def test_the_step_tells_a_list_heading_from_one_that_ends_in_the_word(self):
        # The section patterns do not: they take "Cross References" for a list heading.
        out = self.clean(self.HEADED, remove_sections=False)
        assert "## References" not in out and MARK not in out
        assert "## Cross References" in out and "The reply is that procedures" in out

    def test_switched_off_only_headed_sections_are_removed(self):
        off = dict(remove_references_heuristically=False)
        out = self.clean(self.HEADED, **off)
        assert "## References" not in out and MARK not in out
        assert self.UNHEADED.strip() in self.clean(self.UNHEADED, crimp_linebreaks=False, **off)

    def test_with_section_removal_off_too_a_list_survives_verbatim(self):
        off = dict(remove_references_heuristically=False, remove_sections=False)
        assert self.SHORT in self.clean(self.HEADED, **off)
        assert self.UNHEADED.strip() in self.clean(self.UNHEADED, crimp_linebreaks=False, **off)

    def test_the_step_does_not_depend_on_section_removal(self):
        out = self.clean(self.HEADED, remove_sections=False)
        assert MARK not in out and "## References" not in out

    def test_the_step_alone_changes_nothing_else(self):
        from markdowncleaner import CleanerOptions

        off = {k: False for k, v in vars(CleanerOptions()).items() if isinstance(v, bool)}
        off["remove_references_heuristically"] = True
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

    def test_unheaded_notes_are_kept_by_the_step(self):
        from markdowncleaner import MarkdownCleaner

        text = self.BODY + endnotes(60, heading=False).strip() + "\n"
        assert MarkdownCleaner()._remove_reference_lists(text) == text

    def test_keep_references_switches_only_the_heuristic_off(self, tmp_path):
        from markdowncleaner.cli import main

        def run(text: str, *flags: str) -> int:
            source, target = tmp_path / "in.md", tmp_path / "out.md"
            source.write_text(text, encoding="utf-8")
            assert main([str(source), "-o", str(target), *flags]) == 0
            return target.read_text(encoding="utf-8").count(MARK)

        assert run(self.UNHEADED) <= 2
        assert run(self.UNHEADED, "--keep-references") == 30
        assert run(self.HEADED) == 0
        assert run(self.HEADED, "--keep-references") == 0  # the section patterns still remove it
        assert run(self.HEADED, "--keep-references", "--keep-sections") == 2


class TestTextThatIsNoList:
    """Text next to or like a list that is not references: it stays."""

    def test_a_table_with_a_year_column_is_kept(self):
        species = ["E. coli", "S. aureus", "P. aeruginosa", "K. pneumoniae", "C. difficile", "A. baumannii"]
        rows = ["| Isolate | Species | Year | Source | Ward | MIC |", "|---|---|---|---|---|---|"] + [
            f"| ST{i + 100} | {species[i % 6]} | {2005 + i % 15} | blood culture, adult patient | intensive care unit | {i % 8 + 1} |"
            for i in range(60)
        ]
        text = "## Results\n\n" + body(1600) + "\n\nTable 1. Isolates.\n\n" + "\n".join(rows) + "\n\n" + body(1600, 2) + "\n"
        assert find_reference_spans(text) == []

    def test_a_table_of_studies_is_kept(self):
        rows = ["| Study | Year | Journal | Design | N | Outcome |", "|---|---|---|---|---|---|"] + [
            f"| Abbott et al. | {2010 + i % 3} | Journal of Health Economics | randomised controlled trial | {120 + i} | improved |"
            for i in range(40)
        ]
        text = "## Results\n\n" + body(1600) + "\n\n" + "\n".join(rows) + "\n\n" + body(1600, 2) + "\n"
        assert find_reference_spans(text) == []

    def test_a_list_is_cut_at_a_table(self):
        table = "| Year | Journal |\n|---|---|\n| 1990 | Journal of Applied Inquiry, 3, 100–120. |\n"
        text = body(3000) + "\n\n" + entries(30, sep="\n") + "\n\n" + table + "\n" + body(800, 2) + "\n"
        ((a, b),) = find_reference_spans(text)
        assert text[a:b].count(MARK) >= 29 and b <= text.index("| Year")

    def test_a_list_set_as_a_table_of_one_column_is_removed(self):
        rows = "\n".join(f"| {author_year_entry(i)} |" for i in range(15, 30))
        text = body(3000) + "\n\n" + entries(15) + "\n\n" + rows + "\n\n" + body(800, 2) + "\n"
        assert removed(text).count(MARK) >= 28

    def test_one_line_with_pipes_is_no_table(self):
        text = body(3000) + "\n\n" + entries(15, sep="\n") + "\n| a stray | line |\n" + entries(15, 15, sep="\n") + "\n"
        assert removed(text).count(MARK) >= 28

    def test_a_list_under_a_reference_heading_set_as_a_table_is_removed(self):
        rows = "\n".join(f"| [{i + 1}] | {author_year_entry(i)} |" for i in range(10))
        text = "## Intro\n\n" + body(800) + "\n\n## References\n\n| | |\n|---|---|\n" + rows + "\n"
        assert removed(text).count(MARK) == 10

    @pytest.mark.parametrize("sep", ["\n\n", "\n"])
    def test_an_author_note_after_an_unheaded_list_is_kept(self, sep):
        rows = [
            f"{SURNAMES[i % 16]}, John. A Study of Committees and Voting Rules, Volume {i}. "
            f"Cambridge: Cambridge University Press, {1990 + i % 30}."
            for i in range(25)
        ]
        note = (
            "John Abbott is Professor of Politics at the University. He received his PhD in 1995. His book "
            "Voting Rules was published by Cambridge University Press in 2010, and his articles appeared in the "
            "Journal of Politics, 2012."
        )
        text = body(1600) + "\n\n" + sep.join(rows) + "\n\n" + note + "\n\n" + body(1600, 2) + "\n"
        assert note in kept(text)
        assert removed(text).count("Volume") >= 24

    def test_fragments_of_entries_set_apart_go_with_the_list(self):
        # A converter that sets every fragment apart with blank lines. (The last fragment
        # of the last entry stays: a known limit.)
        rows = "\n\n".join(
            f"{SURNAMES[i % 16]}, J. K. ({1980 + i}). A study of decision making under constraint.\n\n"
            f"Journal of Applied Inquiry, {10 + i}, {100 + i}–{120 + i}."
            for i in range(30)
        )
        text = body(1600) + "\n\n" + rows + "\n\n" + body(1600, 2) + "\n"
        assert "Journal of Applied Inquiry, 38" in removed(text) and removed(text).count("(19") >= 19

    def test_running_text_under_a_heading_literatur_is_kept(self):
        prose = (
            "Die Literatur der Stadt war in jener Zeit reich an Werken, die von den Leuten gern gelesen "
            "wurden und die man auch in den Schulen las. "
        ) * 12
        text = "## Kultur\n\n" + body(800) + "\n\n## Literatur\n\n" + prose + "\n\n## Musik\n\n" + body(800, 2) + "\n"
        assert find_reference_spans(text) == []

    def test_a_short_list_under_a_heading_literatur_is_removed(self):
        text = "## Kultur\n\n" + body(800) + "\n\n## Literatur\n\n" + TWO + "## Musik\n\n" + body(800, 2) + "\n"
        assert removed(text).count("Press.") == 2 and "Musik" in kept(text)

    def test_german_entries_without_english_cues_under_literatur_are_removed(self):
        rows = (
            "Becker, Irene (1998), Vergleich und Bewertung alternativer Grundsicherungskonzepte, Frankfurt am Main\n\n"
            "Hauser, Richard (1996), Ziele und Möglichkeiten einer Sozialen Grundsicherung, Baden-Baden\n\n"
        )
        text = "## Kultur\n\n" + body(800) + "\n\n## Literatur\n\n" + rows + "## Musik\n\n" + body(800, 2) + "\n"
        assert "Becker" in removed(text) and "Hauser" in removed(text) and "Musik" in kept(text)

    def test_a_last_entry_that_opens_with_a_surname_and_initial_is_removed(self):
        rows = [f"{SURNAMES[i % 16]} J. {1980 + i}. Evidence on markets, part {i}. J. Econ. Perspect. {i + 1}:23–40" for i in range(40)]
        rows.append("Yinger J. 1998. Evidence on discrimination in consumer markets, which was found. J. Econ. Perspect. 12:23–40.")
        text = body(1600) + "\n\n## Literature Cited\n\n" + "\n".join(rows[:20]) + "\n\n" + "\n\n".join(rows[20:]) + "\n\n" + body(900, 2) + "\n"
        assert "Yinger J. 1998" in removed(text)

    @pytest.mark.parametrize(
        "after",
        [
            "Über das Verfahren wurde lange beraten.\nÄhnlich sah es der Ausschuss.\n"
            "Übrigens zeigte J. K. Abbott (S. 5), dass sich nichts geändert hat.\n",
            "État des lieux du comité en hiver.\nÉgalement, la procédure fut examinée.\n"
            "À ce propos, J. K. Abbott a montré (p. 5) que rien n'a changé.\n",
        ],
    )
    def test_prose_lines_after_a_list_that_open_with_an_accented_capital_are_kept(self, after):
        row = "Smith, J. A study (2001), 11–19.".ljust(49) + "\n"
        text = "x" * 2999 + "\n" + row * 60 + after + "plain " * 100
        assert after in kept(text)
        assert removed(text).count("Smith, J.") == 60


class TestARunningHeadThatNamesTheList:
    @pytest.mark.parametrize("page_break", ["\f", "\n\n"])
    def test_a_plain_line_references_on_every_page_does_not_cut_the_list(self, page_break):
        pages = [entries(6, sep="\n"), entries(28, 6, sep="\n"), entries(6, 34, sep="\n")]
        text = body(1600) + "\n\n" + (page_break).join("References\n\n" + p + "\n" for p in pages)
        assert removed(text).count(MARK) == 40

    def test_notes_before_a_plain_line_references_are_still_told_from_the_list(self):
        text = body(1600) + "\n\n" + endnotes(40, heading=False).strip() + "\n\nReferences\n\n" + entries(30, sep="\n") + "\n"
        assert removed(text).count(MARK) == 30
        assert "References" not in kept(text)[-200:]
        assert kept(text).count("\n") > 40


class TestCitingParagraphsBeforeAnUnheadedList:
    """Paragraphs of running text that cite in every sentence stay; the list after them goes."""

    PARA = (
        "The committee could not decide on the matter, as Abbott (1990, p. 12) has shown in some detail. "
        "It was Baker (1991, pp. 40-45) who first said that this was not a problem of rules but of voters. "
        "We think that Carter (1992, p. 7) is right when he says there were no good options at the time. "
    ) * 2

    def paragraphs(self, n: int) -> list[str]:
        return [self.PARA.replace("committee", f"committee{j}").strip() for j in range(n)]

    @pytest.mark.parametrize("n", [1, 2, 4, 8])
    @pytest.mark.parametrize("sep", ["\n\n", "\n"])
    def test_the_paragraphs_stay_and_the_list_goes(self, n, sep):
        text = body(1600) + "\n\n" + "\n\n".join(self.paragraphs(n)) + "\n\n" + entries(40, sep=sep) + "\n"
        assert all(p in kept(text) for p in self.paragraphs(n))
        assert removed(text).count(MARK) >= 38

    def test_hard_wrapped_paragraphs_stay_and_the_list_goes(self):
        import textwrap

        wrapped = ["\n".join(textwrap.wrap(p, 78)) for p in self.paragraphs(4)]
        text = body(1600) + "\n\n" + "\n\n".join(wrapped) + "\n\n" + entries(40, sep="\n") + "\n"
        assert all(p in kept(text) for p in wrapped)
        assert removed(text).count(MARK) >= 38

    def test_citing_paragraphs_alone_are_kept(self):
        text = body(1600) + "\n\n" + "\n\n".join(self.paragraphs(8)) + "\n\n" + body(1600, 2) + "\n"
        assert find_reference_spans(text) == []

    def test_terse_citing_lines_after_the_paragraphs_are_not_taken_for_a_list(self):
        # Terse lines that cite read as a list by themselves (a known limit); after
        # paragraphs of running text they must show entries to be one.
        terse = "\n".join(f"{SURNAMES[i % 16]} ({1980 + i}) compared the samples on pp. {10 + i}–{14 + i}." for i in range(60))
        text = body(1600) + "\n\n" + "\n\n".join(self.paragraphs(4)) + "\n\n" + terse + "\n\n" + body(1600, 2) + "\n"
        assert find_reference_spans(text) == []


class TestTheRestOfAListAfterAHeadingThatEndsIt:
    """A heading that ends a list is not the end of the stretch: what follows it is
    examined as a list without a heading would be."""

    def test_a_running_head_above_the_lists_level(self):
        text = (
            body(1600) + "\n\n## References\n\n" + entries(12) + "\n\n# Committees and Voting Rules\n\n"
            + entries(28, 12) + "\n"
        )
        assert removed(text).count(MARK) == 40
        assert "# Committees and Voting Rules" in kept(text)

    def test_a_running_head_with_a_line_of_page_furniture(self):
        furniture = "This article is protected by copyright. All rights reserved."
        text = (
            body(1600) + "\n\n## References\n\n" + entries(12) + "\n\n## 48 Committees and Voting\n\n" + furniture
            + "\n\n" + entries(28, 12) + "\n"
        )
        assert removed(text).count(MARK) >= 39
        assert furniture in kept(text)

    def test_a_short_rest_is_kept(self):
        text = (
            body(1600) + "\n\n## References\n\n" + entries(30) + "\n\n# The Next Chapter\n\nIt was a long year.\n\n"
            + entries(5, 30) + "\n"
        )
        assert removed(text).count(MARK) == 30

    def test_citing_prose_under_the_next_chapter_is_kept(self):
        chapter = "# The Next Chapter\n\n" + citing_prose(40, sep=" ") + "\n"
        text = body(1600) + "\n\n## References\n\n" + entries(30) + "\n\n" + chapter
        assert removed(text).count(MARK) == 30
        assert chapter in kept(text)

    def test_a_bibliographic_essay_under_the_next_heading_is_kept(self):
        essay = (
            "actual desires, as they often are. Contemporary philosophers who come close are Mark Murphy, "
            '"The Simple Theory," Nous 33 (1999): 247–72, and Simon Keller\'s "Welfare and the Achievement of '
            'Goals," Philosophical Studies 121 (2004): 27–41. Richard Taylor\'s "The Meaning of Life," from his '
            "book Good and Evil (Prometheus Books, 2000), pp. 256–68, takes the view that it gives a life meaning. "
        ) * 5
        text = body(1600) + "\n\n## References\n\n" + entries(30) + "\n\n# Very few have defended the view of\n\n" + essay + "\n"
        assert removed(text).count(MARK) == 30 and essay in kept(text)

    def test_notes_under_the_next_heading_are_kept(self):
        text = body(1600) + "\n\n## References\n\n" + entries(30) + "\n\n# Notes\n\n" + endnotes(40, heading=False) + "\n"
        assert removed(text).count(MARK) == 30
        assert "# Notes" in kept(text) and kept(text).count("\n") > 40

    def test_many_headings_that_end_a_list_take_linear_time(self):
        unit = "## A Section Heading\n\nIt was said that this is not what we were told.\n\n" + entries(3) + "\n\n"
        times = []
        for n in (400, 1600):
            start = time.perf_counter()
            find_reference_spans(unit * n)
            times.append(time.perf_counter() - start)
        assert times[1] < 12 * times[0] + 0.5


class TestAClosingStatementBeforeAnUnheadedList:
    """A short closing section (funding, data availability) right before a list without a
    heading: the statement stays and the list goes, wherever the dense stretch starts."""

    @pytest.mark.parametrize(
        "heading, statement",
        [
            ("## Conclusion", "We conclude that committees matter."),
            ("## Data availability", "Data are available from the authors on request."),
            ("## Conflict of interest", "The authors declare none."),
            ("## Author contributions", "Both authors wrote the paper."),
            ("Funding", "This work was supported by the Foundation."),
            ("**Acknowledgements**", "We thank the members of the committee for their time."),
        ],
    )
    def test_the_statement_stays_and_the_list_goes_at_every_offset(self, heading, statement):
        for pad in range(0, 250, 10):
            text = "## Intro\n\n" + body(1600) + "x" * pad + "\n\n" + heading + "\n\n" + statement + "\n\n" + entries(40) + "\n"
            assert removed(text).count(MARK) >= 38, pad
            assert heading + "\n\n" + statement in kept(text), pad

    def test_a_statement_that_cites_stays(self):
        statement = "This work was supported by the Foundation (2019) and by J. K. Abbott, whom we thank, under grant 12."
        for pad in range(0, 250, 10):
            text = "## Intro\n\n" + body(1600) + "x" * pad + "\n\n## Funding\n\n" + statement + "\n\n" + entries(40) + "\n"
            assert statement in kept(text), pad

    def test_citing_prose_under_a_closing_heading_is_kept(self):
        for pad in range(0, 250, 50):
            section = "## Conclusion\n\n" + citing_prose(40) + "\n"
            text = "## Intro\n\n" + body(1600) + "x" * pad + "\n\n" + section
            assert section in kept(text), pad

    def test_dated_rows_under_an_appendix_heading_are_kept(self):
        rows = "\n".join(f"{SURNAMES[i % 16]}, J. K. ({1980 + i}). Vote in the Journal of Applied Inquiry, {i}, 3–9." for i in range(40))
        for pad in range(0, 250, 50):
            text = "## Intro\n\n" + body(1600) + "x" * pad + "\n\n## Appendix B\n\n" + rows + "\n"
            assert find_reference_spans(text) == [], pad


class TestWhatTheNewRulesMustNotDelete:
    """Regressions found in review of the rules above."""

    B = "Smith, J. (2020). Regional Voting Records. City Press, pp. 12–14.\n"

    @staticmethod
    def register(n: int) -> str:
        """Numbered and dated items that are no references."""
        return "".join(
            f"{i}. Regional infrastructure grant (2020). Award register printed by City Press, pp. 12–14.\n"
            for i in range(1, n + 1)
        )

    @staticmethod
    def note(i: int, formula: bool = False) -> str:
        return (
            f"{i}. " + ("See " if formula else "")
            + "Smith, J. (2020). Regional Voting Records and Municipal Elections. City Press, pp. 12–14.\n"
        )

    def test_a_table_counts_for_what_a_mixed_section_holds(self):
        text = (
            "## Notes and References\n\n| what we have | where it is |\n| --- | --- |\n| we have it | it is there |\n\n"
            "Smith, J. (2020). City Press.\n"
        )
        assert find_reference_spans(text) == []

    def test_an_escaped_pipe_does_not_make_a_table_of_one_column(self):
        text = "| Smith, J. (2020). Voting \\| Rules. City Press, pp. 12–14. |\n" * 40
        assert removed(text).count("Smith") == 40

    def test_text_after_paragraphs_that_were_no_entries_is_kept(self):
        sentence = "This survey documents regional voting patterns from 2020 for Cambridge University Press."
        text = (sentence.ljust(98) + "\n\n") * 31 + "Keep this note.".ljust(99) + "\n"
        assert "Keep this note." in kept(text)

    def test_a_numbered_register_after_citing_paragraphs_is_kept(self):
        text = ("We have shown that this is relevant (2020, p. 12). " * 20).rstrip() + "\n\n" + self.register(26)
        assert find_reference_spans(text) == []

    def test_a_numbered_register_under_a_heading_after_a_list_is_kept(self):
        text = "## References\n\n" + self.B * 34 + "\n# Project Register\n\n" + self.register(26)
        assert removed(text).count("grant") == 0 and removed(text).count("Smith") == 34

    def test_a_numbered_register_under_a_funding_heading_is_kept(self):
        text = "## Funding\n\nThe following awards supported the study.\n\n" + self.register(26)
        assert find_reference_spans(text) == []

    def test_notes_stay_notes_after_a_heading_inside_them(self):
        text = (
            "".join(self.note(i, i <= 3) for i in range(1, 13))
            + "\n## Source Commentary\n\nThese are the notes.\n\n"
            + "".join(self.note(i) for i in range(13, 61))
        )
        assert find_reference_spans(text) == []

    def test_the_rest_after_a_heading_does_not_change_the_notes_numbering_carried_on(self):
        text = (
            "".join(self.note(i, i <= 104) for i in range(101, 151))
            + "\n## Source Commentary\n\nThese are the notes.\n\n"
            + "".join(self.note(i, i <= 4) for i in range(1, 36))
            + "\n" * 1800
            + "".join(self.note(i) for i in range(151, 201))
        )
        assert find_reference_spans(text) == []

    @staticmethod
    def numbered(n: int, first: int = 1, what: str = "Voting rules") -> str:
        return "\n".join(
            f"{i}. Abbott, J. ({2000 + i % 20}). {what} {i}. Journal of Tests, 12(3): 123-145."
            for i in range(first, first + n)
        )

    def test_entries_right_under_a_funding_heading_are_kept(self):
        text = "## Funding\n\n" + self.numbered(32, what="Grant award")
        assert find_reference_spans(text) == []

    def test_a_running_head_does_not_join_notes_to_a_list(self):
        def item(i: int) -> str:
            date = "" if i <= 3 else f" ({2000 + i})."
            return (
                f"{i}. Abbott, J.{date} Committee voting rules and collective choice procedures with additional "
                "archival commentary. Journal of Tests, 12(3): 123-145."
            )

        text = (
            "References\n" + "\n".join(item(i) for i in range(1, 13)) + "\n\nReferences\n"
            + "\n".join(item(i) for i in range(13, 21))
        )
        assert find_reference_spans(text) == []

    def test_a_german_essay_after_citing_paragraphs_is_kept(self):
        essay = "\n".join(
            f"Becker, I. ({2000 + k}). Diese Deutung ist nicht haltbar, weil die Untersuchung die entscheidenden "
            "Fragen nicht beantwortet und die Darstellung daher erneut geprüft werden muss; ausserdem ist der "
            f"Zusammenhang mit den übrigen Ergebnissen nicht geklärt, wie die folgende Diskussion zeigt (p. {10 + k})."
            for k in range(12)
        )
        sentence = (
            "As Abbott (1990, p. 12) has shown, this is not the only interpretation, because that reading would not "
            "explain why the result was disputed or which evidence was considered relevant. "
        )
        text = "\n\n".join((sentence * 3)[:500] for _ in range(5)) + "\n\n" + essay
        assert find_reference_spans(text) == []

    def test_many_running_heads_take_linear_time(self):
        unit = "References\n" + self.B * 3
        times = []
        for n in (500, 2000):
            start = time.perf_counter()
            find_reference_spans(unit * n)
            times.append(time.perf_counter() - start)
        assert times[1] < 12 * times[0] + 0.5

    def test_a_heading_before_running_text_at_the_end_still_ends_the_stretch(self):
        padding = (
            "Annual totals: 2010 2011 2012 2013 2014 2015 recorded\n\n"
            "Installment bands 12–14. 15–17. 18–20. 21–23.\n\n"
        ) * 24
        tail = "Editorial addendum\nRecords follow\n\nThe report was issued by Cambridge University Press in 2020.\n"
        assert kept(padding + tail).endswith(tail)

    def test_notes_on_the_page_after_a_running_head_are_kept(self):
        notes = "".join(
            f"{i}. See the clerk's comments on the 2020 housing awards, especially the handwritten objections "
            "to the totals at pp. 12–14.\n"
            for i in range(1, 21)
        )
        text = "References\n" + self.numbered(32) + "\n\nReferences\n" + notes
        assert notes in kept(text) and removed(text).count("Voting rules") == 32

    def test_notes_before_a_closing_heading_still_count(self):
        prefix = "".join(f"[^{label}]: See the 2020 figures at pp. 12–14.\n" for label in "abcd")
        first = prefix + "\n## Funding\n" + self.numbered(32) + "\n"
        text = first + "\n" * (4500 - len(first)) + self.numbered(32, first=33) + "\n"
        assert find_reference_spans(text) == []
