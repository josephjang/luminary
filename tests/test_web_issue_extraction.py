"""Source fidelity regressions for the offline public-edition reader."""

import codecs
import hashlib
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import tracemalloc
import unittest
from unittest.mock import Mock, patch

from test_web_issue import DATE, ENTRY, INDEX, ISSUE, PROFILE, SUBJECT, page, reader


class ExtractionTests(unittest.TestCase):
    def test_large_article_avoids_word_list_allocations(self):
        content = 'sample ' * 200000
        raw = page(ISSUE, f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                   f'<article>{content}</article>')
        tree = reader.document(ISSUE, lambda url: raw)
        tracemalloc.start()
        try:
            text, links, media = reader.article(tree, 'Tiny chips', DATE, ISSUE)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(text, content)
        self.assertLess(peak, len(content) * 4, 'article emptiness check allocated a word list')

    def test_empty_and_unicode_whitespace_articles_hold(self):
        for content in ('', ' \t\n', '\u2003\u00a0\u202f'):
            with self.subTest(content=content), self.assertRaisesRegex(
                    reader.Hold, 'empty or damaged article'):
                self.read(content)
        self.assertIn('Evidence', ''.join(row.get('text', '') for row in
                                         self.read(' \u2003Evidence\u00a0 ')))

    def test_batch_shares_one_index_and_matches_single_results(self):
        entries, pages, requests = [], {}, []
        for number in range(20):
            title = f'Issue {number}'
            url = ISSUE.replace('seven', str(number))
            entries.append(ENTRY.replace('Tiny chips', title).replace('seven', str(number)))
            pages[url] = page(url, f'<h1>{title}</h1><time datetime="{DATE}"></time>'
                              f'<article>Evidence {number}.</article>')
            requests.append({'subject': '[Brief] ' + title, 'received': DATE})
        pages[INDEX] = page(INDEX, ''.join(entries))
        with patch.object(reader, 'document', wraps=reader.document) as document:
            rows = list(reader.read_batch(PROFILE, requests, pages.__getitem__))
        self.assertEqual(sum(call.args[0] == INDEX for call in document.call_args_list), 1)
        self.assertEqual(rows[-1], {'batch_end': 20})
        for ordinal, request in enumerate(requests):
            records = [row['record'] for row in rows if row.get('request') == ordinal]
            self.assertEqual(records, list(reader.read_issue(PROFILE, **request,
                                                            fetch=pages.__getitem__)))

    def test_batch_isolates_holds_and_does_not_cache_between_runs(self):
        requests = [{'subject': SUBJECT, 'received': DATE},
                    {'subject': '[Brief] Missing', 'received': DATE},
                    {'subject': SUBJECT, 'received': '2026-02-10T13:59:59Z'},
                    {'subject': SUBJECT},
                    {'subject': SUBJECT, 'received': DATE}]
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE,
                 f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>Complete.</article>')}
        fetch = Mock(side_effect=pages.__getitem__)
        for run in range(2):
            rows = list(reader.read_batch(PROFILE, requests, fetch))
            self.assertEqual([row['request'] for row in rows if 'hold' in row], [1, 2, 3])
            self.assertEqual([row['request'] for row in rows if 'end' in row.get('record', {})],
                             [0, 4])
            self.assertEqual(rows[-1], {'batch_end': 5})
        self.assertEqual([call.args[0] for call in fetch.call_args_list].count(INDEX), 2)

    def test_batch_failed_index_and_empty_batch(self):
        requests = [{'subject': SUBJECT, 'received': DATE}] * 3
        fetch = Mock(side_effect=reader.Hold('damaged HTML'))
        rows = list(reader.read_batch(PROFILE, requests, fetch))
        self.assertEqual(rows, [{'request': i, 'hold': 'damaged HTML'} for i in range(3)]
                         + [{'batch_end': 3}])
        fetch.assert_called_once_with(INDEX)
        fetch.reset_mock()
        self.assertEqual(list(reader.read_batch(PROFILE, [], fetch)), [{'batch_end': 0}])
        fetch.assert_not_called()

    def test_invalid_batch_never_contacts_publisher(self):
        requests = [{'subject': '[Other] Tiny chips', 'received': DATE},
                    {'subject': SUBJECT, 'received': '2026-01-01'},
                    {'subject': '[Brief]  ', 'received': DATE}, {}]
        fetch = Mock(side_effect=AssertionError("unexpected network request"))
        rows = list(reader.read_batch(PROFILE, requests, fetch))
        self.assertEqual([r['request'] for r in rows if 'hold' in r], list(range(4)))
        fetch.assert_not_called()

    def test_batch_article_failure_has_no_partial_records(self):
        other = ISSUE.replace('seven', 'eight')
        pages = {INDEX: page(INDEX, ENTRY + ENTRY.replace('Tiny chips', 'Good').replace('seven', 'eight')),
                 ISSUE: page(ISSUE, '<article>Damaged identity.</article>'),
                 other: page(other, f'<h1>Good</h1><time datetime="{DATE}"></time>'
                             '<article>Complete.</article>')}
        rows = list(reader.read_batch(PROFILE, [{'subject': SUBJECT, 'received': DATE},
                         {'subject': '[Brief] Good', 'received': DATE}], pages.__getitem__))
        self.assertEqual([row for row in rows if row.get('request') == 0],
                         [{'request': 0, 'hold': 'ambiguous title'}])
        self.assertEqual(rows[-2]['record']['end'], other)
        self.assertEqual(rows[-1], {'batch_end': 2})

    def test_batch_cli_writes_complete_output_without_overwriting(self):
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE,
                 f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>Complete.</article>')}
        previous = Path.cwd()
        with TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path('profile.md').write_text(PROFILE)
                Path('requests.json').write_text(json.dumps([
                    {'subject': SUBJECT, 'received': DATE},
                    {'subject': '[Brief] Missing', 'received': DATE}]))
                with patch.object(reader.subprocess, 'run', side_effect=lambda args, **kw:
                                  Mock(stdout=pages[args[-1]] + b'\n200 text/html')), \
                        redirect_stdout(io.StringIO()) as stdout:
                    reader.main(['--batch', 'profile.md'])
                self.assertEqual(stdout.getvalue(), 'read: batch.jsonl\n')
                original = Path('batch.jsonl').read_text()
                rows = [json.loads(line) for line in original.splitlines()]
                self.assertEqual(rows[-1], {'batch_end': 2})
                self.assertEqual(rows[-2], {'request': 1, 'hold': 'missing or ambiguous edition'})
                self.assertEqual(rows[-3]['record']['end'], ISSUE)
                with self.assertRaises(SystemExit):
                    reader.main(['--batch', 'profile.md'])
                self.assertEqual(Path('batch.jsonl').read_text(), original)
            finally:
                os.chdir(previous)

    def test_encoding_precedence_and_fallback(self):
        body = (f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                '<article>Price: £5</article>')
        raw = page(ISSUE, body)
        for source in (
                raw,
                raw.decode().replace('<head>', '<head><meta charset="windows-1252">')
                .encode('windows-1252'),
                raw.decode().replace('<head>', '<head><meta http-equiv="Content-Type" '
                                    'content="text/html; charset=windows-1252">')
                .encode('windows-1252'),
                reader.Download(codecs.BOM_UTF8 + raw, 'windows-1252'),
                reader.Download(raw.decode().encode('utf-16'), 'windows-1252')):
            with self.subTest(source=source):
                tree = reader.document(ISSUE, lambda url: source)
                self.assertIn('Price: £5', tree.text_content())

    def test_unsupported_and_damaged_decoding_hold(self):
        raw = page(ISSUE, '<article>Price: £5</article>')
        for source in (reader.Download(raw, 'not-an-encoding'),
                       reader.Download(raw, 'unicode-escape'),
                       raw.decode().encode('windows-1252'),
                       reader.Download(raw.replace(b'Price', b'\x81Price'), 'windows-1252'),
                       raw.replace(b'Price', '\ufffdPrice'.encode()),
                       raw.replace(b'<head>', b'<head><meta charset="unknown">')):
            with self.subTest(source=source), self.assertRaises(reader.Hold):
                reader.document(ISSUE, lambda url: source)

    def test_http_charset_preserves_currency(self):
        body = (f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                '<article>Price: £5</article>')
        for meta in ('', '<meta charset="windows-1252">', '<meta charset="utf-8">'):
            pages = {INDEX: page(INDEX, ENTRY),
                     ISSUE: page(ISSUE, body).decode().replace('<head>', '<head>' + meta)
                     .encode('windows-1252')}
            with self.subTest(meta=meta), patch.object(reader.subprocess, 'run',
                    side_effect=lambda args, **kw: Mock(stdout=pages[args[-1]]
                                                       + b'\n200 text/html; charset="windows-1252"')):
                rows = list(reader.read_issue(PROFILE, SUBJECT, DATE, reader.download))
                self.assertIn('Price: £5', ''.join(row.get('text', '') for row in rows))
                self.assertEqual(rows[-1]['end'], ISSUE)

    def test_absolute_same_origin_edition_matches_relative_link(self):
        body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>Complete.</article>'
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        expected = list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))
        pages[INDEX] = page(INDEX, ENTRY.replace('/p/edition-seven/', ISSUE))
        calls = []

        def fetch(url):
            calls.append(url)
            return pages[url]

        self.assertEqual(list(reader.read_issue(PROFILE, SUBJECT, DATE, fetch)), expected)
        self.assertEqual(calls, [INDEX, ISSUE])

    def test_absolute_edition_targets_keep_narrow_fetch_boundary(self):
        for target in ('https://other.example/p/edition-seven/',
                       'http://journal.example/p/edition-seven/',
                       'https://user@journal.example/p/edition-seven/',
                       'https://journal.example:443/p/edition-seven/',
                       'https://journal.example:8443/p/edition-seven/',
                       ISSUE + '?token=x', ISSUE + '?', ISSUE + '#part', ISSUE + '#',
                       'https://journal.example/p/edition-%37/',
                       'https://journal.example/p/edition-a/b',
                       'https://journal.example/p/edition-../evil',
                       'https://journal.example/p/edition-seven/\t',
                       '//journal.example/p/edition-seven/', '/p/edition-seven/?',
                       '/p/edition-seven/#', 'p/edition-seven/'):
            with self.subTest(target=target):
                calls = []

                def fetch(url):
                    calls.append(url)
                    self.assertEqual(url, INDEX)
                    return page(INDEX, ENTRY.replace('/p/edition-seven/', target))

                with self.assertRaisesRegex(reader.Hold, 'unapproved issue path'):
                    list(reader.read_issue(PROFILE, SUBJECT, DATE, fetch))
                self.assertEqual(calls, [INDEX])

    def test_article_identity_fields_support_inside_and_mixed_placement(self):
        heading = '<h1>Tiny chips</h1>'
        timestamp = f'<time datetime="{DATE}"></time>'
        for outside, inside in (('', heading + timestamp), (heading, timestamp),
                                (timestamp, heading)):
            with self.subTest(outside=outside):
                body = outside + '<article>' + inside + '<p>Complete edition.</p></article>'
                pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
                rows = list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))
                self.assertEqual(rows[0]['title'], 'Tiny chips')
                self.assertEqual(rows[0]['published'], DATE)
                self.assertIn('Complete edition.', ''.join(row.get('text', '') for row in rows))

    def test_ambiguous_or_conflicting_identity_still_holds(self):
        heading = '<h1>Tiny chips</h1>'
        timestamp = f'<time datetime="{DATE}"></time>'
        for outside, inside in (
                ('', heading * 2 + timestamp), ('', heading + timestamp * 2),
                ('', '<h1>Wrong title</h1>' + timestamp),
                ('', heading + timestamp.replace('14:00', '15:00')),
                (heading * 2, heading + timestamp),
                (timestamp * 2, heading + timestamp),
                ('<h1>Wrong outer title</h1>', heading + timestamp),
                (timestamp.replace('14:00', '15:00'), heading + timestamp)):
            with self.subTest(outside=outside, inside=inside):
                body = outside + '<article>' + inside + '<p>Complete edition.</p></article>'
                pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
                with self.assertRaises(reader.Hold):
                    list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))

    def test_hidden_index_identity_stops_before_article_fetch(self):
        for entry in (ENTRY.replace('<time ', '<time hidden '),
                      ENTRY.replace('<a ', '<a style="display:none" '),
                      ENTRY.replace('Tiny chips', 'Tiny <span hidden>chips</span>'),
                      '<template>' + ENTRY + '</template>'):
            fetch = Mock(return_value=page(INDEX, entry))
            with self.subTest(entry=entry), self.assertRaises(reader.Hold):
                list(reader.read_issue(PROFILE, SUBJECT, DATE, fetch))
            fetch.assert_called_once_with(INDEX)

    def test_nonvisible_metadata_cannot_identify_another_issue(self):
        heading = '<h1>Tiny chips</h1>'
        timestamp = f'<time datetime="{DATE}"></time>'
        for metadata in ('<h1 hidden>Tiny chips</h1>' + timestamp,
                         heading + f'<time hidden datetime="{DATE}"></time>',
                         '<template>' + heading + timestamp + '</template>',
                         '<h1>Tiny <span hidden>chips</span></h1>' + timestamp):
            body = '<article>' + metadata + '<h2>Large bricks</h2><p>Other issue.</p></article>'
            pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
            with self.subTest(metadata=metadata), self.assertRaises(reader.Hold):
                next(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))

    def test_relative_references_keep_destinations_labels_and_offsets(self):
        targets = [('/resources/chips', 'https://journal.example/resources/chips'),
                   ('paper', ISSUE + 'paper'),
                   ('../paper', 'https://journal.example/p/paper'),
                   ('#details', ISSUE + '#details'),
                   ('//paper.example/spec', 'https://paper.example/spec')]
        content = ''.join(f'<p>Read <a href="{href}">Paper</a>.</p>'
                          for href, _ in targets)
        body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>{content}</article>'
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        calls = []

        def fetch(url):
            calls.append(url)
            return pages[url]

        rows = list(reader.read_issue(PROFILE, SUBJECT, DATE, fetch))
        text = ''.join(row.get('text', '') for row in rows)
        links = [row['reference'] for row in rows if 'reference' in row]
        self.assertEqual([link['url'] for link in links], [url for _, url in targets])
        self.assertEqual([link['offset'] for link in links], [5 + 12 * i for i in range(5)])
        self.assertTrue(all(text[link['offset']:][:5] == link['label'] == 'Paper'
                            for link in links))
        self.assertEqual(rows[-1]['references'], 5)
        self.assertEqual(calls, [INDEX, ISSUE])

    def test_unsafe_references_are_not_emitted(self):
        for href in ('http://paper.example/', 'javascript:alert(1)',
                     'https://user:secret@paper.example/', 'https://paper.example:8443/',
                     'https://localhost/', 'https://host.local/', 'https://127.0.0.1/',
                     'https://[::1]/', 'https://paper.example/?token=secret',
                     '/paper?token=secret', 'https://paper.example/has space',
                     'https://paper.example/%zz', 'https://paper.example/\\bad'):
            with self.subTest(href=href):
                rows = self.read(f'<p>Read <a href="{href}">Paper</a>.</p>')
                self.assertEqual(rows[-1]['references'], 0)
                self.assertEqual(rows[0]['withheld_references'], 1)
                self.assertIn({'withheld_reference': {'offset': 5}}, rows)
                self.assertNotIn(href, str(rows))
                self.assertIn('Paper', ''.join(row.get('text', '') for row in rows))

    def test_conflicting_reference_base_holds(self):
        body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>Read me.</article>'
        for base in ('https://other.example/', '/elsewhere/', ISSUE):
            raw = page(ISSUE, body).replace(b'<head>', f'<head><base href="{base}">'.encode())
            pages = {INDEX: page(INDEX, ENTRY), ISSUE: raw}
            with self.subTest(base=base):
                if base == ISSUE:
                    self.assertEqual(list(reader.read_issue(PROFILE, SUBJECT, DATE,
                                                           pages.__getitem__))[-1]['end'], ISSUE)
                else:
                    with self.assertRaisesRegex(reader.Hold, 'conflicting base URL'):
                        list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))

    def test_documented_profile_starts_with_reader_heading(self):
        guide = Path('skills/email/web-issue.md').read_text()
        note = guide.split('~~~markdown\n', 1)[1].split('~~~', 1)[0]
        self.assertTrue(note.startswith('## Reader\n'))
        settings, prompt = reader.profile(note)
        self.assertEqual(settings['index'], 'https://publisher.example/issues/')
        self.assertIn('{content}', prompt)
        self.assertEqual(reader.profile(PROFILE)[0]['index'], INDEX)

    def test_profile_heading_boundaries_and_prompt_validation(self):
        note = PROFILE[PROFILE.index('## Reader'):]
        for bad in (note + '\n## Reader\n', note + '\n## Prompt\n',
                    note.replace('## Reader', '### Reader'),
                    note.replace('## Prompt', '## Prompt extra'),
                    note.replace('{content}', ''), note + '{content}'):
            with self.subTest(note=bad), self.assertRaises(reader.Hold):
                reader.profile(bad)

    def read(self, content, received=DATE):
        body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time><article>{content}</article>'
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        return list(reader.read_issue(PROFILE, SUBJECT, received, pages.__getitem__))

    def test_delivery_window_includes_publication_and_48_hours(self):
        for received in (DATE, '2026-02-10T23:00:00+09:00',
                         '2026-02-12T14:00:00Z', '2026-02-12T06:00:00-08:00'):
            with self.subTest(received=received):
                rows = self.read('<p>Correct edition.</p>', received=received)
                self.assertEqual(rows[0]['published'], DATE)
                self.assertEqual(rows[-1]['end'], ISSUE)

    def test_future_publication_holds_before_fetching_issue(self):
        for received in ('2026-02-09T14:00:00Z', '2026-02-10T13:59:59.999999Z',
                         '2026-02-10T22:59:59+09:00'):
            with self.subTest(received=received):
                calls = []

                def fetch(url):
                    calls.append(url)
                    if url == INDEX:
                        return page(INDEX, ENTRY)
                    body = (f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                            '<article><p>Future edition.</p></article>')
                    return page(ISSUE, body)

                stream = reader.read_issue(PROFILE, SUBJECT, received, fetch)
                with self.assertRaisesRegex(reader.Hold, 'delivery mismatch'):
                    next(stream)
                self.assertEqual(calls, [INDEX])

    def test_delivery_older_than_48_hours_holds(self):
        for received in ('2026-02-12T14:00:00.000001Z', '2026-02-13T14:00:00Z'):
            with self.subTest(received=received), self.assertRaisesRegex(
                    reader.Hold, 'delivery mismatch'):
                self.read('<p>Old edition.</p>', received=received)

    def test_complete_trailing_comments_preserve_issue(self):
        body = (f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                '<article><p>Complete édition.\nFinal caveat.</p></article>')
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        expected = list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))
        for suffix in (b'<!-- generated successfully -->',
                       b' \n<!-- first -->\n<!-- </html> --> \t\r\n', b'<!---->'):
            with self.subTest(suffix=suffix):
                pages = {INDEX: page(INDEX, ENTRY) + suffix,
                         ISSUE: page(ISSUE, body) + suffix}
                rows = list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))
                self.assertEqual(rows, expected)

    def test_incomplete_comments_and_embedded_closing_tags_hold(self):
        complete = page(ISSUE, '<article>Complete edition.</article>')
        for raw in (complete + b'<!-- unfinished',
                    complete + b'<!-- unfinished </html>',
                    complete[:-7] + b'<!-- </html> -->',
                    complete[:-7] + b'<script>"</html>"',
                    complete[:-7] + b'<div title="</html>',
                    complete + b'<!-- valid --> garbage -->',
                    complete + b'<!-- valid -->visible text',
                    complete.replace(b'</article>', b'<!-- </article> -->')):
            with self.subTest(raw=raw), self.assertRaisesRegex(reader.Hold, 'incomplete HTML'):
                reader.document(ISSUE, lambda url: raw)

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

    def test_superscripts_preserve_exponents_and_footnotes(self):
        rows = self.read('<p>Capacity: 10<sup>6</sup> tokens.</p>'
                         '<p>Result<sup><a href="https://notes.example/">1</a></sup>'
                         ' is provisional. x<sup><em>n</em> + 1</sup>.</p>'
                         '<p><a href="https://paper.example/">Paper</a></p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertEqual(text, 'Capacity: 10[superscript]6[/superscript] tokens.\n'
                         'Result[superscript]1[/superscript] is provisional. '
                         'x[superscript]n + 1[/superscript].\nPaper\n')
        links = [row['reference'] for row in rows if 'reference' in row]
        self.assertEqual([link['offset'] for link in links],
                         [text.index('1[/superscript]'), text.index('Paper')])
        self.assertEqual(rows[-1]['characters'], len(text))
        self.assertEqual(rows[0]['text_sha256'], hashlib.sha256(text.encode()).hexdigest())

    def test_empty_and_nested_superscripts_retain_boundaries(self):
        rows = self.read('<p>A<sup></sup>B<sup>x<sup>2</sup>y</sup>C</p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertEqual(text, 'A[superscript][/superscript]B[superscript]'
                         'x[superscript]2[/superscript]y[/superscript]C\n')

    def test_all_headings_separate_numerical_claims(self):
        for level in range(1, 7):
            with self.subTest(level=level):
                rows = self.read(f'<h{level}>Revenue: $1</h{level}>'
                                 '<p>2 customers participated.</p>')
                text = ''.join(row.get('text', '') for row in rows)
                self.assertEqual(text, 'Revenue: $1\n2 customers participated.\n')

    def test_nested_blocks_preserve_inline_text_and_reference_offsets(self):
        rows = self.read('Revenue: $1<div>2 customers<p>3 trials</p>4 sites</div>'
                         '<p>micro<strong>chips</strong>: '
                         '<a href="https://first.example/">Paper</a></p>'
                         '<section><h6><a href="https://second.example/">Paper</a>'
                         '</h6>Final caveat.</section>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertEqual(text, 'Revenue: $1\n2 customers\n3 trials\n4 sites\n'
                         'microchips: Paper\nPaper\nFinal caveat.\n')
        links = [row['reference'] for row in rows if 'reference' in row]
        self.assertEqual([link['offset'] for link in links],
                         [text.index('Paper'), text.rindex('Paper')])
        self.assertEqual([link['url'] for link in links],
                         ['https://first.example/', 'https://second.example/'])

    def test_form_keeps_access_warning_without_input_values(self):
        rows = self.read('<p>New processors improve battery life.</p>'
                         '<form action="https://subscribe.example/">'
                         '<p>Subscribe to read the complete article</p>'
                         '<label>Email<input value="private@example.test"></label>'
                         '<textarea>private draft</textarea><script>execute()</script>'
                         '<button>Subscribe</button></form><p>After form.</p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertIn('Subscribe to read the complete article', text)
        self.assertLess(text.index('battery life.'), text.index('Subscribe to read'))
        self.assertLess(text.index('Subscribe to read'), text.index('After form.'))
        for excluded in ('private@example.test', 'private draft', 'execute()'):
            self.assertNotIn(excluded, text)

    def test_hidden_form_content_stays_excluded(self):
        rows = self.read('<form><p>Visible warning.</p>'
                         '<p hidden>hidden warning</p>'
                         '<div aria-hidden="true">aria warning</div>'
                         '<span style="DISPLAY: none !important">display warning</span>'
                         '<span style="visibility: hidden">invisible warning</span>'
                         '</form><p>Visible ending.</p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertIn('Visible warning.', text)
        self.assertIn('Visible ending.', text)
        self.assertIn('aria warning', text)
        for excluded in ('hidden warning', 'display warning', 'invisible warning'):
            self.assertNotIn(excluded, text)

    def test_hidden_negation_media_and_references_leave_visible_tails(self):
        for attribute in ('hidden', 'hidden="false"', 'hidden="until-found"'):
            with self.subTest(attribute=attribute):
                rows = self.read(f'<p>This release is <span {attribute}>not '
                                 '<span hidden>nested</span></span>available.</p>'
                                 f'<div {attribute}>Subscribe to read this article.'
                                 '<img alt="Hidden caveat"><a href="https://hidden.example/">'
                                 'Hidden reference</a></div>'
                                 '<p><a href="https://visible.example/">Visible</a></p>')
                text = ''.join(row.get('text', '') for row in rows)
                self.assertEqual(text, 'This release is available.\nVisible\n')
                self.assertEqual(rows[0]['omitted_media'], 0)
                self.assertFalse(any('media' in row for row in rows))
                links = [row['reference'] for row in rows if 'reference' in row]
                self.assertEqual(links, [{'offset': text.index('Visible'), 'label': 'Visible',
                                         'url': 'https://visible.example/'}])

    def test_hidden_article_or_ancestor_holds_before_emitting(self):
        for tag in ('article', 'main', 'body', 'html'):
            with self.subTest(tag=tag):
                body = f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                raw = page(ISSUE, body + '<article><p>Visible?</p></article>')
                raw = raw.replace(f'<{tag}>'.encode(), f'<{tag} hidden>'.encode())
                pages = {INDEX: page(INDEX, ENTRY), ISSUE: raw}
                stream = reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__)
                with self.assertRaisesRegex(reader.Hold, 'hidden article'):
                    next(stream)

    def test_accessibility_hiding_does_not_remove_visible_article(self):
        body = (f'<h1>Tiny chips</h1><time datetime="{DATE}"></time>'
                '<article aria-hidden="true"><p>This release is '
                '<span aria-hidden="true">not </span>available.</p>'
                '<img aria-hidden="true" alt="Visible chart"></article>')
        pages = {INDEX: page(INDEX, ENTRY), ISSUE: page(ISSUE, body)}
        rows = list(reader.read_issue(PROFILE, SUBJECT, DATE, pages.__getitem__))
        text = ''.join(row.get('text', '') for row in rows)
        self.assertIn('This release is not available.', text)
        self.assertIn('[img alt: Visible chart]', text)
        self.assertEqual(rows[0]['omitted_media'], 1)

    def test_image_qualification_is_labeled_and_located(self):
        rows = self.read('<h2>Promising result</h2>'
                         '<img alt="Only one participant; no control group.">'
                         '<p>Final caveat.</p>')
        text = ''.join(row.get('text', '') for row in rows)
        self.assertIn('[img alt: Only one participant; no control group.]', text)
        media = [row['media'] for row in rows if 'media' in row]
        self.assertEqual(media, [{'offset': text.index('[img alt:'), 'element': 'img',
                                 'descriptions': [{'kind': 'alt', 'text':
                                                  'Only one participant; no control group.'}],
                                 'coverage': 'unknown'}])
        self.assertEqual(rows[0]['omitted_media'], len(media))
        self.assertLess(media[0]['offset'], text.index('Final caveat.'))

    def test_media_inventory_includes_svg_embed_and_unknown_descriptions(self):
        rows = self.read('<p>Lead.</p><svg><title>Trial chart</title>'
                         '<desc>One participant</desc></svg><embed src="/chart">'
                         '<img alt=""><video title="Trial footage">Fallback warning</video>'
                         '<audio></audio><iframe></iframe><object></object>'
                         '<p><a href="https://paper.example/">Paper</a> Final caveat.</p>')
        text = ''.join(row.get('text', '') for row in rows)
        media = [row['media'] for row in rows if 'media' in row]
        self.assertEqual([item['element'] for item in media],
                         ['svg', 'embed', 'img', 'video', 'audio', 'iframe', 'object'])
        self.assertEqual(rows[0]['omitted_media'], 7)
        self.assertTrue(all(item['coverage'] == 'unknown' for item in media))
        self.assertEqual(media[1]['descriptions'], [])
        self.assertEqual(media[2]['descriptions'], [])
        self.assertIn('[svg title: Trial chart]', text)
        self.assertIn('[svg desc: One participant]', text)
        self.assertIn('[video fallback: Fallback warning]', text)
        self.assertEqual([item['offset'] for item in media],
                         sorted(item['offset'] for item in media))
        reference = next(row['reference'] for row in rows if 'reference' in row)
        self.assertEqual(reference['offset'], text.index('Paper'))
        self.assertEqual(rows[-1]['characters'], len(text))
