import unittest
from pathlib import Path
import tempfile
import shutil
import os
from markdowncleaner.cli import main, parse_args


class TestCLI(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        # Clean up temp directory
        shutil.rmtree(self.test_dir)

    def test_parse_args_basic(self):
        # Test default arguments
        args = parse_args(['somefile.md'])
        self.assertEqual(args.input_file, Path('somefile.md'))
        self.assertIsNone(args.output)
        self.assertIsNone(args.output_dir)
        self.assertFalse(args.keep_short_lines)
        self.assertEqual(args.min_line_length, 70)

    def test_parse_args_all_options(self):
        # Test with all options
        args = parse_args([
            'somefile.md',
            '--output', 'outfile.md',
            '--output-dir', 'outdir',
            '--config', 'custom_config.yaml',
            '--keep-short-lines',
            '--min-line-length', '50',
            '--keep-bad-lines',
            '--keep-sections',
            '--keep-duplicate-headlines',
            '--keep-footnotes',
            '--no-replacements',
            '--keep-inline-patterns',
            '--keep-empty-lines',
            '--no-crimping',
        ])

        self.assertEqual(args.input_file, Path('somefile.md'))
        self.assertEqual(args.output, Path('outfile.md'))
        self.assertEqual(args.output_dir, Path('outdir'))
        self.assertEqual(args.config, Path('custom_config.yaml'))
        self.assertTrue(args.keep_short_lines)
        self.assertEqual(args.min_line_length, 50)
        self.assertTrue(args.keep_bad_lines)
        self.assertTrue(args.keep_sections)
        self.assertTrue(args.keep_duplicate_headlines)
        self.assertTrue(args.keep_footnotes)
        self.assertTrue(args.no_replacements)
        self.assertTrue(args.keep_inline_patterns)
        self.assertTrue(args.keep_empty_lines)
        self.assertTrue(args.no_crimping)

    def test_main_success(self):
        # Create a test markdown file
        test_file = self.test_dir / "test.md"
        test_content = "# Test Document\nThis is a test.\n\n# References\n1. Test reference."

        with open(test_file, 'w') as f:
            f.write(test_content)

        # Run the CLI command
        output_dir = self.test_dir / "output"
        output_dir.mkdir()

        exit_code = main([str(test_file), '--output-dir', str(output_dir)])

        # Check exit code
        self.assertEqual(exit_code, 0)

        # Verify output exists
        output_files = list(output_dir.glob('*.md'))
        self.assertEqual(len(output_files), 1)

        # Verify content was cleaned (actual cleaning logic is tested elsewhere)
        self.assertTrue(os.path.getsize(output_files[0]) > 0)

    ORIGINAL = "# Title\n\n" + "A sentence that is long enough to be kept by the cleaner, with words to spare. " * 2 + "\n\n## Acknowledgements\n\nThanks to all.\n"

    def _input(self):
        f = self.test_dir / "paper.md"
        f.write_text(self.ORIGINAL, encoding="utf-8")
        return f

    def test_main_refuses_to_overwrite_the_input_with_output(self):
        f = self._input()
        self.assertEqual(main([str(f), "-o", str(f)]), 1)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)

    def test_main_refuses_to_overwrite_the_input_with_output_dir(self):
        f = self._input()
        self.assertEqual(main([str(f), "--output-dir", str(self.test_dir)]), 1)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)

    def test_main_refuses_a_relative_path_to_the_input(self):
        f = self._input()
        (self.test_dir / "sub").mkdir()
        self.assertEqual(main([str(f), "-o", str(self.test_dir / "sub" / ".." / "paper.md")]), 1)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)

    def test_main_refuses_a_symlink_to_the_input(self):
        f = self._input()
        link = self.test_dir / "link.md"
        os.symlink(f, link)
        self.assertEqual(main([str(f), "-o", str(link)]), 1)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)

    def test_main_refuses_a_hard_link_to_the_input(self):
        f = self._input()
        link = self.test_dir / "hard.md"
        os.link(f, link)
        self.assertEqual(main([str(f), "-o", str(link)]), 1)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)

    def test_main_overwrites_the_input_with_the_flag(self):
        f = self._input()
        self.assertEqual(main([str(f), "-o", str(f), "--overwrite"]), 0)
        cleaned = f.read_text(encoding="utf-8")
        self.assertNotIn("Acknowledgements", cleaned)
        self.assertIn("A sentence that is long enough", cleaned)

    def test_library_refuses_to_overwrite_unless_asked(self):
        from markdowncleaner import MarkdownCleaner
        f = self._input()
        cleaner = MarkdownCleaner()
        with self.assertRaises(ValueError):
            cleaner.clean_markdown_file(f, output_path=self.test_dir)
        with self.assertRaises(ValueError):
            cleaner.clean_markdown_file(f, output_file=f)
        self.assertEqual(f.read_text(encoding="utf-8"), self.ORIGINAL)
        self.assertEqual(cleaner.clean_markdown_file(f, output_file=f, overwrite=True), f)
        self.assertNotIn("Acknowledgements", f.read_text(encoding="utf-8"))

    def test_another_existing_output_file_is_still_replaced(self):
        f = self._input()
        out = self.test_dir / "out.md"
        out.write_text("old", encoding="utf-8")
        self.assertEqual(main([str(f), "-o", str(out)]), 0)
        self.assertNotEqual(out.read_text(encoding="utf-8"), "old")

    def test_main_error_nonexistent_file(self):
        # Test with nonexistent file
        exit_code = main(['nonexistent_file.md'])
        self.assertEqual(exit_code, 1)


if __name__ == '__main__':
    unittest.main()
