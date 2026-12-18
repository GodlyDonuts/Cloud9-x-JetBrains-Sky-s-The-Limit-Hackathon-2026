"""Smoke-test the same loopback launch and privacy boundaries as the judge build."""

import json
from contextlib import closing
from http.client import HTTPConnection
from threading import Thread
import unittest

from metis.lab import DEFAULT
from metis.server import Handler, ThreadingHTTPServer


class LocalBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.worker = Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.worker.join()
        cls.httpd.server_close()

    def request(self, path, config=None, headers=None):
        with closing(HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=5)) as conn:
            conn.request(
                "GET" if config is None else "POST",
                path,
                body=None if config is None else json.dumps(config),
                headers=headers or {"Content-Type": "application/json"},
            )
            res = conn.getresponse()
            self.assertIn("default-src 'self'", res.headers["Content-Security-Policy"])
            return res.status, res.read()

    def test_bundle(self):
        for path in (
            "/",
            "/app.js",
            "/rooms.js",
            "/map.js",
            "/style.css",
            "/mark.svg",
            "/fonts/bodoni.woff2",
            "/board.webp",
            "/survey.webp",
            "/riot/map11.png",
            "/transfer.json",
            "/flex.json",
            "/timing.js",
            "/cuts.js",
            "/scout.js",
            "/print.js",
            "/print.css",
        ):
            status, body = self.request(path)
            self.assertEqual(status, 200, path)
            self.assertTrue(body)
        for path in ("/../draft.py", "/../open/lcs.json", "/README.md", "/fonts/", "/unknown"):
            self.assertEqual(self.request(path)[0], 404)

    def test_case_download(self):
        status, b = self.request("/api/solve", {})
        self.assertEqual(status, 200)
        s = json.loads(b)
        self.assertEqual(len(s["games"][-1]), 16)
        self.assertEqual(s["id"], DEFAULT)
        self.assertEqual(s["lastBan"]["bans"], ["Gragas", "Xin Zhao"])
        role = s["lastBan"]["required"][0]
        self.assertEqual((role["champion"], role["role"], role["count"]), ("Twisted Fate", "Top", 1))
        self.assertEqual(json.loads(self.request("/api/reveal", {})[1])["actions"][0], "Naafiri")
        self.assertNotIn("winner", s)

    def test_final_pick_boundary(self):
        for data, status in (({}, 200), ({"key": []}, 400), ({"stage": -1}, 400)):
            self.assertEqual(self.request("/api/closing", data)[0], status)
        self.assertEqual(self.request("/api/anticipate", {})[0], 400)
        self.assertEqual(self.request("/api/anticipate", {"config": []})[0], 400)
        self.assertEqual(self.request("/open/closing-results.json")[0], 404)
        self.assertEqual(self.request("/open/closing-history.json")[0], 404)
        self.assertEqual(self.request("/open/closing-lcs.json")[0], 404)
        self.assertNotIn("answer", json.loads(self.request("/api/closing", {})[1]))

    def test_alternate_seat(self):
        status, b = self.request("/api/solve", {"first": "Team Liquid"})
        self.assertEqual(status, 200)
        s = json.loads(b)
        self.assertIn("second", s["result"]["reason"])
        self.assertFalse(s["historical"])

    def test_bad_inputs_and_cross_origin(self):
        self.assertEqual(self.request("/api/solve", [], {"Content-Type": "application/json"})[0], 400)
        self.assertEqual(self.request("/api/solve", {"id": -1})[0], 400)
        self.assertEqual(self.request("/api/reveal", {"opponent": "LYON"})[0], 400)
        self.assertEqual(self.request("/api/reserve", {"horizon": 1})[0], 400)
        self.assertEqual(self.request("/api/anything", {})[0], 400)
        self.assertEqual(self.request("/", headers={"Host": "other.invalid"})[0], 403)
        self.assertEqual(
            self.request(
                "/api/meta",
                {},
                {"Origin": "https://example.invalid", "Content-Type": "application/json"},
            )[0],
            403,
        )
        self.assertEqual(self.request("/api/meta", {}, {"Content-Type": "text/plain"})[0], 403)
