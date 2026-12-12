"""Source fidelity regressions for the offline public-edition reader."""

import unittest

from test_web_issue import DATE, ENTRY, INDEX, ISSUE, PROFILE, SUBJECT, page, reader


class ExtractionTests(unittest.TestCase):
    def read(self, content):
        body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>{content}</article>'
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        return list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))

    def test_excessive_depth_holds_before_emitting_records(self):
        content = ('<p>Lead paragraph.</p>' + '<span>' * 300 + 'Deep text.'
                   + '</span>' * 300 + '<p>Final caveat.</p>')
        with self.assertRaisesRegex(reader.Hold, 'damaged HTML'):
            self.read(content)

    def test_bounded_nesting_keeps_final_caveat(self):
        rows = self.read('<span>' * 20 + 'Deep text.' + '</span>' * 20
                         + '<p>Final caveat.</p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertIn('Deep text.', text)
        self.assertIn('Final caveat.', text)
        self.assertEqual(rows[-1]['characters'], len(text))
