"""
Regression tests for default_cleaning_patterns.yaml

These tests ensure that refactoring or consolidating regex patterns
does not change the cleaning behavior. Each test targets specific
pattern categories from the YAML configuration.

Run with: python -m pytest tests/test_pattern_regression.py -v
"""

import unittest
from markdowncleaner.markdowncleaner import MarkdownCleaner, CleanerOptions


class TestSectionsToRemove(unittest.TestCase):
    """Tests for sections_to_remove patterns."""

    def setUp(self):
        # Disable other cleaning to isolate section removal
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_whole_lines = False
        options.remove_within_lines = False
        options.remove_footnotes_in_text = False
        options.replace_within_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_removes_references_section(self):
        text = "# Introduction\nContent here.\n\n# References\n1. Citation one.\n2. Citation two."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("# Introduction", result)
        self.assertNotIn("# References", result)
        self.assertNotIn("Citation one", result)

    def test_removes_references_with_period(self):
        text = "# Content\nText.\n\n# References.\nRef content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# References.", result)

    def test_removes_numbered_references(self):
        text = "# Content\nText.\n\n# 7. References\nRef content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("References", result)

    def test_removes_bibliography_section(self):
        text = "# Main\nContent.\n\n# Bibliography\nEntries here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Bibliography", result)

    def test_removes_acknowledgements_section(self):
        text = "# Paper\nContent.\n\n# Acknowledgements\nThanks to everyone."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Acknowledgements", result)

    def test_removes_acknowledgments_american_spelling(self):
        text = "# Paper\nContent.\n\n# Acknowledgments\nThanks."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Acknowledgments", result)

    def test_removes_funding_section(self):
        text = "# Study\nContent.\n\n# Funding\nGrant details."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Funding", result)

    def test_removes_endnotes_section(self):
        text = "# Article\nContent.\n\n# Endnotes\n1. Note one."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Endnotes", result)

    def test_removes_works_cited_section(self):
        text = "# Essay\nContent.\n\n# Works Cited\nAuthor, Title."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Works Cited", result)

    def test_removes_notes_section(self):
        text = "# Article\nContent.\n\n# Notes\nNote content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Notes", result)

    def test_removes_keywords_section(self):
        text = "# Abstract\nContent.\n\n# Keywords\nword1, word2"
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Keywords", result)

    def test_removes_author_biographies(self):
        text = "# Conclusion\nContent.\n\n# Author Biographies\nJohn Doe is..."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Author Biographies", result)

    def test_removes_about_the_author(self):
        text = "# End\nContent.\n\n# About the author\nBio here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# About the author", result)

    def test_removes_table_of_contents(self):
        text = "# Book\n\n# Table of Contents\n1. Chapter 1\n\n# Chapter 1\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Table of Contents", result)
        self.assertIn("# Chapter 1", result)

    def test_removes_declaration_competing_interest(self):
        text = "# Results\nData.\n\n# Declaration of Competing Interest\nNone."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Declaration of Competing Interest", result)

    def test_removes_compliance_ethical_standards(self):
        text = "# Methods\nDetails.\n\n# Compliance with Ethical Standards\nApproved."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Compliance with Ethical Standards", result)

    def test_removes_corresponding_author(self):
        text = "# Paper\nContent.\n\n# Corresponding author\nEmail here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Corresponding author", result)

    def test_removes_disclosure_statement(self):
        text = "# Study\nContent.\n\n# Disclosure statement\nNo conflicts."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("# Disclosure statement", result)

    def _section_kept(self, heading):
        text = f"# Paper\nContent.\n\n## {heading}\nBody of the section.\n\n## Next\nMore."
        return "Body of the section." in self.cleaner.clean_markdown_string(text)

    def test_keeps_body_sections_that_contain_a_pattern_name(self):
        # The name patterns match the whole heading, not a part of it
        for heading in [
            "Funding Mechanisms for Public Research", "Contents of the Archive",
            "The Consumer Price Index", "Contributors to Inflation", "Licenses and Liability",
            "Checking References", "Cross References", "Preface to Kant's Critique",
            "Preface to the debate over the critical edition",
            "Acknowledgement of Risk in Clinical Trials", "Notes on Method",
            "The Structure of Bibliography Databases", "Corresponding Author Bias",
            "A Dedication to Craft", "Keywords in Context", "Open Research Article Formats",
            "About the Author Function", "General Rights and Duties", "Endnotes as Genre",
            "License to Kill", "Why Works Cited Lists Fail", "Research Article Retractions",
            "Disclosure Statements in Finance", "Indexing the Index",
            "Civil License", "Civic Contributors", "Civil Notes", "I Notes", "Vivid Index",
        ]:
            with self.subTest(heading=heading):
                self.assertTrue(self._section_kept(heading))

    def test_removes_whole_heading_names_and_their_variants(self):
        for heading in [
            "Funding", "Funding.", "Funding information", "Funding statement", "Funding sources",
            "6. Funding", "6 Funding", "VII. Acknowledgements", "Acknowledgments",
            "Acknowledgements and Funding", "Funding and Acknowledgments",
            "References", "References:", "8.References", "IX. REFERENCES", "Selected References",
            "Notes and References", "Bibliography", "Select Bibliography", "Selected Bibliography",
            "Annotated Bibliography", "Works Cited", "Notes", "Notes:", "Endnotes",
            "Citations: 12", "Index", "Subject Index", "Name Index", "Author Index",
            "Preface", "Preface to the Second Edition", "Preface to the Fourth Edition",
            "Contents", "Table of Contents", "List of Figures", "List of Tables",
            "Contributors", "List of Contributors", "Notes on Contributors", "About the Contributors",
            "About the author", "About the authors", "Author Biography", "Author Biographies",
            "Authors' Note", "Author's Note", "Author Note", "Corresponding author",
            "License", "Licence", "Dedication", "Dedication:", "ORCID", "ORCID iDs", "Keywords",
            "Declaration of Competing Interest", "Declaration of Conflicting Interests",
            "Published by: Wiley", "Provided by: The Library", "pdf version of the entry Kant",
            "ACM Reference Format:", "CCS Concepts", "Research Article", "Disclosure statement",
        ]:
            with self.subTest(heading=heading):
                self.assertFalse(self._section_kept(heading))

    def test_removes_authors_note(self):
        # Section removal handles this via sections_to_remove patterns
        text = "# Paper\nContent.\n\n# Authors Note\nNote here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Authors Note", result)


class TestStrayIdHeadings(unittest.TestCase):
    """A hyphenated heading is a title; a DOI tail or perma.cc code loses only its line."""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def _clean(self, heading):
        text = f"# Paper\nContent.\n\n## {heading}\nBody of the section stays.\n\n## Next\nMore."
        return self.cleaner.clean_markdown_string(text)

    def test_keeps_sections_with_a_hyphenated_title(self):
        for heading in ["Sense-Data", "COVID-19", "Cost-Benefit", "Cross-References", "SARS-CoV-2",
                        "2020-2021", "Post-2008", "State-of-the-Art", "AAAI-2020", "K-12",
                        "2024-01-15", "11-09-2001", "2024-01-15-meeting", "ISO-8601-1-2019"]:
            with self.subTest(heading=heading):
                result = self._clean(heading)
                self.assertIn(f"## {heading}", result)
                self.assertIn("Body of the section stays.", result)

    def test_removes_only_the_line_of_a_stray_id_heading(self):
        for heading in ["s11023-010-9191-1", "s10676-021-09606-x", "978-0-19-880525-1",
                        "GKW2-KN8T].", "7XQ3-ABCD]"]:
            with self.subTest(heading=heading):
                result = self._clean(heading)
                self.assertNotIn(heading, result)
                self.assertIn("Body of the section stays.", result)


class TestBadLinesPatterns(unittest.TestCase):
    """Tests for bad_lines_patterns - entire lines that should be removed."""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_sections = False
        options.remove_within_lines = False
        options.remove_footnotes_in_text = False
        options.replace_within_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_removes_copyright_all_rights_reserved(self):
        text = "Content here.\nAll rights reserved.\nMore content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("All rights reserved", result)

    def test_removes_copyright_line(self):
        text = "Content.\nCopyright 2023 by Author Name.\nMore content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Copyright 2023", result)

    def test_removes_doi_lines(self):
        text = "Title.\ndoi: 10.1234/example.123\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("doi:", result)

    def test_removes_doi_url_format(self):
        text = "Reference.\n10.1234/journal.pone.0123456\nNext line."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("10.1234/journal", result)

    def test_removes_email_addresses(self):
        text = "Contact info.\nauthor@university.edu\nMore text."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("author@university.edu", result)

    def test_removes_urls(self):
        text = "See website.\nhttps://example.com/path/to/resource\nContinued."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("https://example.com", result)

    def test_removes_http_urls(self):
        text = "Link.\nhttp://example.org/page\nText."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("http://example.org", result)

    def test_removes_issn(self):
        text = "Journal info.\nISSN 1234-5678\nArticle."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("ISSN", result)

    def test_removes_isbn(self):
        text = "Book info.\nISBN 978-0-123456-78-9\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("ISBN", result)

    def test_removes_arxiv(self):
        text = "Preprint.\narxiv: 2301.12345\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("arxiv:", result)

    def test_removes_jstor(self):
        text = "Source.\nJSTOR stable/12345\nText."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("JSTOR", result)

    def test_removes_received_accepted_line(self):
        text = "Abstract.\nReceived 1 Jan 2023; accepted 15 Feb 2023\nIntro."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Received", result)

    def test_removes_received_line(self):
        text = "Title.\nReceived: January 1, 2023\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Received:", result)

    def test_removes_keywords_line(self):
        text = "Abstract.\nKeywords: machine learning, AI\nIntroduction."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Keywords:", result)

    def test_removes_key_words_line(self):
        text = "Abstract.\nKey words: neural networks\nIntro."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Key words:", result)

    def test_removes_conflict_of_interest(self):
        text = "Discussion.\nConflict of Interest: None declared.\nConclusion."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Conflict of Interest", result)

    def test_removes_open_access_line(self):
        text = "Article.\nOpen Access article under CC license.\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Open Access", result)

    def test_removes_department_of_line(self):
        text = "Authors.\nDepartment of Computer Science, University.\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Department of", result)

    def test_removes_copyright_symbol(self):
        text = "Footer.\n© 2023 Publisher Name\nNext page."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("©", result)

    def test_removes_registered_trademark(self):
        text = "Product.\nBrandName® Software\nFeatures."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("®", result)

    def test_removes_figure_caption_lines(self):
        text = "Content.\nFig. 1 Description of figure.\nMore text."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Fig.", result)

    def test_removes_figure_numbered(self):
        text = "Text.\nFigure 1: Caption here.\nContinued."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Figure 1:", result)

    def test_removes_table_caption_lines(self):
        text = "Data.\nTable 1: Results summary.\nDiscussion."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Table 1:", result)

    def test_removes_first_published_line(self):
        text = "Article.\nFirst published online: Jan 2023\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("First published", result)

    def test_removes_published_online_line(self):
        text = "Paper.\nPublished online: 2023-01-15\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Published online:", result)

    def test_removes_correspondence_line(self):
        text = "Authors.\nCorrespondence: author@email.com\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Correspondence:", result)

    def test_removes_unicode_footnote_lines(self):
        text = "Content.\n¹ This is a footnote.\nMore content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("¹ This is a footnote", result)

    def test_removes_latex_superscript_footnote(self):
        text = "Text.\n\\textsuperscript{1} Footnote text.\nMore."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("\\textsuperscript{1}", result)

    def test_removes_ibid_footnotes(self):
        text = "Content.\n5 Ibid., p. 123.\nMore content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Ibid.", result)

    def test_removes_see_note_lines(self):
        text = "Reference.\n12. See note 5 above.\nContinued."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("See note", result)

    def test_removes_supra_note_lines(self):
        text = "Citation.\n23 Author, supra note 15.\nText."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("supra note", result)

    def test_removes_all_caps_lines(self):
        text = "Content.\nCHAPTER ONE\nThe story begins."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("CHAPTER ONE", result)

    def test_removes_html_comments(self):
        text = "Content.\n<!-- This is a comment -->\nMore content."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("<!--", result)

    def test_removes_nsf_grant_lines(self):
        text = "Funding.\nNational Science Foundation (NSF) Grant No. 1234567\nResearch."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("NSF", result)

    def test_removes_grant_number_lines(self):
        text = "Support.\nGrant Number 123456789\nMethods."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Grant Number", result)

    def test_removes_dagger_lines(self):
        text = "Authors.\n† Equal contribution\nAbstract."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("†", result)

    def test_removes_double_dagger_lines(self):
        text = "Info.\n‡ Corresponding author\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("‡", result)

    def test_removes_thanks_lines(self):
        text = "Paper.\nWe thank the reviewers for helpful comments.\nIntro."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("thank the reviewers", result)

    def test_removes_grateful_lines(self):
        text = "Content.\nI am grateful for feedback from participants.\nMore."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("grateful for feedback", result)

    def test_removes_this_content_downloaded(self):
        text = "Article.\nThis content downloaded from 192.168.1.1\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("This content downloaded", result)

    def test_removes_creative_commons_line(self):
        text = "License.\nopen access article under the terms of the Creative Commons\nText."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Creative Commons", result)

    def test_removes_author_contributions_line(self):
        text = "Methods.\n** Author contributions: AB designed study.\nResults."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Author contributions", result)

    def test_removes_views_expressed_line(self):
        text = "Disclaimer.\nThe views expressed in this article are...\nContent."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("views expressed in this", result)

    def test_removes_competing_interests_line(self):
        text = "Declarations.\nCompeting interests: None.\nReferences."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("Competing interests", result)

    def test_removes_us_zip_code_lines(self):
        text = "Address.\nBoston, MA 02115, USA\nContact."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("MA 02115", result)


class TestAuthorYearLineRule(unittest.TestCase):
    """The author-year rule takes a spaced citation ('Kim , J . (1998) . ...'), not prose that cites."""

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_paragraphs_that_cite_with_et_al(self):
        for line in [
            "In contrast to training-set attacks, Cadamuro et al. (2016) consider the task of taking an incorrect test prediction and finding a small set of training points.",
            "We note that the original method of Agarwal et al. (2016) dealt only with generalized linear models.",
            "The other option, and most influentially proposed by Ribeiro et al . (2016) in their approach, is to sample.",
            "Erasmus et al. (2020) use their account of interpretability to propose an alternative framework.",
            "The trial ended early. (2016) was a hard year for the lab and its funders.",
            "The rule was upheld in the U.S. (2019) and later in Canada, where the court followed it.",
            "Kim, J. (1998) argues that scientific models represent counterfactual structure.",
            "In the replication, Kim, J. (1998) was used as the baseline for every comparison.",
            "This was true of World War I. (1918) marks the end of that period in the textbooks.",
            # a clean entry is left to the reference step
            "Bokulich, A. (2011). How scientific models can explain. Synthese 180(1), 33-45.",
        ]:
            with self.subTest(line=line):
                self.assertFalse(self._removed(line))

    def test_removes_entries_and_notes_that_cite(self):
        for line in [
            "- 15 Bokulich , A . (2011) . How scientific models can explain . Synthese 180 (1) , 33 - 45 .",
            "- 11 Hempel , C . G . &amp; Oppenheim , P. P. (1948) . Studies in the logic of explanation .",
            "- 22 A related question is asked by Zednik , C . (2019) . Solving the black box problem.",
            "- 9 Kaminski , M . E . (2019a) . The right to explanation, explained.",
        ]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))


class TestNumberedLineWithYearRule(unittest.TestCase):
    """A numbered line goes for its year only when the year follows a number, as in a legal citation."""

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_numbered_paragraphs_that_mention_a_year(self):
        for line in [
            "4. Operationalism and Conventionalism Above we saw that mathematical theories of measurement are primarily concerned with scales, as Stevens (1946) argued.",
            "1. Introduction. Although phenomena are investigated by using observed data, Bogen and Woodward (1988) hold that they are not observed.",
            "3.2.1 Linear Models in Continuous Spaces. Linear models are designed to give a single measure, following Ribeiro (2016) and others.",
            "1 readers who have followed Berkeley up to this may throw up their hands, as Moore (1903) did.",
            "16 Discussions using this example appear in, among other places, de Regt and Dieks (2005) and Mizrahi (2012).",
        ]:
            with self.subTest(line=line):
                self.assertFalse(self._removed(line))

    def test_removes_footnotes_with_a_legal_citation(self):
        for line in [
            "92. PRISCILLA M. REGAN, LEGISLATING PRIVACY: TECHNOLOGY, SOCIAL VALUES, AND PUBLIC POLICY 101 (1995).",
            "91. Fair Credit Reporting Act, Pub. L. No. 91-508, 84 Stat. 1127 (1970) (codified as amended).",
            "220. Tom R. Tyler, What Is Procedural Justice?, 22 LAW & SOC'Y REV. 103, 104 (1988).",
            "86. 15 U.S.C. §§ 1681-1681x (2012).",
            "87. 15 U.S.C. §§ 1691-1691f(2012).",
        ]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))


class TestMarkerRulesLengthLimit(unittest.TestCase):
    """A URL, an email address or a mark like (c) removes a short line, not a paragraph."""

    PROSE = ("In this section, we present simulated user experiments to evaluate the utility of "
             "explanations in trust-related tasks. In particular, we address the following questions "
             "about the classifiers and whether a reader can come to trust a single prediction. ")

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_a_paragraph_that_contains_a_marker(self):
        for tail in [
            "Code and data are available at https://github.com/marcotcr/lime-experiments.",
            "Questions may be sent to the first author at jane.doe@example.org at any time.",
            "The results were first published in a technical report of the institute.",
            "The data come from JSTOR and from the archive of the society.",
            "The ISSN and the ISBN of each item were recorded by hand.",
            "The symbol † marks the items that were added later.",
            "The symbol ‡ marks the items that were removed later.",
            "The identifier 10.1093/bjps/axx012 was recorded for each item, see doi: above.",
            "The mark © appears on every page, as do ® and ™ in the product names.",
            "The office is at 770 Broadway, New York, NY 10003, where the interviews took place.",
            "The manuscript was received in May 2018 and accepted in September 2018.",
        ]:
            with self.subTest(tail=tail):
                self.assertGreater(len(self.PROSE + tail), 250)
                self.assertFalse(self._removed(self.PROSE + tail))

    def test_limit_is_250_characters(self):
        self.assertTrue(self._removed("x" * 249 + "©"))
        self.assertFalse(self._removed("x" * 250 + "©"))
        self.assertFalse(self._removed("The database has a field named Published online: " + "value " * 50))
        for mark in ["correspondence: letters between the two", "Print Publication Date: as a field", "key words: as a field"]:
            with self.subTest(mark=mark):
                self.assertFalse(self._removed(self.PROSE + "The archive holds the " + mark + " and more."))
        for line in ["Correspondence: Jane Doe, Department of Philosophy", "Print Publication Date: 2019", "Key words: models, data"]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))

    def test_still_removes_short_boilerplate_lines(self):
        for line in [
            "Code is available at https://github.com/marcotcr/lime-experiments.",
            "Contact: jane.doe@example.org",
            "First published in Great Britain in 1956 by Routledge",
            "Your use of the JSTOR archive indicates your acceptance of the Terms",
            "ISSN 1234-5678", "ISBN 978-0-19-880525-1", "Jane Doe† and John Roe‡",
            "© 2020 The Authors", "doi: 10.1093/bjps/axx012",
            "*Present address: Facebook AI Research, 770 Broadway, New York, NY 10003, USA.",
            "Received August 5, 2018, accepted September 4, 2018, date of publication September 17, 2018.",
            "Published online: 3 May 2020", "Accepted: 4 June 2020", "Copyright 2020 by the authors",
        ]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))

    def test_removes_long_notices_by_their_phrase(self):
        pad = " and so on" * 30
        for line in [
            "JSTOR is a not-for-profit service that helps scholars, researchers, and students discover" + pad,
            "Notice : This PDF version was distributed by request to members of the Friends of the SEP Society" + pad,
            "Permission to make digital or hard copies of all or part of this work for personal use" + pad,
            "†To contact the author, please write to: Department of Economics, University of Amsterdam" + pad,
        ]:
            with self.subTest(line=line[:40]):
                self.assertTrue(self._removed(line))


class TestGluedFootnoteNumberRule(unittest.TestCase):
    """A number glued to a capitalised word is a footnote; before a lowercase word it is a stray digit."""

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_body_lines(self):
        for line in [
            "3D printing has lowered the cost of prototypes in many fields of engineering.",
            "14C dating places the find in the early Bronze Age, well before the settlement.",
            "2nd edition readers will notice that the chapter on perception has been rewritten.",
            "20th century, Robert Millikan was interested in precisely measuring the charge on an electron.",
            "2do their homework, create a public record, and include public comments.",
            "37are not aware of the existence of the decision-making process.",
        ]:
            with self.subTest(line=line):
                self.assertFalse(self._removed(line))

    def test_removes_footnotes_with_a_glued_number(self):
        for line in [
            "40Ian Hacking, Representing and Intervening, p. 185.",
            "42Grover Maxwell, \"The Ontological Status of Theoretical Entities,\" in",
            "29The discovery of the weak neutral current is an obvious example.",
            "3For use at this point, a more explicit definition of models of the data would run as follows.",
        ]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))


class TestNumberedListItems(unittest.TestCase):
    """'- 3. text' is a numbered list item; it goes only when it reads as a footnote that cites."""

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_numbered_list_items(self):
        for line in [
            "- 1. Grounded on a first elaboration of concepts and terms used in research, we propose a taxonomy.",
            "- 1. Introduction. Recently, philosophers have argued that experiments explore.",
            "- 4. Why do birds build nests? Because they want to have a place to lay their eggs.",
            "- 12. That some aspects of measurement are conventional is uncontroversial among philosophers.",
            "- 7. The Consumer Financial Protection Bureau (CFPB) publishes a list of specific reasons.",
            "7. The Consumer Financial Protection Bureau (CFPB) publishes a list of specific reasons.",
            "- 2. Notebook design affects reproducibility.",
            "- 3. Seed selection determines the sample.",
            "- 4. Noteworthy cases are listed in the appendix.",
            "- 2. We compare COVID-19 (2020) with earlier outbreaks.",
            "3. We use the data from Phase 2 (2021) to validate the model.",
            "- 2. ID. The identifier is assigned before enrollment.",
            "- 2. Note that the estimator is unbiased under random assignment.",
            "- 3. See Figure 2 for the complete derivation.",
            "- 3. See Table 4 and Section 2 for the full list.",
            "3. See the appendix for details of the sample.",
            "- 4. We compare the estimators (cf. Section 3) and report both bias and variance.",
            "1. Experiment 2 (2020) replicated the result with a larger sample.",
            "3. Note, however, that the estimator is unbiased under random assignment, a point the referee pressed.",
            "3. Note first that the sample is small and the effect is large.",
            "3. The mortality profile of COVID-19 (2020), although similar to that of SARS, differed sharply.",
            "2. The trial, registered as NCT0412345 (2019), was halted early after the second interim analysis.",
            "4. The sample of wave 2 (2019): a description of the households that took part.",
            "4. Figure 2 (2017) summarizes the cohort before we describe the intervention.",
        ]:
            with self.subTest(line=line):
                self.assertFalse(self._removed(line))

    def test_removes_list_items_that_are_citing_footnotes(self):
        for line in [
            "- 19. See Brennan-Marquez, \"Plausible Cause\", 70 VAND. L. REV. 1249.",
            "- 41. Brauneis & Goodman, supra note 39, at 153-60.",
            "- 72. Id. at 12.",
            "- 73. Ibid., p. 14.",
            "- 140. Kiel Brennan-Marquez, Plausible Cause, 70 VAND. L. REV. 1249, 1280-97 (2017).",
            "- 15. Cf. Smith, at 12.",
            "15. But cf. Smith, at 12.",
            "12 See Smith, at 14.", "- 3. Note, The Right to Explanation, 34 Harv. L. Rev. 12.", "12. Note 4 above.",
            "100. Id. § 1691(d)(2)(B).",
            "91. Fair Credit Reporting Act, 84 Stat. 1127 (1970) (codified as amended at 15 U.S.C.).",
            "158. See, e.g., Leo Breiman, Statistical Modeling, 16 STAT. SCI. 199, 206 (2001); Lou et al.",
        ]:
            with self.subTest(line=line):
                self.assertTrue(self._removed(line))


    def test_keeps_a_long_footnote_that_discusses(self):
        # Over 250 characters a numbered footnote is text, even when it cites
        long_note = ("- 20 Sober writes: \"the empiricist's preoccupation with sense experience takes the form "
                     "of a thesis about the role of observation in science\" [Sober, 2008, 129; cf. 135]. "
                     "Similarly, for Cartwright the point is that models are tools, and the argument that "
                     "follows takes both claims seriously before rejecting the second.")
        self.assertGreater(len(long_note), 250)
        for line in [long_note, long_note[2:], long_note.replace("cf. 135", "Id. at 12, 435-37 (2017)")]:
            with self.subTest(line=line[:40]):
                self.assertFalse(self._removed(line))


class TestPathAndImageRules(unittest.TestCase):
    """Five slashes remove a short line with a path or URL, not a paragraph; images go at any length."""

    PROSE = ("Such lists of substantive issues, to which several others could be added, can be read as a "
             "call for governance. A governance model must open up spaces for cost-benefit discussion "
             "among the stakeholders, and it must do so before the systems are deployed at scale. ")

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def _removed(self, line):
        return self.cleaner._remove_whole_lines(line, self.cleaner.patterns.bad_lines_patterns) == ""

    def test_keeps_paragraphs_and_formulas(self):
        for line in [
            self.PROSE + "The goals illustrate this (see www.itu.int/en/ITU-T/AI/Pages/201706-default.aspx).",
            "nature generates the data that E.YjX D x/ D .x/ . But here, X is random, so .x/ is random and/or fixed w/ a/b.",
            "The ratios 1/2, 1/3, 1/4, 1/5 and 1/6 were tested in turn.",
            "Input/output, read/write, client/server, and/or, his/her: pairs joined by a slash.",
        ]:
            with self.subTest(line=line[-60:]):
                self.assertFalse(self._removed(line))

    def test_removes_short_path_lines_images_and_stamps(self):
        pad = " and so on" * 30
        for line in [
            "/Users/someone/Documents/papers/2020/final/draft.tex",
            "See www.itu.int/en/ITU-T/AI/Pages/201706-default.aspx for the programme.",
            "![Image](data:image/png;base64," + "iVBORw0KGgo/AAA+" * 400 + ")",
            "![](data:image/jpeg;base64,/9j/4AAQSkZJRg==)",
            "14680068, 2016, 2, Downloaded from https://onlinelibrary.wiley.com/doi/10.1111/nous.12075 by A Library" + pad,
            "from the pdf version of the entry Scientific Representation https://plato.stanford.edu/archives/win2021/" + pad,
            "© The Author(s), 2023. Published by Cambridge University Press. This is an Open Access article, distributed under the terms of the Creative Commons Attribution licence" + pad,
        ]:
            with self.subTest(line=line[:60]):
                self.assertTrue(self._removed(line))

    def test_image_with_text_on_its_line_loses_only_the_image(self):
        line = "![Plot](data:image/png;base64,AAAA/BBB==) The outliers establish the main result of the study."
        self.assertFalse(self._removed(line))
        options = CleanerOptions()
        options.remove_short_lines = False
        result = MarkdownCleaner(options=options).clean_markdown_string(line)
        self.assertNotIn("base64", result)
        self.assertIn("The outliers establish the main result of the study.", result)

    def test_removes_an_image_in_a_list_item(self):
        self.assertTrue(self._removed("- ![](data:image/png;base64,AAAA)"))

    def test_open_access_as_a_topic_is_kept(self):
        self.assertFalse(self._removed("Open access journals have transformed scholarly publishing over the past two decades."))
        self.assertTrue(self._removed("Open Access This article is licensed under a Creative Commons Attribution 4.0 International License."))
        self.assertTrue(self._removed("OpenAccess This article is licensed under a Creative Commons licence."))

    def test_keeps_an_ordinary_image_link(self):
        self.assertFalse(self._removed("![Figure 2: the pipeline](figures/pipeline.png)"))


class TestBadInlinePatterns(unittest.TestCase):
    """Tests for bad_inline_patterns - patterns removed from within lines."""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_sections = False
        options.remove_whole_lines = False
        options.remove_footnotes_in_text = False
        options.replace_within_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_removes_single_citation(self):
        text = "This finding [1] is important."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("[1]", result)
        self.assertIn("This finding", result)
        self.assertIn("is important", result)

    def test_removes_multiple_citations(self):
        text = "Studies show [1, 2, 3] that this works."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("[1, 2, 3]", result)

    def test_removes_citation_range(self):
        text = "Research [12, 15, 23] confirms this."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("[12, 15, 23]", result)

    def test_removes_see_parenthetical(self):
        text = "The method (see above) works well."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(see above)", result)

    def test_removes_see_section_reference(self):
        text = "Details (see Section 3.2) are provided."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(see Section 3.2)", result)

    def test_removes_figure_reference(self):
        text = "The results (Figure 1) show improvement."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(Figure 1)", result)

    def test_removes_table_reference(self):
        text = "Data (Table 2) summarizes findings."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(Table 2)", result)

    def test_removes_section_reference(self):
        text = "As discussed (Section 4) previously."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(Section 4)", result)

    def test_removes_chapter_reference(self):
        text = "See (Chapter 5) for details."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(Chapter 5)", result)

    def test_removes_page_reference(self):
        text = "The quote (p.123) states this."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(p.123)", result)

    def test_removes_page_reference_with_period(self):
        text = "Found on (p123) of the book."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("(p123)", result)

    def test_removes_latex_footnote(self):
        text = "Important point\\footnote{See appendix} here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("\\footnote", result)


class TestFootnoteMarkerAbbreviations(unittest.TestCase):
    """A number after an abbreviation is not a footnote marker."""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_whole_lines = False
        options.remove_within_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_keeps_numbers_after_abbreviations(self):
        for text in [
            "In Sect. 2 I discuss why the relational view matters.",
            "They are clustered in even and equal number (e.g. 4 He, 8 Be, 12 C).",
            "The estimate was low, i.e. 5 Years after the first publication it doubled.",
            "As shown in Chap. 3 The argument fails.", "See Chaps. 2 And 3 of the book.",
            "The values in Tab. 4 Are given in percent.", "Compare Figs. 2 And 3 here.",
            "This follows from Eqs. 4 And 5 above.", "As in Refs. 12 And 14 above.",
            "See Sects. 3 And 4 below.", "Listed as Nos. 12 And 13 there.",
            "I will also suggest (see n. 5 Below) that the framework fails.",
            "This is argued elsewhere (cf. 12 Above).", "Smith vs. 3 Others was heard.",
            "See Sect.2 I discuss it there.", "As in Chap.3 The argument fails.",
            "It is described in Sect. 4",
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.cleaner.clean_markdown_string(text), text)

    def test_a_number_at_the_start_of_the_next_line_is_kept(self):
        text = "We measured the effect in the first group.\n12 Samples were excluded from the second group."
        self.assertEqual(self.cleaner.clean_markdown_string(text), text)

    def test_still_removes_markers(self):
        for text, expected in [
            ("The effect was significant. 12 Further tests confirmed it.", "The effect was significant. Further tests confirmed it."),
            ("The effect was significant.12 Further tests confirmed it.", "The effect was significant. Further tests confirmed it."),
            ("An attempt is made by Ribeiro et al. 23 In this work, the authors explain.", "An attempt is made by Ribeiro et al. In this work, the authors explain."),
            ("This was the direct effect. 4 The rest follows.", "This was the direct effect. The rest follows."),
            ("They did not select. 7 Then they stopped.", "They did not select. Then they stopped."),
        ]:
            with self.subTest(text=text):
                # the marker is replaced by '. ', which can leave two spaces
                self.assertEqual(" ".join(self.cleaner.clean_markdown_string(text).split()), expected)


class TestEllipsisAtEndOfText(unittest.TestCase):
    def test_keeps_an_ellipsis_at_the_end_of_the_text(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        text = "# Title\n\nThe committee met again, and the question remains open..."
        self.assertTrue(MarkdownCleaner(options=options).clean_markdown_string(text).endswith("remains open..."))


class TestFootnotePatterns(unittest.TestCase):
    """Tests for footnote_patterns - replaced with '. '"""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_sections = False
        options.remove_whole_lines = False
        options.remove_within_lines = False
        options.replace_within_lines = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_removes_single_digit_footnote(self):
        text = "This is a sentence.1 More text follows."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn(".1 ", result)
        self.assertIn(". ", result)

    def test_removes_double_digit_footnote(self):
        text = "Important finding.23 The research shows."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn(".23", result)

    def test_removes_footnote_with_space(self):
        text = "End of sentence. 5 Next sentence begins."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn(". 5 ", result)

    def test_removes_multiple_footnotes(self):
        text = "First point.1, 2, 3 Supporting evidence."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn(".1, 2, 3", result)

    def test_removes_unicode_superscript_footnote(self):
        text = "The claim.¹²³ Evidence follows."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn(".¹²³", result)

    def test_removes_latex_textsuperscript_footnote(self):
        text = "Statement.\\textsuperscript{4} Continuation."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("\\textsuperscript{4}", result)

    def test_removes_latex_math_superscript(self):
        text = "Assertion.\\(^{5}\\) More text."
        result = self.cleaner.clean_markdown_string(text)
        self.assertNotIn("\\(^{5}\\)", result)


class TestReplacements(unittest.TestCase):
    """Tests for replacements dict - character substitutions."""

    def setUp(self):
        options = CleanerOptions()
        options.remove_short_lines = False
        options.remove_sections = False
        options.remove_whole_lines = False
        options.remove_within_lines = False
        options.remove_footnotes_in_text = False
        options.crimp_linebreaks = False
        options.remove_references_heuristically = False
        self.cleaner = MarkdownCleaner(options=options)

    def test_replaces_glyph_28_fi(self):
        text = "The GLYPH<28>rst example."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("first", result)
        self.assertNotIn("GLYPH<28>", result)

    def test_replaces_glyph_28_escaped_fi(self):
        text = "The GLYPH&lt;28&gt;rst item."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("first", result)

    def test_replaces_glyph_mixed_escaping(self):
        # A converter can escape one bracket and not the other
        for text in ("The GLYPH&lt;28>rst item.", "The GLYPH<28&gt;rst item."):
            self.assertIn("first", self.cleaner.clean_markdown_string(text))
        self.assertIn("flow", self.cleaner.clean_markdown_string("The GLYPH&lt;29>ow."))
        self.assertIn("a - b", self.cleaner.clean_markdown_string("a GLYPH<21&gt; b"))

    def test_glyph_15_keeps_its_two_values(self):
        self.assertIn("- item", self.cleaner.clean_markdown_string("GLYPH&lt;15&gt; item"))
        self.assertIn("• item", self.cleaner.clean_markdown_string("GLYPH<15> item"))

    def test_replaces_glyph_29_fl(self):
        text = "The GLYPH<29>ow of water."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("flow", result)

    def test_replaces_glyph_29_escaped_fl(self):
        text = "A GLYPH&lt;29&gt;ower blooms."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("flower", result)

    def test_replaces_unifb01_fi(self):
        text = "The /uniFB01rst test."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("first", result)

    def test_replaces_unifb02_fl(self):
        text = "Water /uniFB02ows down."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("flows", result)

    def test_replaces_unifb00_ff(self):
        text = "The e/uniFB00ect is clear."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("effect", result)

    def test_replaces_unifb03_ffi(self):
        text = "An e/uniFB03cient method."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("efficient", result)

    def test_replaces_glyph_21_dash(self):
        text = "WordGLYPH<21>break here."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("Word-break", result)

    def test_replaces_glyph_22_emdash(self):
        text = "FirstGLYPH<22>second part."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("—", result)

    def test_replaces_html_ampersand(self):
        text = "Research &amp; Development."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("Research & Development", result)

    def test_replaces_latex_item(self):
        text = "\\item First point in list."
        result = self.cleaner.clean_markdown_string(text)
        self.assertIn("- First point", result)


class TestIntegrationRegression(unittest.TestCase):
    """Integration tests with realistic document samples."""

    def setUp(self):
        self.cleaner = MarkdownCleaner()

    def test_academic_paper_cleaning(self):
        """Comprehensive test with realistic academic paper content."""
        sample = """# Machine Learning in Healthcare

## Abstract

This paper presents novel GLYPH<28>ndings in healthcare AI.1 Our research [1, 2] demonstrates
signiGLYPH<28>cant improvements (see Figure 1) in diagnostic accuracy.

Keywords: machine learning, healthcare, AI

## Introduction

The healthcare industry has seen remarkable advances.2 Previous work (Table 1) shows
promising results. Contact: researcher@university.edu

doi: 10.1234/example.healthcare.2023

## Methods

We developed an efGLYPH<28>cient algorithm for analysis. The method (Section 3.1) builds on
prior research [3, 4, 5].

Figure 1: System architecture overview.

## Results

Our GLYPH<28>ndings show 95% accuracy. The data (Figure 2) conGLYPH<28>rms our hypothesis.

Table 1: Performance metrics summary.

## Discussion

These results.3, 4 demonstrate the potential of AI in healthcare applications.

## Conclusion

We presented signiGLYPH<28>cant advances in healthcare AI diagnostics.

## Acknowledgements

We thank the reviewers for helpful comments and feedback.

## References

1. Smith, A. & Jones, B. (2020). Machine learning review. Journal of AI, 15(2), 100-150.
2. Brown, C. et al. (2021). Healthcare applications. Proceedings of ICML, pp. 500-510.

Copyright 2023 All rights reserved.
https://example.com/paper
"""

        result = self.cleaner.clean_markdown_string(sample)

        # Content should be preserved
        self.assertIn("# Machine Learning in Healthcare", result)
        self.assertIn("## Abstract", result)
        self.assertIn("## Introduction", result)
        self.assertIn("## Methods", result)
        self.assertIn("## Results", result)
        self.assertIn("## Discussion", result)
        self.assertIn("## Conclusion", result)

        # GLYPH replacements should be applied
        self.assertIn("findings", result)
        self.assertIn("significant", result)
        self.assertIn("efficient", result)
        self.assertIn("confirms", result)
        self.assertNotIn("GLYPH", result)

        # Citations should be removed
        self.assertNotIn("[1, 2]", result)
        self.assertNotIn("[3, 4, 5]", result)

        # Footnotes should be removed
        self.assertNotIn(".1 ", result)
        self.assertNotIn(".2 ", result)
        self.assertNotIn(".3, 4", result)

        # Inline references should be removed
        self.assertNotIn("(see Figure 1)", result)
        self.assertNotIn("(Table 1)", result)
        self.assertNotIn("(Section 3.1)", result)
        self.assertNotIn("(Figure 2)", result)

        # Bad lines should be removed
        self.assertNotIn("Keywords:", result)
        self.assertNotIn("researcher@university.edu", result)
        self.assertNotIn("doi:", result)
        self.assertNotIn("Figure 1:", result)
        self.assertNotIn("Table 1:", result)
        self.assertNotIn("Copyright", result)
        self.assertNotIn("https://", result)

        # Sections should be removed
        self.assertNotIn("## Acknowledgements", result)
        self.assertNotIn("thank the reviewers", result)
        self.assertNotIn("## References", result)
        self.assertNotIn("Smith, A. & Jones", result)

    def test_book_chapter_cleaning(self):
        """Test with book chapter content."""
        # Note: Avoid numbered sections like "5.1" - footnote pattern matches ".1"
        sample = """# Chapter Five: Ethics in AI

## Table of Contents

1. Introduction
2. Background

## Introduction

The ethical implications of artiGLYPH<28>cial intelligence are profound.1

First published online: January 2023

ISBN 978-0-123456-78-9

## Background

Previous research &amp; analysis (Chapter 3) established key principles.

Library of Congress Cataloging-in-Publication Data

## Author Biography

John Doe is a professor at Example University.

## Notes

1. See Smith (2020) for discussion.
"""

        result = self.cleaner.clean_markdown_string(sample)

        # Main content preserved
        self.assertIn("# Chapter Five: Ethics in AI", result)
        self.assertIn("## Introduction", result)
        self.assertIn("## Background", result)

        # Replacements applied
        self.assertIn("artificial", result)
        self.assertIn("& analysis", result)

        # Sections removed
        self.assertNotIn("## Table of Contents", result)
        self.assertNotIn("## Author Biography", result)
        self.assertNotIn("## Notes", result)

        # Bad lines removed
        self.assertNotIn("First published", result)
        self.assertNotIn("ISBN", result)
        self.assertNotIn("Library of Congress", result)

    def test_preserves_regular_content(self):
        """Ensure regular paragraphs are not incorrectly removed by pattern matching."""
        # Use cleaner with short line removal disabled to isolate pattern testing
        options = CleanerOptions()
        options.remove_short_lines = False
        cleaner = MarkdownCleaner(options=options)

        sample = """# Research Paper

## Introduction

This is a regular paragraph that should be preserved entirely. It contains normal academic writing without any special markers or citations that would trigger removal patterns.

The methodology section describes our approach in detail. We collected data from multiple sources and analyzed it using standard statistical methods.

## Results

Our analysis revealed several important findings. The primary outcome showed a statistically significant improvement in performance metrics.

## Conclusion

In conclusion, our research demonstrates the effectiveness of the proposed approach. Future work will explore additional applications.
"""

        result = cleaner.clean_markdown_string(sample)

        # All sections should be preserved
        self.assertIn("# Research Paper", result)
        self.assertIn("## Introduction", result)
        self.assertIn("## Results", result)
        self.assertIn("## Conclusion", result)

        # Content should be preserved
        self.assertIn("regular paragraph", result)
        self.assertIn("methodology section", result)
        self.assertIn("important findings", result)
        self.assertIn("Future work", result)


if __name__ == '__main__':
    unittest.main()
