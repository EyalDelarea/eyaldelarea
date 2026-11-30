"""Draw rack.svg: the Gemini photo, the live release display and counter, and the light-only animation.

Every position below was measured in assets/rack-photo.jpg (1376x768). Change the photo and
they must be re-measured.
"""
from __future__ import annotations

import base64
from typing import Dict, List
from xml.sax.saxutils import escape

from .releases import RackState

LOOP = 10  # seconds

# 5x7 dot font, rows written as base-32 digits of a 5-bit pattern.
_G = {
    " ": "0/0/0/0/0/0/0", "A": "e/h/h/v/h/h/h", "B": "u/h/h/u/h/h/u", "C": "e/h/g/g/g/h/e",
    "D": "u/h/h/h/h/h/u", "E": "v/g/g/u/g/g/v", "F": "v/g/g/u/g/g/g", "G": "e/h/g/n/h/h/f",
    "H": "h/h/h/v/h/h/h", "I": "e/4/4/4/4/4/e", "J": "7/2/2/2/2/i/c", "K": "h/i/k/o/k/i/h",
    "L": "g/g/g/g/g/g/v", "M": "h/r/l/l/h/h/h", "N": "h/p/l/j/h/h/h", "O": "e/h/h/h/h/h/e",
    "P": "u/h/h/u/g/g/g", "Q": "e/h/h/h/l/i/d", "R": "u/h/h/u/k/i/h", "S": "f/g/g/e/1/1/u",
    "T": "v/4/4/4/4/4/4", "U": "h/h/h/h/h/h/e", "V": "h/h/h/h/h/a/4", "W": "h/h/h/l/l/l/a",
    "X": "h/h/a/4/a/h/h", "Y": "h/h/a/4/4/4/4", "Z": "v/1/2/4/8/g/v",
    "0": "e/h/j/l/p/h/e", "1": "4/c/4/4/4/4/e", "2": "e/h/1/2/4/8/v", "3": "v/2/4/2/1/h/e",
    "4": "2/6/a/i/v/2/2", "5": "v/g/u/1/1/h/e", "6": "6/8/g/u/h/h/e", "7": "v/1/2/4/8/8/8",
    "8": "e/h/h/e/h/h/e", "9": "e/h/h/f/1/2/c", ".": "0/0/0/0/0/c/c", "-": "0/0/0/v/0/0/0",
}
GLYPHS: Dict[str, List[str]] = {
    ch: [format(int(v, 32), "05b") for v in rows.split("/")] for ch, rows in _G.items()
}

# Display glass and dot grid, counter window, the five activity lamps, and the cables.
D = dict(x=879, y=265, px=2.662, py=3.0, line=30, cols=14, glass=(867, 251, 243, 82))
C = dict(x=980, y=535, w=88, h=43)
LED = dict(write=(144, 165), check=(423.5, 165), pack=(715, 165), rel=(988, 165), inst=(1241.5, 165))


def _n(v: float) -> str:
    """Format a number the way JavaScript template strings do (the preview this was ported from)."""
    return str(int(v)) if float(v).is_integer() else repr(round(v, 6))


def _f2(v: float) -> str:
    return "%.2f" % v


def _cable(x1: float, x2: float, y: float, sag: float) -> str:
    return "M%s %sC%s %s %s %s %s %s" % (_n(x1), _n(y), _n(x1), _n(y + sag), _n(x2), _n(y + sag), _n(x2), _n(y))


CAB = dict(
    a=_cable(207.5, 315, 646, 87),
    b=_cable(530, 629, 646, 87),
    c=[_cable(810, 892.5, y, 61) for y in (436, 507.5, 577.5, 647.5)],
    d=_cable(1079, 1180, 646, 86),
)

DEFS = (
    '<clipPath id="rc"><rect x="0" y="14" width="1376" height="754" rx="14"/></clipPath>'
    '<filter id="glow" x="-40%" y="-60%" width="180%" height="220%"><feGaussianBlur stdDeviation="2.6"/></filter>'
    '<filter id="crisp" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation=".45"/></filter>'
    '<filter id="soft" x="-5%" y="-10%" width="110%" height="120%"><feGaussianBlur stdDeviation="1.6"/></filter>'
    '<filter id="pglow" x="-30%" y="-30%" width="160%" height="160%" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="5"/></filter>'
    '<linearGradient id="wheel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0b0c"/><stop offset=".3" stop-color="#2f2f31"/><stop offset=".6" stop-color="#1b1b1d"/><stop offset="1" stop-color="#050505"/></linearGradient>'
    '<radialGradient id="g-amber"><stop offset="0" stop-color="#ffcf73" stop-opacity=".85"/><stop offset=".4" stop-color="#ff9d2e" stop-opacity=".45"/><stop offset="1" stop-color="#ff8a1c" stop-opacity="0"/></radialGradient>'
    '<radialGradient id="g-green"><stop offset="0" stop-color="#d9ffe6" stop-opacity=".9"/><stop offset=".35" stop-color="#4dff8c" stop-opacity=".55"/><stop offset="1" stop-color="#2bd66b" stop-opacity="0"/></radialGradient>'
    '<radialGradient id="g-warm"><stop offset="0" stop-color="#ffe1a6" stop-opacity=".34"/><stop offset=".6" stop-color="#ffb04a" stop-opacity=".15"/><stop offset="1" stop-color="#ff9a2e" stop-opacity="0"/></radialGradient>'
)

STYLE = (
    ".cn{font:600 22px \"Barlow Semi Condensed\",\"DIN Alternate\",Arial,sans-serif;fill:#cfcbc0}"
    ".pg{fill:none;stroke:#ffb054;stroke-width:17;stroke-linecap:round;stroke-opacity:.9;filter:url(#pglow)}"
    ".pc{fill:none;stroke:#fff6de;stroke-width:5;stroke-linecap:round}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


class _Timeline:
    """Collects one @keyframes rule per animated element, all on the same 10 s loop."""

    def __init__(self) -> None:
        self.css: List[str] = []

    @staticmethod
    def _pc(t: float) -> str:
        return "%.2f%%" % (t / LOOP * 100)

    def _anim(self, k: str) -> str:
        return "animation:%s %ss linear infinite" % (k, LOOP)

    def window(self, t0: float, t1: float, fin: float = .12, fout: float = .45) -> str:
        k = "w%d" % len(self.css)
        p = self._pc
        self.css.append("@keyframes %s{0%%,%s{opacity:0}%s,%s{opacity:1}%s,100%%{opacity:0}}"
                        % (k, p(t0), p(t0 + fin), p(t1), p(t1 + fout)))
        return 'style="opacity:0;%s"' % self._anim(k)

    def run(self, t0: float, t1: float) -> str:
        k = "r%d" % len(self.css)
        p = self._pc
        self.css.append("@keyframes %s{0%%,%s{stroke-dashoffset:20;opacity:0}%s{stroke-dashoffset:20;opacity:1}"
                        "%s{stroke-dashoffset:-100;opacity:1}%s,100%%{stroke-dashoffset:-100;opacity:0}}"
                        % (k, p(t0), p(t0 + .01), p(t1), p(t1 + .01)))
        return 'style="opacity:0;stroke-dasharray:20 300;%s"' % self._anim(k)

    def typed(self, t0: float, ti: float) -> str:
        k = "c%d" % len(self.css)
        p = self._pc
        self.css.append("@keyframes %s{0%%,%s{opacity:1}%s,%s{opacity:0}%s,100%%{opacity:1}}"
                        % (k, p(t0), p(t0 + .01), p(ti), p(ti + .01)))
        return 'style="%s"' % self._anim(k)


def _display(tl: _Timeline, lines: List[str], t0: float) -> str:
    dw, dh = D["px"] * .88, D["py"] * .86
    grid, chars = [], []
    for r, ln in enumerate(lines):
        for c in range(D["cols"]):
            ch = ln[c] if c < len(ln) else " "
            rows = GLYPHS.get(ch, GLYPHS[" "])
            on = []
            for j in range(7):
                for i in range(5):
                    s = "M%s %sh%sv%sh-%sz" % (_f2(D["x"] + (c * 6 + i) * D["px"]), _f2(D["y"] + r * D["line"] + j * D["py"]),
                                              _f2(dw), _f2(dh), _f2(dw))
                    grid.append(s)
                    if rows[j][i] == "1":
                        on.append(s)
            if on:
                d = "".join(on)
                chars.append('<g class="lit" %s><path d="%s" fill="#ff8a1c" opacity=".45" filter="url(#glow)"/>'
                             '<path d="%s" fill="#ffbd5c" filter="url(#crisp)"/></g>'
                             % (tl.typed(t0, t0 + .15 + (r * D["cols"] + c) * .038), d, d))
    gx, gy, gw, gh = D["glass"]
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="5" fill="#1d1208" filter="url(#soft)"/>'
            '<path d="%s" fill="#2c1c0c"/>%s' % (gx, gy, gw, gh, "".join(grid), "".join(chars)))


def _counter(s: str) -> str:
    x0, y0, w0, h0 = C["x"], C["y"], C["w"], C["h"]
    w = (w0 - 6) / 3
    o = ['<rect x="%s" y="%s" width="%s" height="%s" rx="3" fill="#050505"/>' % (x0 - 1, y0 - 1, w0 + 2, h0 + 2)]
    for i, ch in enumerate(s):
        x = x0 + 2 + i * (w + 1)
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.5" fill="url(#wheel)"/>'
                 '<text class="cn" x="%s" y="%s" text-anchor="middle" filter="url(#crisp)">%s</text>'
                 % (_f2(x), y0 + 3, _f2(w), h0 - 6, _f2(x + w / 2), _n(y0 + h0 / 2 + 7.6), escape(ch)))
    o.append('<rect x="%s" y="%s" width="%s" height="5" fill="#000" opacity=".5"/>' % (x0 + 2, y0 + 3, w0 - 4))
    return "".join(o)


def _sequence(tl: _Timeline) -> str:
    def lamp(pos, t0, t1):
        x, y = _n(pos[0]), _n(pos[1])
        return ('<g %s><circle cx="%s" cy="%s" r="19" fill="url(#g-amber)"/><circle cx="%s" cy="%s" r="5.4" fill="#ffc45e"/>'
                '<circle cx="%s" cy="%s" r="2.8" fill="#fff1c9"/></g>' % (tl.window(t0, t1), x, y, x, y, x, y))

    def pulse(d, t0, t1):
        return ('<path class="pg" d="%s" pathLength="100" %s/><path class="pc" d="%s" pathLength="100" %s/>'
                % (d, tl.run(t0, t1), d, tl.run(t0, t1)))

    def flare(x, y, r, g, t0, t1, fin, fout):
        return '<circle cx="%s" cy="%s" r="%s" fill="url(#%s)" %s/>' % (x, y, r, g, tl.window(t0, t1, fin, fout))

    return "".join([
        lamp(LED["write"], 0, 1.4), pulse(CAB["a"], .9, 1.8),
        lamp(LED["check"], 1.8, 3.2), flare(530, 549, 36, "g-green", 2.3, 2.9, .25, .7), pulse(CAB["b"], 2.8, 3.7),
        lamp(LED["pack"], 3.7, 5.1),
        "".join(pulse(d, 4.3 + i * .13, 4.95 + i * .13) for i, d in enumerate(CAB["c"])),
        lamp(LED["rel"], 5.2, 6.9), flare(1025, 450, 62, "g-warm", 5.3, 5.7, .15, .8),
        pulse(CAB["d"], 6.6, 7.5),
        lamp(LED["inst"], 7.5, 9), flare(1242, 338, 96, "g-warm", 7.6, 8.2, .3, .9),
    ])


def aria_label(state: RackState) -> str:
    return ("Eyal Delarea's software release pipeline as a five-module audio rack. "
            "Write: Go, TypeScript and Python, merged to main by pull request. "
            "Check: every pull request runs tests, lint, type checks and a security scan; "
            "tests run on Linux, macOS and Windows. "
            "Package: checksums, signatures and a smoke test for Mac ARM, Mac Intel, Windows and VST3 + AU. "
            "Release: latest is %s, %s; %d releases so far. "
            "Install: Mac and Windows, auto-update on." % (state.line1, state.line2, int(state.count)))


def render_svg(state: RackState, photo: bytes, font: bytes) -> str:
    tl = _Timeline()
    live = _display(tl, [state.line1, state.line2], 5.4) + _counter(state.count)
    anim = _sequence(tl)
    font_face = ("@font-face{font-family:\"Barlow Semi Condensed\";font-style:normal;font-weight:600;"
                 "src:url(data:font/woff2;base64,%s) format(\"woff2\")}" % base64.b64encode(font).decode())
    photo_href = "data:image/jpeg;base64," + base64.b64encode(photo).decode()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 14 1376 754" width="1376" height="754" '
        'role="img" aria-label="%s">'
        "<defs><style>%s%s%s</style>%s</defs>"
        '<g clip-path="url(#rc)">'
        '<image href="%s" x="0" y="0" width="1376" height="768"/>'
        '<g id="live">%s</g>'
        '<g id="anim">%s</g>'
        "</g></svg>\n"
        % (escape(aria_label(state), {'"': "&quot;"}), font_face, STYLE, "".join(tl.css), DEFS, photo_href, live, anim)
    )
