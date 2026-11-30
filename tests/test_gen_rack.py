import io
import json
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

import gen_rack
from tests.test_releases import today


class GenRackTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name) / "rack.svg"

    def tearDown(self):
        self.dir.cleanup()

    def test_writes_svg_from_fixture(self):
        src = Path(self.dir.name) / "releases.json"
        src.write_text(json.dumps(today()))
        self.assertEqual(gen_rack.main(["--releases-json", str(src), "--out", str(self.out)]), 0)
        svg = self.out.read_text()
        self.assertIn("FLACKEY V0.8.4", svg)
        self.assertIn("30 releases so far", svg)

    def test_fetch_failure_keeps_existing_file(self):
        self.out.write_text("OLD")
        err = io.StringIO()
        with mock.patch("gen_rack.fetch_releases", side_effect=urllib.error.URLError("down")), redirect_stderr(err):
            self.assertEqual(gen_rack.main(["--out", str(self.out)]), 1)
        self.assertEqual(self.out.read_text(), "OLD")
        self.assertIn("down", err.getvalue())

    def test_no_releases_keeps_existing_file(self):
        self.out.write_text("OLD")
        with mock.patch("gen_rack.fetch_releases", return_value=[]), redirect_stderr(io.StringIO()):
            self.assertEqual(gen_rack.main(["--out", str(self.out)]), 1)
        self.assertEqual(self.out.read_text(), "OLD")


if __name__ == "__main__":
    unittest.main()
