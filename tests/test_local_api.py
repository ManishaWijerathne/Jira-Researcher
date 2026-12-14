"""Loopback integration tests; no external endpoints are contacted."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402
import knowledge  # noqa: E402
from pack_import import import_pack, load_pack  # noqa: E402


class LocalAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / 'imported.sqlite3'
        import_pack(load_pack(knowledge.DATA), cls.db)
        class IsolatedHandler(app.Handler):
            db = cls.db
            allow_reset = False
            def log_message(self, *args):
                pass
        cls.server = ThreadingHTTPServer(('127.0.0.1',0), IsolatedHandler)
        cls.port=cls.server.server_port
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()
        cls.thread.join(timeout=5); cls.tmp.cleanup()

    def url(self, path):
        return f'http://127.0.0.1:{self.port}{path}'

    def test_imported_case_is_available(self):
        with urlopen(self.url('/api/cases/DEMO-101'),timeout=3) as r:
            obj=json.load(r)
        self.assertEqual(obj['issue_key'],'DEMO-101')

    def test_summary_marks_custom_db(self):
        with urlopen(self.url('/api/summary'),timeout=3) as r:
            summary=json.load(r)
        self.assertFalse(summary['demo_mode'])

    def test_reset_disabled_for_imported_db(self):
        req=Request(self.url('/api/reset'),data=b'{}',headers={'Content-Type':'application/json'},method='POST')
        with self.assertRaises(HTTPError) as err:
            urlopen(req,timeout=3)
        self.assertEqual(err.exception.code,403)

    def test_cross_origin_writes_blocked(self):
        req=Request(self.url('/api/review'),data=b'{}',headers={'Content-Type':'application/json','Origin':'https://untrusted.example'},method='POST')
        with self.assertRaises(HTTPError) as err:
            urlopen(req,timeout=3)
        self.assertEqual(err.exception.code,403)

    def test_non_json_write_rejected(self):
        req=Request(self.url('/api/review'),data=b'{}',headers={'Content-Type':'text/plain'},method='POST')
        with self.assertRaises(HTTPError) as err:
            urlopen(req,timeout=3)
        self.assertEqual(err.exception.code,415)


if __name__ == '__main__': unittest.main()
