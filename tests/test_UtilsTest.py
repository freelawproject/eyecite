import re
from textwrap import dedent
from unittest import TestCase

from eyecite import clean_text, get_citations
from eyecite.utils import dump_citations


class UtilsTest(TestCase):
    def test_clean_text(self):
        test_pairs = (
            (["inline_whitespace"], "  word \t \n  word  ", " word \n word "),
            (["all_whitespace"], "  word \t \n  word  ", " word word "),
            (["underscores"], "__word__word_", "wordword_"),
            (["html"], " <style>ignore</style> <i> word </i> ", " word "),
            (
                ["html", "underscores", "inline_whitespace"],
                " <style>ignore</style> __ <i> word  word </i>",
                " word word ",
            ),
            (
                ["html", "inline_whitespace"],
                '<p>The board relied on <a class="citation">Conn. Gen. Stat. § 10</a>-236b(f), '
                'and see <a class="citation">410 U.S. 113</a>, 115 (1973).</p>',
                "The board relied on Conn. Gen. Stat. § 10-236b(f), and see 410 U.S. 113, 115 (1973).",
            ),
            (
                ["html", "inline_whitespace"],
                "<em>Id</em>. at 263",
                "Id. at 263",
            ),
            (
                ["html", "inline_whitespace"],
                "104 <i>L.Ed.</i>2d 487",
                "104 L.Ed.2d 487",
            ),
            (
                ["html", "inline_whitespace"],
                "In <em>Twombly, supra</em>, at 553-554",
                "In Twombly, supra, at 553-554",
            ),
            (
                ["html", "inline_whitespace"],
                "can<page-number>*642</page-number>not",
                "cannot",
            ),
            (
                ["html", "inline_whitespace"],
                "<em>Jin Fuey Moy</em><em>v. United States,</em>",
                "Jin Fuey Moy v. United States,",
            ),
            (
                ["html", "inline_whitespace"],
                "17<i>C.F.R.</i>",
                "17 C.F.R.",
            ),
            (
                ["html", "inline_whitespace"],
                "<p>First</p><p>Second</p>",
                "First Second",
            ),
            (
                ["html", "inline_whitespace"],
                'foo<sup>1</sup>bar <a class="footnotemark">2</a>baz '
                '<footnotemark>3</footnotemark>qux <a class="page-label">*4</a>end',
                "foo 1 bar 2 baz 3 qux *4 end",
            ),
            (
                ["html", "inline_whitespace"],
                '<a class="citation">410 U.S. 113</a><a id="p113"></a>, 115',
                "410 U.S. 113, 115",
            ),
        )
        for steps, text, expected in test_pairs:
            print("Testing clean_text for " + text.replace("\n", " "), end=" ")
            result = clean_text(text, steps)
            self.assertEqual(
                result,
                expected,
            )
            print("✓")

    def test_clean_text_invalid(self):
        with self.assertRaises(ValueError):
            clean_text("foo", ["invalid"])

    def test_dump_citations(self):
        text = "blah. Foo v. Bar, 1 U.S. 2, 3-4 (1999). blah"
        cites = get_citations(text)
        dumped_text = dump_citations(cites, text)
        dumped_text = re.sub(r"\x1B.*?m", "", dumped_text)  # strip colors
        expected = dedent(
            """
        FullCaseCitation: blah. Foo v. Bar, 1 U.S. 2, 3-4 (1999). blah
          * groups
            * volume='1'
            * reporter='U.S.'
            * page='2'
          * metadata
            * pin_cite='3-4'
            * pin_cite_span_end=31
            * year='1999'
            * court='scotus'
            * plaintiff='Foo'
            * defendant='Bar'
          * year=1999
        """
        )
        self.assertEqual(dumped_text.strip(), expected.strip())
