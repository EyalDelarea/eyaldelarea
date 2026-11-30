import io
import json
import unittest
import urllib.error
from unittest import mock

from rack.releases import RackState, fetch_releases, normalize, summarize


def rel(repo, tag, date, pre=False, draft=False):
    return {"repo": repo, "tag_name": tag, "published_at": date,
            "prerelease": pre, "draft": draft}


def today():
    out = [rel("flackey", "v0.8.4", "2026-11-29T11:26:54Z")]
    for i in range(23):
        out.append(rel("flackey", "v0.7.%d" % i, "2026-10-%02dT10:00:00Z" % (i + 1)))
    for i in range(4):
        out.append(rel("flackey", "v0.8.0-rc.%d" % i, "2026-11-0%dT10:00:00Z" % (i + 1), pre=True))
    out.append(rel("Cycloscope", "v0.2.0", "2026-06-08T12:08:50Z"))
    out.append(rel("Cycloscope", "v0.1.0", "2026-05-01T12:00:00Z"))
    return out


class SummarizeTest(unittest.TestCase):
    def test_today(self):
        self.assertEqual(len(today()), 30)
        self.assertEqual(summarize(today()), RackState("FLACKEY V0.8.4", "29 NOV 2026", "030"))

    def test_display_prefers_newest_stable(self):
        s = summarize(today() + [rel("flackey", "v0.9.0-beta.1", "2026-11-30T09:00:00Z", pre=True)])
        self.assertEqual(s.line1, "FLACKEY V0.8.4")
        self.assertEqual(s.count, "031")

    def test_drafts_not_counted(self):
        s = summarize(today() + [rel("flackey", "v1.0.0", "2026-12-01T09:00:00Z", draft=True)])
        self.assertEqual(s.count, "030")
        self.assertEqual(s.line1, "FLACKEY V0.8.4")

    def test_long_name_falls_back_to_tag(self):
        s = summarize([rel("fifths-sequencer", "v1.0.0", "2026-12-01T09:00:00Z")])
        self.assertEqual(s.line1, "V1.0.0")

    def test_unknown_chars_become_dash(self):
        self.assertEqual(normalize("v1.0_rc+1"), "V1.0-RC-1")

    def test_day_zero_padded(self):
        s = summarize([rel("flackey", "v1", "2026-12-05T00:00:00Z")])
        self.assertEqual(s.line2, "05 DEC 2026")

    def test_count_caps_at_999(self):
        rs = [rel("flackey", "v%d" % i, "2026-01-01T00:00:00Z") for i in range(1200)]
        self.assertEqual(summarize(rs).count, "999")

    def test_no_releases_raises(self):
        with self.assertRaises(ValueError):
            summarize([])
        with self.assertRaises(ValueError):
            summarize([rel("flackey", "v1", "2026-01-01T00:00:00Z", draft=True)])


def _resp(payload):
    return io.BytesIO(json.dumps(payload).encode())


class FetchTest(unittest.TestCase):
    def _fake(self, calls):
        repos = [{"name": "r%d" % i, "fork": False} for i in range(99)] + [{"name": "forked", "fork": True}]

        def urlopen(req, timeout=None):
            calls.append(req)
            url = req.full_url
            if "/users/" in url:
                return _resp(repos if url.endswith("page=1") else [])
            if url.endswith("page=1"):
                return _resp([{"tag_name": "v1", "published_at": "2026-01-01T00:00:00Z",
                               "prerelease": False, "draft": False}])
            return _resp([])
        return urlopen

    def test_fetch_pages_and_skips_forks(self):
        calls = []
        with mock.patch("rack.releases.urllib.request.urlopen", side_effect=self._fake(calls)):
            out = fetch_releases("EyalDelarea", "t")
        urls = [c.full_url for c in calls]
        self.assertFalse(any("/repos/EyalDelarea/forked/" in u for u in urls))
        self.assertTrue(any("/users/EyalDelarea/repos" in u and u.endswith("page=2") for u in urls))
        self.assertEqual(len(out), 99)
        self.assertTrue(all(r["repo"].startswith("r") for r in out))
        self.assertTrue(all(c.get_header("Authorization") == "Bearer t" for c in calls))

        calls.clear()
        with mock.patch("rack.releases.urllib.request.urlopen", side_effect=self._fake(calls)):
            fetch_releases("EyalDelarea", None)
        self.assertTrue(all(c.get_header("Authorization") is None for c in calls))

    def test_fetch_http_error_propagates(self):
        err = urllib.error.HTTPError("u", 403, "rate limited", {}, None)
        with mock.patch("rack.releases.urllib.request.urlopen", side_effect=err):
            with self.assertRaises(urllib.error.HTTPError):
                fetch_releases("EyalDelarea", None)


if __name__ == "__main__":
    unittest.main()
