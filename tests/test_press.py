"""Full issue imports, previews and republishing use only synthetic inputs."""
from copy import deepcopy
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from zipfile import ZipFile

from curiosity import press
from curiosity.preview import Editor
from curiosity.site import compare_directory

ROOT = Path(__file__).resolve().parents[1]


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.packet = press.read(ROOT / 'examples/press.json')
        self.issue = self.packet['issue']
        self.row = self.issue['articles'][0]
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_site_is_portable(self):
        files = press.from_packet(self.packet, 'https://me.example.com/press')
        html = files['index.html'].decode()
        self.assertIn('https://me.example.com/press/', html)
        self.assertIn('reader.js', html)
        self.assertIn(self.row['note']['title'], html)
        self.assertIn(self.row['title'], files['archive/index.html'].decode())
        self.assertFalse(any(p.endswith('.json') or 'desk.html' in p for p in files))
        self.assertIn(b'https://me.example.com/press/articles/', files['rss.xml'])

    def test_replay_never_resets_settings(self):
        self.assertTrue(press.ingest(self.root, self.packet))
        updated = dict(self.packet['paper'], name='New title')
        press.save(self.root / 'paper.json', updated, replace=True)
        self.assertFalse(press.ingest(self.root, self.packet))
        self.assertEqual(press.read(self.root / 'paper.json'), updated)

    def test_long_edition_guide_respects_settings_and_escapes_text(self):
        items = self.issue["articles"]
        items[:] = [dict(self.row, title=f"<headline {i}>", section=f"<topic {i%2}>",
                         url=f"https://field.example.org/item-{i}") for i in range(12)]
        files = press.from_packet(self.packet)
        home = files["index.html"].decode()
        guide = home.split('<section class="issue-guide module-spotlight">')[1].split("</section>")[0]
        self.assertIn("&lt;topic 0&gt;", guide)
        self.assertIn("&lt;headline 11&gt;", guide)
        self.assertNotIn("<headline", guide)
        self.assertNotIn("<img", guide)
        self.assertEqual(guide.count("<li>"), 12)
        self.assertEqual(home.count("<article "), 12)
        self.packet["paper"]["modules"] = []
        self.assertNotIn(b'issue-guide', press.from_packet(self.packet)["index.html"])
        self.packet["paper"]["modules"] = ["spotlight"]
        items.pop()
        self.assertNotIn(b'issue-guide', press.from_packet(self.packet)["index.html"])
        items.append(dict(self.row, url="https://field.example.org/single-topic"))
        for item in items:
            item["section"] = "同一栏"
        self.assertNotIn(b'issue-guide', press.from_packet(self.packet)["index.html"])

    def test_new_edition_and_previous_preserved(self):
        press.ingest(self.root, self.packet)
        prior = deepcopy(self.issue)
        self.issue['date'] = '2026-12-23'
        self.issue['articles'] = [dict(self.row, title='New title', url='https://field.example.org/new')]
        press.ingest(self.root, self.packet)
        self.assertEqual(list(press.archive(self.root)), [prior, self.issue])
        files = press.compile_site(self.packet['paper'], press.archive(self.root))
        self.assertIn('New title', files['index.html'].decode())
        self.assertNotIn(prior['articles'][0]['title'], files['index.html'].decode())
        self.assertIn('下一期', files['issues/2026-12-16/index.html'].decode())
        self.assertIn('上一期', files['issues/2026-12-23/index.html'].decode())
        self.assertIn('2026-12-16', files['archive/index.html'].decode())

    def test_duplicate_or_changed_history_is_refused(self):
        press.ingest(self.root, self.packet)
        self.row['title'] = 'Please replace the old article'
        with self.assertRaisesRegex(ValueError, 'already archived'):
            press.ingest(self.root, self.packet)
        self.issue['date'] = '2026-12-17'
        self.row['url'] += '?utm_source=test'
        with self.assertRaisesRegex(ValueError, 'duplicate original'):
            press.ingest(self.root, self.packet)
        self.assertEqual(len(list(press.archive(self.root))), 1)

    def test_invalid_packet_writes_nothing(self):
        for key, value in [('whyRead',self.row['summary']),('url','javascript:x'),
                           ('date','2026-12-17'),('sourceUrl','https://example.org/?token=h'),
                           ('private','secret'),('source',None),('section','')]:
            with self.subTest(key=key):
                packet = deepcopy(self.packet)
                packet['issue']['articles'][0][key] = value
                with self.assertRaises(ValueError):
                    press.ingest(self.root, packet)
                self.assertEqual(list(self.root.iterdir()), [])

    def test_untrusted_inputs(self):
        self.row['summary'] = '</script><img onerror="prompt(1)">'
        self.row['note']['text'] = '<iframe>'
        files = press.from_packet(self.packet)
        self.assertNotIn(b'<img onerror',files['index.html'])
        self.assertNotIn(b'<iframe>',files['index.html'])
        for raw in [b'{"paper":null,"paper":{}}',b' ' * (press.MAX_BYTES + 1)]:
            with self.assertRaises(ValueError):
                press.decode(raw)

    def test_standalone_and_archive_match(self):
        packet = ROOT / 'examples/press.json'
        out = self.root / 'out'
        self.assertEqual(press.main(['import',str(packet),'--root',str(self.root)]),0)
        self.assertEqual(press.main(['build','--root',str(self.root),'--output',str(out)]),0)
        compare_directory(out, press.from_packet(self.packet))

    def test_documented_packets(self):
        for name in ['START-HERE.md', 'skills/curiosity-press/references/issue.md']:
            sample = (ROOT/name).read_text(encoding='utf8').split('```json')[1].split('```')[0]
            press.from_packet(json.loads(sample))

    def test_automatic_follow_up_joins_reviewed_history(self):
        from unittest.mock import patch
        from curiosity import automation
        settings = self.root/'automation.json'
        feed = dict(name='夜行通讯', section='光与建筑', format='atom',
                    url='https://night.example.net/atom')
        press.save(settings, dict(schedule='daily', mode='excerpt', maxItems=5, feeds=[feed]))
        edition = deepcopy(self.issue)
        edition['date'] = '2026-12-14'
        edition['articles'] = [dict(self.row, date='2026-12-14')]
        other = self.root/'second'
        press.ingest(other, dict(self.packet, issue=edition))
        history = other/'issues'
        with patch.object(automation, '_request', return_value=(ROOT/'examples/lamp.xml').read_bytes()):
            self.assertEqual(automation.generate(settings, history, '2026-12-16', history), 1)
            self.assertEqual(automation.generate(settings, history, '2026-12-16', history), 0)
        site = press.compile_site(press.read(other/'paper.json'), press.archive(other))
        self.assertIn('夜行通讯', site['index.html'].decode())
        self.assertIn('issues/2026-12-14/index.html', site)

    def test_preview_is_scoped_to_one_edition(self):
        with HTTPServer(('127.0.0.1',0), Editor) as server:
            thread = Thread(target=server.serve_forever, args=(.01,), daemon=True)
            thread.start()
            try:
                def request(path, post=False, origin=None):
                    with_connection = HTTPConnection(*server.server_address,timeout=3)
                    headers = {'Content-Type':'application/json'}
                    if origin:
                        headers['Origin']=origin
                    with_connection.request('POST' if post else 'GET',path,
                                            json.dumps(self.packet) if post else None,headers)
                    response=with_connection.getresponse()
                    result = response.status, response.read()
                    with_connection.close()
                    return result
                self.assertEqual(request('/preview',True,'https://example.org')[0],403)
                self.assertEqual(request('/.git/config')[0],404)
                status, result=request('/preview',True,f'http://127.0.0.1:{server.server_port}')
                self.assertEqual(status,200)
                url=json.loads(result)['url']
                self.assertEqual(request(url)[0],200)
                with ZipFile(BytesIO(request(url.replace('index.html','newspaper.zip'))[1])) as site:
                    self.assertEqual({k:site.read(k) for k in site.namelist()},press.from_packet(self.packet))
            finally:
                server.shutdown()
                thread.join()
