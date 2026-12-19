"""The judge build must be offline, self-contained and safe to unpack."""

import hashlib
import io
from pathlib import Path
import unittest
from zipfile import ZipFile

from metis.assets import PUBLIC
from tools.package import REQUIRED, make_archive, public, read_batch, selected

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_manifest_matches_server_and_files(self):
        paths = public((ROOT / "metis/assets.py").read_bytes())
        self.assertEqual(paths, {"metis/public/" + name for name in PUBLIC})
        missing = [name for name in paths | REQUIRED if not (ROOT / name).is_file()]
        self.assertEqual(missing, [])

    def test_reject_paths_outside_allowlist(self):
        denied = {
            "API.md",
            "data/private.json",
            "raw/events.zst",
            "report.json",
            ".env",
            "artifacts/film.mp4",
            "metis/public/tmp.csv",
            "metis/open/extra.json",
            "tools/.env.local",
            "docs/nested/README.md",
        }
        base = {name for name in REQUIRED if name.startswith("metis/public/")}
        self.assertSetEqual(set(selected(REQUIRED | denied, base)), REQUIRED)
        with self.assertRaises(ValueError):
            selected(REQUIRED, base | {"metis/public/missing.webp"})
        with self.assertRaisesRegex(ValueError, "LICENSE"):
            selected(REQUIRED - {"LICENSE"}, base)
        for path in ("../bad", "ok/../../bad", "/bad", r"..\bad"):
            with self.assertRaises(ValueError):
                public(f"PUBLIC = {{{path!r}}}")

    def test_reproducible_and_checksummed(self):
        files = {"second": b"two", "first": b"one"}
        binary = make_archive(files)
        self.assertEqual(binary, make_archive(dict(reversed(files.items()))))
        with ZipFile(io.BytesIO(binary)) as z:
            self.assertEqual(
                z.namelist(), ["metis-lab/first", "metis-lab/second", "metis-lab/SHA256SUMS"]
            )
            for row in z.read("metis-lab/SHA256SUMS").decode().splitlines():
                digest, name = row.split("  ")
                self.assertEqual(hashlib.sha256(z.read("metis-lab/" + name)).hexdigest(), digest)

    def test_batched_blobs_allow_binary_newlines_and_empty_files(self):
        frames = b"123 blob 5\n\x00\nb\n\xff\n456 blob 0\n\n"
        names = ["binary", "empty"]
        self.assertEqual(
            read_batch(names, io.BytesIO(frames)),
            {"binary": b"\x00\nb\n\xff", "empty": b""},
        )
        for invalid in (frames[:-1], frames[:-9], frames + b"x", b"123 missing\n",
                        b"123 commit 5\nabcd\n\n", b"123 blob -1\n"):
            with self.assertRaises(ValueError):
                read_batch(names, io.BytesIO(invalid))

    def test_refuse_sensitive_material_before_writing(self):
        with self.assertRaises(ValueError):
            make_archive({"demo": b"-----BEGIN " + "PRIVATE KEY-----".encode()})
