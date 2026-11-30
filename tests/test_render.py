import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from rack.releases import GLYPH_CHARS, RackState
from rack.render import GLYPHS, render_svg

ROOT = Path(__file__).resolve().parent.parent
PHOTO = (ROOT / "assets" / "rack-photo.jpg").read_bytes()
FONT = (ROOT / "assets" / "fonts" / "BarlowSemiCondensed-SemiBold.woff2").read_bytes()
STATE = RackState("FLACKEY V0.8.4", "29 NOV 2026", "030")
NS = "{http://www.w3.org/2000/svg}"


def render(state=STATE):
    return render_svg(state, PHOTO, FONT)


class RenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svg = render()
        cls.root = ET.fromstring(cls.svg)

    def test_is_wellformed_svg(self):
        self.assertEqual(self.root.get("viewBox"), "0 14 1376 754")
        self.assertEqual(self.root.get("role"), "img")
        label = self.root.get("aria-label")
        for part in ("FLACKEY V0.8.4", "29 NOV 2026", "30 releases"):
            self.assertIn(part, label)

    def test_self_contained(self):
        self.assertNotIn("<script", self.svg)
        hrefs = re.findall(r'href="([^"]*)"', self.svg)
        self.assertTrue(hrefs)
        self.assertTrue(all(h.startswith("data:") for h in hrefs))
        without_xmlns = re.sub(r'xmlns(:\w+)?="[^"]*"', "", self.svg)
        self.assertNotIn("http", without_xmlns)
        self.assertEqual(self.svg.count("<image"), 1)
        self.assertIn('href="data:image/jpeg;base64,', self.svg)
        self.assertIn("@font-face", self.svg)
        self.assertIn("font/woff2;base64,", self.svg)

    def test_size(self):
        self.assertLess(len(self.svg.encode()), 600_000)

    def test_render_is_deterministic(self):
        self.assertEqual(render(), self.svg)
        self.assertNotEqual(render(STATE._replace(count="031")), self.svg)

    def test_counter_digits(self):
        digits = [e.text for e in self.root.iter(NS + "text") if e.get("class") == "cn"]
        self.assertEqual(digits, ["0", "3", "0"])

    def test_glyph_table_covers_charset(self):
        self.assertTrue(set(GLYPHS) >= set(GLYPH_CHARS))
        for ch, rows in GLYPHS.items():
            self.assertEqual(len(rows), 7, ch)
            for row in rows:
                self.assertRegex(row, r"^[01]{5}$", ch)
        self.assertIn("Q", GLYPHS)
        self.assertIn("Z", GLYPHS)

    def test_display_visible_without_animation(self):
        self.assertIn("@media (prefers-reduced-motion:reduce)", self.svg)
        lit = [g for g in self.root.iter(NS + "g") if g.get("class") == "lit"]
        self.assertEqual(len(lit), len((STATE.line1 + STATE.line2).replace(" ", "")))
        for g in lit:
            self.assertNotIn("opacity:0", g.get("style", ""))
        anim = self.root.find(".//*[@id='anim']")
        moving = [e for e in anim if e.get("style")]
        self.assertTrue(moving)
        for e in moving:
            self.assertTrue(e.get("style").startswith("opacity:0;"), e.get("style"))

    def test_ten_second_loop(self):
        decls = re.findall(r"animation:[^;\"]*", self.svg)
        self.assertTrue(decls)
        for d in decls:
            if d.startswith("animation:none"):
                continue
            self.assertTrue(d.endswith(" 10s linear infinite"), d)


if __name__ == "__main__":
    unittest.main()
