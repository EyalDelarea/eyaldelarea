"""Regenerate rack.svg from the owner's public GitHub releases.

Run nightly by .github/workflows/rack.yml. If anything fails, the existing rack.svg is left untouched.

    GITHUB_TOKEN=... python3 gen_rack.py
    python3 gen_rack.py --releases-json saved.json   # offline
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
from pathlib import Path
from typing import List

from rack.releases import fetch_releases, summarize
from rack.render import render_svg

HERE = Path(__file__).resolve().parent
PHOTO = HERE / "assets" / "rack-photo.jpg"
FONT = HERE / "assets" / "fonts" / "BarlowSemiCondensed-SemiBold.woff2"


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--owner", default="EyalDelarea")
    ap.add_argument("--out", default=str(HERE / "rack.svg"))
    ap.add_argument("--releases-json", help="read the release list from this file instead of the GitHub API")
    args = ap.parse_args(argv)

    try:
        if args.releases_json:
            releases = json.loads(Path(args.releases_json).read_text())
        else:
            releases = fetch_releases(args.owner, os.environ.get("GITHUB_TOKEN") or None)
        state = summarize(releases)
    except (urllib.error.URLError, ValueError) as exc:  # HTTPError is a URLError
        print("rack.svg not updated: %s" % exc, file=sys.stderr)
        return 1

    svg = render_svg(state, PHOTO.read_bytes(), FONT.read_bytes())
    tmp = args.out + ".tmp"
    Path(tmp).write_text(svg, encoding="utf-8")
    os.replace(tmp, args.out)
    print("rack.svg: %s / %s / %s" % state)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
