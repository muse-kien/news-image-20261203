#!/usr/bin/env python3
"""Draw the news-image-20261203 front page (1024 x 1024 PNG).

Build-time tool only. It renders the whole broadsheet digest with Pillow
from the three verified stories for the Thursday 3 December 2026 edition:

  1. Kyiv — a Russian drone came down beside the German embassy (2 Dec),
     shattering windows and damaging the facade; at least 8 killed in
     Kyiv, at least 24 across Ukraine.
  2. Mauritania — a migrant boat from Bargny, Senegal, bound for the
     Canary Islands: a local official told BBC 395 were aboard and 171
     survived (224 feared dead); IOM says more than 100 are feared dead
     and the toll is still being verified. The story leads the 3 Dec
     feeds via BBC's 3 Dec follow-up on the confusion over the toll.
  3. China — Kim Jong Un enters the final day of his state visit on
     3 Dec (1-3 Dec, first state visit by a North Korean leader to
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
    def hero_damaged_embassy(self):
        """Damaged embassy facade, cracked windows, delta-wing drone.

        Plate x580..968, y184..524; the facade is the dominant silhouette
        (a drone attack that damaged a diplomatic building, not a treaty).
        The Shahed exploded beside the building (~30 m away), so the
        blast burst sits at ground level to the right of the facade and
        the drone above angles its nose down toward that burst: one
        strike, drawn as cause and effect.
        """
        d = self.d
        # Hard offset print shadow, then the facade block itself.
        d.rectangle([645, 315, 913, 505], fill=SHADOW)
        d.rectangle([640, 310, 908, 500], fill=LIGHT, outline=INK, width=4)
        # Pediment triangle + cornice band across the top of the facade.
        d.polygon([(640, 310), (908, 310), (774, 272)], fill=LIGHT,
                  outline=INK, width=4)
        d.rectangle([632, 306, 916, 314], fill=CRIMSON, outline=INK, width=3)
        # Ochre blast burst at ground level beside the facade, with rays
        # reaching toward the cracked panes on the building's right side.
        d.polygon(star(938, 488, 22, 9), fill=OCHRE, outline=INK, width=2)
        d.line([(920, 476), (894, 446)], fill=INK, width=3)
        d.line([(918, 492), (892, 478)], fill=INK, width=3)
        d.line([(924, 466), (898, 420)], fill=INK, width=3)
        # Windows: two rows of three, paper-dark with ink cracks. The
        # top-left and top-right panes are shattered; the rest are intact.
        windows = [(662, 330, 706, 372), (752, 330, 796, 372),
                   (842, 330, 886, 372), (662, 392, 706, 434),
                   (842, 392, 886, 434)]
        for (x0, y0, x1, y1) in windows:
            d.rectangle([x0, y0, x1, y1], fill=PLATE, outline=INK, width=3)
        # Shattered panes: jagged crack polylines across the glass.
        d.line([(662, 330), (684, 351), (672, 372)], fill=INK, width=3,
               joint="curve")
        d.line([(706, 330), (684, 351), (700, 372)], fill=INK, width=3,
               joint="curve")
        d.line([(842, 330), (864, 351), (886, 372)], fill=INK, width=3,
               joint="curve")
        d.line([(886, 330), (864, 351), (842, 372)], fill=INK, width=3,
               joint="curve")
        # Central doorway, arched, paper white.
        d.rectangle([752, 440, 796, 500], fill=LIGHT)
        d.pieslice([752, 414, 796, 440], start=180, end=360, fill=LIGHT)
        d.arc([752, 414, 796, 440], start=180, end=360, fill=INK, width=3)
        d.line([752, 440, 752, 500], fill=INK, width=3)
        d.line([796, 440, 796, 500], fill=INK, width=3)
        # Ground line + fallen debris triangles at the foot of the facade.
        d.line([600, 500, 948, 500], fill=INK, width=3)
        d.polygon([(660, 500), (676, 500), (668, 488)], fill=INK)
        d.polygon([(860, 500), (878, 500), (869, 486)], fill=INK)
        # Delta-wing Shahed silhouette above the facade: swept wing,
        # wingtip fins, nose at the lower right angled down toward the
        # ground-level burst beside the building.
        d.polygon([(856, 285), (786, 241), (816, 207), (760, 227),
                   (742, 233), (704, 203), (728, 251)], fill=INK)
        d.line([(816, 207), (824, 193)], fill=INK, width=4)
        d.line([(704, 203), (700, 188)], fill=INK, width=4)
        d.ellipse([750, 228, 760, 238], fill=OCHRE)

    def boat_on_waves(self):
        """Open wooden migrant pirogue on swell + ochre lifebuoy.

        Plate x48..484, y624..756 (left supporting card). The real
        vessels on this route are low motorised wooden pirogues, so the
        boat is an open hull with plank seams, passenger heads above the
        gunwale and an outboard motor on the stern: no mast, no sail.
        """
        d = self.d
        # Three swell rules across the plate.
        for base in (700, 718, 736):
            pts = [(x, base + 5 * math.sin((x - 60) / 28.0))
                   for x in range(60, 473, 6)]
            d.line(pts, fill=INK, width=3, joint="curve")
        # Low open hull with plank seams.
        d.polygon([(118, 676), (332, 676), (308, 702), (142, 702)],
                  fill=SLATE, outline=INK, width=4)
        d.line([(196, 678), (192, 700)], fill=INK, width=3)
        d.line([(258, 678), (254, 700)], fill=INK, width=3)
        # Passenger heads above the gunwale.
        for hx in (168, 214, 260):
            d.ellipse([hx - 6, 656, hx + 6, 668], fill=INK)
        # Outboard motor on the stern.
        d.rectangle([332, 658, 344, 684], fill=INK)
        d.line([(338, 684), (338, 694)], fill=INK, width=4)
        # Lifebuoy, right side of the plate.
        bx, by = 402, 688
        d.ellipse([bx - 22, by - 22, bx + 22, by + 22], outline=INK, width=3)
        d.ellipse([bx - 20, by - 20, bx + 20, by + 20], outline=OCHRE, width=9)
        d.ellipse([bx - 9, by - 9, bx + 9, by + 9], outline=INK, width=2)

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
        d.text((976, 123), "EUROPE \u00b7 AFRICA \u00b7 ASIA",
               font=self.fonts["date_sub"], fill=PLATE, anchor="rm")
        d.rectangle([LEFT, 142, RIGHT, 144], fill=INK)

    def hero_story(self):
        d = self.d
        d.rectangle([LEFT, 160, RIGHT, 548], fill=CARD, outline=INK, width=2)
        d.rectangle([LEFT, 160, 40, 548], fill=CRIMSON)
        self.pill(60, 184, "EUROPE \u00b7 WAR", CRIMSON)
        lines = wrap_lines(self.fonts["hero"],
                           "Russian drone attack damages German embassy "
                           "in Kyiv",
                           496, 3, "hero headline")
        self.text_block(60, 228, lines, "hero", INK, 52)
        d.rectangle([60, 398, 148, 400], fill=CRIMSON)
        fact = wrap_lines(
            self.fonts["hero_fact"],
            "2 Dec \u00b7 At least 8 killed in Kyiv, at least 24 across "
            "Ukraine \u00b7 Staff unhurt \u00b7 Berlin vows continued "
            "support for Ukraine",
            496, 3, "hero fact line")
        self.text_block(60, 414, fact, "hero_fact", BODY, 31)
        d.rectangle([580, 184, 968, 524], fill=PLATE, outline=INK, width=2)
        self.hero_damaged_embassy()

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
        d.text((48, 970), "SOURCES: BBC \u00b7 REUTERS \u00b7 IOM \u00b7 DW "
               "\u00b7 NPR \u00b7 CSIS \u00b7 JOONGANG",
               font=self.fonts["footer"], fill=MUTED, anchor="lm")
        d.text((976, 970), "WORLD BRIEF \u00b7 3 DEC 2026",
               font=self.fonts["mono"], fill=MUTED, anchor="rm")

    def render(self):
        self.header()
        self.hero_story()
        # Divider between hero and supporting rows.
        self.d.rectangle([LEFT, 557, RIGHT, 559], fill=INK)
        self.support_card(32, SLATE, "AFRICA \u00b7 MIGRATION",
                          self.boat_on_waves,
                          "Migrant boat tragedy off Mauritania",
                          "IOM: 100+ feared dead \u00b7 Senegal town "
                          "official says 224+ \u00b7 toll disputed")
        self.support_card(524, FOREST, "ASIA \u00b7 DIPLOMACY",
                          self.beijing_gate,
                          "Kim Jong Un in final day of China state visit",
                          "1\u20133 Dec \u00b7 first full NK state visit "
                          "to China since 1982 \u00b7 his 7th China trip")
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
