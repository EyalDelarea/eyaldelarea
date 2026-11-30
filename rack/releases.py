"""Read an owner's public GitHub releases and reduce them to what the rack shows."""
from __future__ import annotations

import json
import urllib.request
from typing import List, NamedTuple, Optional

GLYPH_CHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
DISPLAY_COLS = 14
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
API = "https://api.github.com"


class RackState(NamedTuple):
    line1: str  # e.g. "FLACKEY V0.8.4"
    line2: str  # e.g. "29 NOV 2026"
    count: str  # e.g. "030"


def normalize(text: str) -> str:
    """Upper-case, and replace anything the dot font cannot draw with '-'."""
    return "".join(c if c in GLYPH_CHARS else "-" for c in text.upper())


def _date(iso: str) -> str:
    year, month, day = iso[:10].split("-")
    return "%s %s %s" % (day, MONTHS[int(month) - 1], year)


def summarize(releases: List[dict]) -> RackState:
    published = [r for r in releases if not r.get("draft")]
    if not published:
        raise ValueError("no releases")
    stable = [r for r in published if not r.get("prerelease")] or published
    newest = max(stable, key=lambda r: r["published_at"])
    full = normalize("%s %s" % (newest["repo"], newest["tag_name"]))
    line1 = full if len(full) <= DISPLAY_COLS else normalize(newest["tag_name"])[:DISPLAY_COLS]
    return RackState(line1, _date(newest["published_at"]), "%03d" % min(len(published), 999))


def _get_pages(url: str, token: Optional[str]) -> List[dict]:
    out: List[dict] = []
    page = 1
    while True:
        req = urllib.request.Request(
            "%s%spage=%d" % (url, "&" if "?" in url else "?", page),
            headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-rack"},
        )
        if token:
            req.add_header("Authorization", "Bearer %s" % token)
        with urllib.request.urlopen(req, timeout=20) as resp:
            items = json.load(resp)
        if not items:
            return out
        out.extend(items)
        page += 1


def fetch_releases(owner: str, token: Optional[str]) -> List[dict]:
    """Every release of every public, non-fork repo the owner owns, each tagged with its repo name."""
    repos = _get_pages("%s/users/%s/repos?type=owner&per_page=100" % (API, owner), token)
    out: List[dict] = []
    for repo in repos:
        if repo.get("fork"):
            continue
        for r in _get_pages("%s/repos/%s/%s/releases?per_page=100" % (API, owner, repo["name"]), token):
            out.append(dict(r, repo=repo["name"]))
    return out
