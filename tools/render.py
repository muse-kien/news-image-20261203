#!/usr/bin/env python3
"""Draw the news-image-20261203 front page (1024 x 1024 PNG).

Build-time tool only. It renders the whole broadsheet digest with Pillow
from the three verified stories for the Thursday 3 December 2026 edition,
each anchored to an event or first report of 3 December itself:

  1. Hormuz — Iran's Revolutionary Guards said on 3 Dec that an oil
     tanker exploded and caught fire after hitting a sea mine while
     leaving the Strait of Hormuz via the "unauthorised" southern
     route; Tehran says it sailed under US air cover (Reuters, 3 Dec).
  2. Kyiv — a Russian strike hit a shopping centre in Obolon on the
     morning of 3 Dec, killing at least four (mayor Klitschko, via
     BBC); Berlin summoned Russia's ambassador the same day over the
     German embassy damaged in the 2 Dec wave (25 killed across
     Ukraine that day).
  3. China — Kim Jong Un ends his state visit on 3 Dec, departing
     after a Tianjin stop; Xi pledged "steadfast support" during the
     visit (1-3 Dec, first state visit by a North Korean leader to
     China in 44 years, since Kim Il Sung in 1982).

Every pictogram is flat vector geometry drawn by this script: no photos,
no clip art, no copied artwork. Output is deterministic by construction:
fixed coordinates, fixed system fonts, no randomness, no clock, no
timestamps embedded in the PNG. The graded program (main.ts) only copies
the PNG this script writes; it never runs this script.

Usage: python3 tools/render.py [output-path]   (default: entry.png)
"""

import hashlib
import math
import sys

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ palette
# Newsprint ground, deep charcoal ink, one muted spot accent per story.
PAPER = (244, 239, 228)    # #F4EFE4 canvas
CARD = (250, 247, 240)     # #FAF7F0 card interiors
PLATE = (232, 225, 209)    # #E8E1D1 pictogram plates
SHADOW = (212, 203, 184)   # #D4CBB8 hard offset print shadow
INK = (22, 22, 20)         # #161614 primary ink
BODY = (54, 52, 47)        # #36342F fact-line ink
MUTED = (94, 90, 82)       # #5E5A52 footer / metadata ink
LIGHT = (250, 247, 240)    # #FAF7F0 reversed text / paper cutouts
CRIMSON = (179, 45, 36)    # #B32D24 zone 1 accent
SLATE = (31, 78, 115)      # #1F4E73 zone 2 accent
FOREST = (35, 93, 62)      # #235D3E zone 3 accent
OCHRE = (200, 130, 30)     # #C8821E shared highlight

SIZE = 1024
MARGIN = 32
LEFT, RIGHT = 32, 992       # active frame, 960 px wide

# --------------------------------------------------------------------- fonts
# Offline system fonts (Liberation family); glyph widths are therefore
# identical on any machine that renders this image.
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
MONO_BOLD = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"


def load(path, size):
    """Load one TTF at one size; fail loudly if the font is missing."""
    try:
        return ImageFont.truetype(path, size)
    except OSError as exc:
        raise SystemExit("cannot load font %s: %s" % (path, exc))


# ------------------------------------------------------------------ geometry
def star(cx, cy, outer, inner, points=5, tilt=-90.0):
    """Vertices of a regular star polygon, deterministic by construction."""
    verts = []
    for i in range(points * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.radians(tilt + i * 180.0 / points)
        verts.append((cx + radius * math.cos(angle),
                      cy + radius * math.sin(angle)))
    return verts


def measure(font, text):
    return font.getlength(text)


def wrap_lines(font, text, max_width, max_lines, what):
    """Greedy word wrap against real font metrics; overflow is fatal."""
    lines, current = [], ""
    for word in text.split(" "):
        trial = word if not current else current + " " + word
        if measure(font, trial) <= max_width:
            current = trial
            continue
        if not current:
            raise SystemExit("%s: word %r too wide for %d px"
                             % (what, word, max_width))
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        raise SystemExit("%s: %r wraps to %d lines (max %d)"
                         % (what, text, len(lines), max_lines))
    for line in lines:
        if measure(font, line) > max_width:
            raise SystemExit("%s: line %r wider than %d px"
                             % (what, line, max_width))
    return lines


class Page:
    """One 1024 x 1024 front page, drawn with Pillow primitives."""

    def __init__(self):
        self.img = Image.new("RGB", (SIZE, SIZE), PAPER)
        self.d = ImageDraw.Draw(self.img)
        self.fonts = {
            "masthead": load(SERIF, 44),
            "edition": load(SANS_BOLD, 20),
            "date": load(SANS_BOLD, 24),
            "date_sub": load(SANS_BOLD, 18),
            "kicker": load(SANS_BOLD, 19),
            "hero": load(SERIF, 46),
            "hero_fact": load(SANS, 24),
            "support": load(SERIF, 34),
            "support_fact": load(SANS, 22),
            "footer": load(SANS_BOLD, 18),
            "mono": load(MONO_BOLD, 18),
        }

    # ------------------------------------------------------------ primitives
    def pill(self, x, y, label, accent):
        """Solid accent kicker pill, 30 px tall, width fitted to the text."""
        f = self.fonts["kicker"]
        w = int(math.ceil(measure(f, label))) + 24
        self.d.rounded_rectangle([x, y, x + w, y + 30], radius=2, fill=accent)
        self.d.text((x + 12, y + 15), label, font=f, fill=LIGHT, anchor="lm")
        return w

    def text_block(self, x, y, lines, font_key, fill, leading):
        """Draw pre-wrapped lines top-anchored, one `leading` step apart."""
        f = self.fonts[font_key]
        for line in lines:
            self.d.text((x, y), line, font=f, fill=fill, anchor="la")
            y += leading
        return y

    # ------------------------------------------------------------- pictograms
    def hero_tanker(self):
        """Oil tanker on fire in the strait, sea mine at the waterline.

        Plate x580..968, y184..524; the tanker is the dominant
        silhouette: ink hull, paper superstructure at the stern, three
        deck tank domes, and at the bow an ochre blast burst with a
        crimson flame tongue and a smoke plume rising from it. The
        spiked mine floats in the water just off the bow: the cause,
        drawn next to its effect.
        """
        d = self.d
        # Smoke plume: five paper puffs, each overlapping the next so
        # the outlines merge into one column rising from the flame.
        d.ellipse([856, 196, 912, 252], fill=LIGHT, outline=INK, width=3)
        d.ellipse([850, 236, 898, 284], fill=LIGHT, outline=INK, width=3)
        d.ellipse([858, 270, 900, 314], fill=LIGHT, outline=INK, width=3)
        d.ellipse([868, 302, 904, 340], fill=LIGHT, outline=INK, width=3)
        d.ellipse([880, 330, 908, 358], fill=LIGHT, outline=INK, width=3)
        # Two swell rules across the lower plate.
        for base in (492, 508):
            pts = [(x, base + 4 * math.sin((x - 600) / 30.0))
                   for x in range(600, 949, 6)]
            d.line(pts, fill=INK, width=3, joint="curve")
        # Hull: long trapezoid, ink, with a paper deck strip on top.
        d.polygon([(616, 432), (940, 432), (916, 468), (644, 468)],
                  fill=INK)
        d.rectangle([616, 424, 940, 432], fill=LIGHT, outline=INK, width=3)
        # Stern superstructure block + window slit + crimson funnel.
        d.rectangle([632, 384, 684, 424], fill=LIGHT, outline=INK, width=4)
        d.rectangle([644, 394, 672, 404], fill=PLATE, outline=INK, width=2)
        d.rectangle([690, 392, 704, 424], fill=CRIMSON, outline=INK,
                    width=3)
        # Three deck tank domes (semicircles) along the deck.
        for cx in (736, 788, 836):
            d.pieslice([cx - 16, 392, cx + 16, 424], start=180, end=360,
                       fill=LIGHT)
            d.arc([cx - 16, 392, cx + 16, 424], start=180, end=360,
                  fill=INK, width=3)
            d.line([cx - 16, 424, cx + 16, 424], fill=INK, width=3)
        # Bow mast.
        d.line([(932, 424), (932, 388)], fill=INK, width=4)
        d.line([(920, 396), (944, 396)], fill=INK, width=3)
        # Blast burst + flame tongue at the bow, at deck level.
        d.polygon(star(896, 402, 30, 13), fill=OCHRE, outline=INK, width=2)
        d.polygon([(882, 428), (896, 376), (910, 428)], fill=CRIMSON,
                  outline=INK, width=2)
        # Sea mine in the water off the bow: spiked ink-ringed circle.
        mx, my = 884, 486
        for k in range(8):
            ang = math.radians(k * 45.0)
            d.line([(mx, my), (mx + 20 * math.cos(ang),
                               my + 20 * math.sin(ang))],
                   fill=INK, width=3)
        d.ellipse([mx - 12, my - 12, mx + 12, my + 12], fill=LIGHT,
                  outline=INK, width=3)
        d.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=INK)

    def kyiv_mall(self):
        """Wide shopping-centre block, roof struck, small drone above.

        Plate x48..484, y624..756 (left supporting card). BBC reported
        the roof of the Obolon shopping centre was hit, so the ochre
        burst sits on the roofline; below it a row of storefronts, one
        pane cracked, and the delta-wing drone that delivered it.
        """
        d = self.d
        # Delta-wing drone silhouette, small, above the left roofline.
        d.polygon([(150, 638), (198, 650), (162, 660), (138, 652)],
                  fill=INK)
        d.ellipse([168, 646, 176, 654], fill=OCHRE)
        # Roof band in the card accent, then the main block.
        d.rectangle([80, 668, 452, 684], fill=SLATE, outline=INK, width=3)
        d.rectangle([88, 684, 444, 738], fill=LIGHT, outline=INK, width=4)
        # Ochre blast burst on the roof at the right end + crack rays.
        d.polygon(star(398, 660, 18, 8), fill=OCHRE, outline=INK, width=2)
        d.line([(388, 672), (372, 684)], fill=INK, width=3)
        d.line([(404, 674), (404, 686)], fill=INK, width=3)
        # Storefronts: four paper-dark panes; the third is cracked.
        for (x0, x1) in [(104, 168), (184, 248), (264, 328), (344, 428)]:
            d.rectangle([x0, 700, x1, 738], fill=PLATE, outline=INK,
                        width=3)
        d.line([(264, 700), (296, 719), (328, 700)], fill=INK, width=3,
               joint="curve")
        d.line([(264, 738), (296, 719), (328, 738)], fill=INK, width=3,
               joint="curve")
        # Ground line.
        d.line([72, 738, 460, 738], fill=INK, width=3)

    def beijing_gate(self):
        """Double-roofed gate hall + ochre sun.

        Plate x540..976, y624..756 (right supporting card).
        """
        d = self.d
        d.ellipse([908, 640, 936, 668], fill=OCHRE, outline=INK, width=3)
        d.line([560, 736, 956, 736], fill=INK, width=3)
        # Hall block and two roof tiers.
        d.rectangle([660, 676, 856, 736], fill=FOREST, outline=INK, width=4)
        d.polygon([(640, 676), (876, 676), (856, 656), (660, 656)],
                  fill=FOREST, outline=INK, width=4)
        d.polygon([(672, 656), (844, 656), (828, 640), (688, 640)],
                  fill=FOREST, outline=INK, width=4)
        # Three arched doorways in paper white.
        for ax in (690, 745, 800):
            d.rectangle([ax, 700, ax + 26, 736], fill=LIGHT)
            d.pieslice([ax, 674, ax + 26, 700], start=180, end=360, fill=LIGHT)
            d.arc([ax, 674, ax + 26, 700], start=180, end=360, fill=INK, width=2)
            d.line([ax, 700, ax, 736], fill=INK, width=2)
            d.line([ax + 26, 700, ax + 26, 736], fill=INK, width=2)
        # Ochre star emblem centred on the lower roof tier.
        d.polygon(star(758, 666, 11, 4.5), fill=OCHRE, outline=INK, width=2)

    # ---------------------------------------------------------------- layout
    def header(self):
        d = self.d
        d.rectangle([LEFT, 32, RIGHT, 36], fill=INK)
        d.rectangle([LEFT, 40, RIGHT, 42], fill=INK)
        d.text((48, 73), "WORLD BRIEF", font=self.fonts["masthead"],
               fill=INK, anchor="lm")
        d.text((976, 73), "GLOBAL EDITION", font=self.fonts["edition"],
               fill=MUTED, anchor="rm")
        d.rectangle([LEFT, 104, RIGHT, 142], fill=INK)
        d.text((48, 123), "THURSDAY, 3 DECEMBER 2026",
               font=self.fonts["date"], fill=LIGHT, anchor="lm")
        d.text((976, 123), "MIDDLE EAST \u00b7 EUROPE \u00b7 ASIA",
               font=self.fonts["date_sub"], fill=PLATE, anchor="rm")
        d.rectangle([LEFT, 142, RIGHT, 144], fill=INK)

    def hero_story(self):
        d = self.d
        d.rectangle([LEFT, 160, RIGHT, 548], fill=CARD, outline=INK, width=2)
        d.rectangle([LEFT, 160, 40, 548], fill=CRIMSON)
        self.pill(60, 184, "MIDDLE EAST \u00b7 ENERGY", CRIMSON)
        lines = wrap_lines(self.fonts["hero"],
                           "Tanker hits sea mine and burns in Strait "
                           "of Hormuz",
                           496, 3, "hero headline")
        self.text_block(60, 228, lines, "hero", INK, 52)
        d.rectangle([60, 398, 148, 400], fill=CRIMSON)
        fact = wrap_lines(
            self.fonts["hero_fact"],
            "3 Dec \u00b7 IRGC says tanker exploded on 'unauthorised' "
            "southern route \u00b7 Tehran says it sailed under US "
            "air cover",
            496, 3, "hero fact line")
        self.text_block(60, 414, fact, "hero_fact", BODY, 31)
        d.rectangle([580, 184, 968, 524], fill=PLATE, outline=INK, width=2)
        self.hero_tanker()

    def support_card(self, card_x, accent, kicker_label, pictogram,
                     headline, fact):
        """One supporting card: accent bar, kicker, plate, headline, fact."""
        d = self.d
        inner = card_x + 16
        d.rectangle([card_x, 568, card_x + 468, 574], fill=accent)
        d.rectangle([card_x, 574, card_x + 468, 936], fill=CARD,
                    outline=INK, width=2)
        d.rectangle([card_x, 568, card_x + 468, 574], fill=accent)
        self.pill(inner, 584, kicker_label, accent)
        d.rectangle([inner, 624, inner + 436, 756], fill=PLATE,
                    outline=INK, width=2)
        pictogram()
        head = wrap_lines(self.fonts["support"], headline, 436, 2,
                          "support headline")
        self.text_block(inner, 770, head, "support", INK, 38)
        fact_lines = wrap_lines(self.fonts["support_fact"], fact, 436, 2,
                                "support fact line")
        self.text_block(inner, 858, fact_lines, "support_fact", BODY, 27)

    def footer(self):
        d = self.d
        d.rectangle([LEFT, 948, RIGHT, 950], fill=INK)
        d.text((48, 970), "SOURCES: REUTERS \u00b7 BBC \u00b7 AFP \u00b7 NPR "
               "\u00b7 CSIS \u00b7 JOONGANG \u00b7 XINHUA",
               font=self.fonts["footer"], fill=MUTED, anchor="lm")
        d.text((976, 970), "WORLD BRIEF \u00b7 3 DEC 2026",
               font=self.fonts["mono"], fill=MUTED, anchor="rm")

    def render(self):
        self.header()
        self.hero_story()
        # Divider between hero and supporting rows.
        self.d.rectangle([LEFT, 557, RIGHT, 559], fill=INK)
        self.support_card(32, SLATE, "EUROPE \u00b7 WAR",
                          self.kyiv_mall,
                          "Russian strike hits Kyiv shopping centre",
                          "3 Dec \u00b7 Mall strike kills 4+ \u00b7 Berlin "
                          "summons Russia's envoy \u00b7 Embassy hit 2 Dec")
        self.support_card(524, FOREST, "ASIA \u00b7 DIPLOMACY",
                          self.beijing_gate,
                          "Kim Jong Un ends China state visit",
                          "3 Dec \u00b7 Departs via Tianjin \u00b7 First "
                          "NK state visit since 1982 \u00b7 Xi pledges "
                          "support")
        # Vertical rule in the centre gutter between the two cards.
        self.d.rectangle([511, 568, 513, 936], fill=INK)
        self.footer()
        return self.img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    page = Page()
    img = page.render()
    if img.size != (SIZE, SIZE):
        raise SystemExit("rendered image is not 1024x1024")
    img.save(out, format="PNG", optimize=True, compress_level=9)
    with open(out, "rb") as fh:
        data = fh.read()
    print("wrote %s: %d bytes sha256=%s"
          % (out, len(data), hashlib.sha256(data).hexdigest()))
    if len(data) > 1048576:
        raise SystemExit("image over the 1 MiB limit")


if __name__ == "__main__":
    main()
