"""Structural checks for the no-server edition. Browser checks live in tools/."""

from base64 import b64decode
from html.parser import HTMLParser
import json
import re
import unittest
import zlib

from metis.assets import PUBLIC
from metis.relay import VARIANTS
from metis.relay_view import api
from tools import portable


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []
        self.meta = {}
        self.scripts = {}
        self.key = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.key = attrs.get("id", attrs["type"])
            self.scripts[self.key] = ""
        if tag == "meta" and "http-equiv" in attrs:
            self.meta[attrs["http-equiv"]] = attrs["content"]
        for attr in ("src", "href"):
            if attr in attrs:
                self.paths.append(attrs[attr])

    def handle_data(self, data):
        if self.key is not None:
            self.scripts[self.key] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.key = None


class PortableTests(unittest.TestCase):
    def test_reject_non_public_assets(self):
        for name in ("../open/lcs.json", "../cache/", "data/extra.json", "/etc/passwd"):
            with self.assertRaises(ValueError):
                portable.read_asset(name)

    def test_embed_full_program(self):
        inv = Inventory()
        inv.feed(portable.build().decode())
        inv.close()
        self.assertIn("connect-src 'none'", inv.meta["Content-Security-Policy"])
        self.assertTrue(all(s.startswith(("data:", "#")) for s in inv.paths))
        self.assertEqual(
            {k for k in inv.scripts if not k.startswith("image-")},
            {"module", "importmap", "licenses", "illustrations", "study"},
        )
        modules = json.loads(inv.scripts["importmap"])["imports"]
        for name in (
            "relay.js",
            "map.js",
            "shell.js",
            "relay-budget.js",
            "relay-fifth.js",
            "fifth-play.js",
            "fifth-solver.js",
        ):
            self.assertIn("metis:metis/public/" + name, modules)
        self.assertIn("metis:tools/portable-solver.mjs", modules)
        self.assertNotIn("metis:metis/public/app.js", modules)
        for uri in modules.values():
            source = b64decode(uri.split(",")[1], validate=True).decode()
            self.assertNotIn("fetch(", source)
            for target in re.findall(r"""from\s+['"](metis:[^'"]+)""", source):
                self.assertIn(target, modules)
        payload = json.loads(
            zlib.decompress(b64decode(inv.scripts["study"], validate=True))
        )
        desk = api({})
        self.assertEqual(payload["desk"], json.loads(portable.encode(desk)))
        self.assertEqual(set(payload["cards"]), set(desk["counts"]))
        self.assertEqual(
            set(payload["studies"]),
            set(VARIANTS)
            | {
                "early|" + n
                for n, result in desk["pivots"].items()
                if n != "Viktor" and result
            },
        )
        art = json.loads(inv.scripts["illustrations"])
        self.assertTrue(
            {
                "board.webp",
                "riot/map11.png",
                "survey.webp",
                "astrolabe.webp",
                "decision.webp",
                "diptych.webp",
            }
            <= art.keys()
        )
        gallery = json.loads(
            portable.read_asset("riot/gallery.js")
            .decode()
            .split("export const gallery = ", 1)[1]
        )
        self.assertTrue({"riot/" + image for image in gallery.values()} <= art.keys())
        self.assertEqual(
            {key for key in inv.scripts if key.startswith("image-")},
            {key for _, key in art.values()},
        )
        for name, (mime, key) in art.items():
            image = inv.scripts[key]
            self.assertIn(name, PUBLIC)
            self.assertTrue(mime.startswith("image/"))
            self.assertEqual(b64decode(image, validate=True), portable.read_asset(name))
        notices = json.loads(inv.scripts["licenses"])
        self.assertEqual(notices, portable.licenses())
        license_text = (portable.ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(license_text.startswith("MIT License"))
        self.assertEqual(notices["Original MĒTIS work · MIT License"], license_text)
        self.assertTrue(any(name.endswith("-OFL") for name in notices))
        self.assertIn("CC BY-SA 4.0", notices["Match sources and licenses"])
