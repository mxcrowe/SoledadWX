"""Draw each gauge's printed layer: a white-on-black mask of everything printed on the dial.

The colour of the ink comes from the dial style in build_gauge.py, so one mask
serves every style. What is printed comes from gauges_spec.py. Run with the
system Python (needs Pillow):

    python make_faces.py

Output: tex/<gauge>_<size>_print.png (4096 square, covering the dial's full radius).
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from gauges_spec import DIAL_R, GAUGES, SUB_C, frange, main_deg, main_values, sub_deg

OUT = Path(__file__).parent / "tex"
FONTS = Path("C:/Windows/Fonts")
FACE = {"B": "COPRGTB.TTF", "L": "COPRGTL.TTF", "U": "segoeui.ttf"}   # U: units, as the Console writes them

# Line weights and sizes (mm) for each size of artwork. 'small' is drawn for a
# dial about 220 px across, so its marks are bolder and its words fewer.
LOOK = {
    "large": dict(track=True, tick_minor=0.06, tick_major=0.09, ring=0.05, num_big=1.75, num_half=1.05, num_dec=1.05, num_mid=1.20,
                  sub_tick_minor=0.05, sub_tick_major=0.08, sub_label=0.55, sub_caption=0.36),
    "small": dict(track=False, tick_minor=0.12, tick_major=0.20, ring=0.10, num_big=2.7, num_half=2.7, num_dec=1.45, num_mid=1.75,
                  sub_tick_minor=0.10, sub_tick_major=0.16, sub_label=1.05, sub_caption=0.80),
}


def font(code, mm, px_per_mm):
    return ImageFont.truetype(str(FONTS / FACE[code]), int(round(mm * px_per_mm)))


class Face:
    def __init__(self, size):
        self.n = size
        self.k = size / (2.0 * DIAL_R)          # px per mm
        self.img = Image.new("L", (size, size), 0)
        self.d = ImageDraw.Draw(self.img)

    def px(self, x, y):
        return (self.n / 2.0 + x * self.k, self.n / 2.0 - y * self.k)

    def polar(self, cx, cy, r, deg):
        a = math.radians(deg)
        return (cx + r * math.sin(a), cy + r * math.cos(a))

    def tick(self, cx, cy, r0, r1, deg, w):
        self.d.line([self.px(*self.polar(cx, cy, r0, deg)), self.px(*self.polar(cx, cy, r1, deg))],
                    fill=255, width=max(1, int(round(w * self.k))))

    def ring(self, cx, cy, r, w, deg0=0.0, deg1=360.0):
        x0, y0 = self.px(cx - r, cy + r)
        x1, y1 = self.px(cx + r, cy - r)
        self.d.arc([x0, y0, x1, y1], deg0 - 90.0, deg1 - 90.0, fill=255, width=max(1, int(round(w * self.k))))

    def text(self, x, y, s, fnt, tracking=0.0):
        """Upright text centred on (x, y) mm."""
        widths = [fnt.getlength(ch) + tracking * self.k for ch in s]
        total = sum(widths) - tracking * self.k
        px, py = self.px(x, y)
        at = px - total / 2.0
        for ch, w in zip(s, widths):
            self.d.text((at, py), ch, font=fnt, fill=255, anchor="lm")
            at += w


def make(name, size_name, size=4096):
    spec, look = GAUGES[name], LOOK[size_name]
    f = Face(size)
    k = f.k
    lo, hi = spec["range"]
    d_lo, d_hi = (0.0, 360.0) if spec.get("wrap") else (main_deg(spec, lo) - 0.6, main_deg(spec, hi) + 0.6)

    # Outer scale track. The small dial keeps only the major marks.
    tr = spec["track"]
    f.ring(0, 0, 15.95, look["ring"], d_lo, d_hi)
    if look["track"]:
        f.ring(0, 0, 15.20, look["ring"], d_lo, d_hi)
        for v in main_values(spec, tr["minor"]):
            major = abs(v / tr["major"] - round(v / tr["major"])) < 1e-6
            f.tick(0, 0, 15.20 if major else 15.50, 15.95, main_deg(spec, v), look["tick_major" if major else "tick_minor"])
    else:
        # Bolder, fewer minor ticks than the large dial, so they still read at 220 px.
        for v in main_values(spec, tr["small_minor"]):
            major = abs(v / tr["major"] - round(v / tr["major"])) < 1e-6
            f.tick(0, 0, 15.10 if major else 15.45, 15.95, main_deg(spec, v),
                   look["tick_major"] if major else look["tick_minor"])

    # Numerals, upright, inside the applied markers.
    for entry in spec["numerals"][size_name]:
        v, s = entry[0], entry[1]
        kind = entry[2] if len(entry) > 2 else None
        if kind == "mid":                       # in-between figures and the half-cardinals
            fnt, r = font("B", look["num_mid"], k), 9.9
        elif kind == "dec" or s.startswith("."):   # the small figures between (tenths, degrees)
            fnt, r = font("B", look["num_dec"], k), 11.0
        elif "." in s:                          # 29.5, 30.5 (large dial)
            fnt, r = font("B", look["num_half"], k), 10.3
        else:
            fnt, r = font("B", look["num_big"], k), 9.9 if size_name == "large" else 9.4
        x, y = f.polar(0, 0, r, main_deg(spec, v))
        f.text(x, y, s, fnt, tracking=0.05)

    for y, s, code, mm, trk in spec["lines"][size_name]:
        f.text(0, y, s, font(code, mm, k), tracking=trk)

    # Subdial.
    sub = spec.get("sub")
    if not sub:
        OUT.mkdir(exist_ok=True)
        path = OUT / f"{name}_{size_name}_print.png"
        f.img.save(path)
        return path
    cx, cy = SUB_C
    s_lo, s_hi = sub["range"]
    f.ring(cx, cy, 3.95, look["ring"], sub_deg(spec, s_lo) - 2, sub_deg(spec, s_hi) + 2)
    for v in frange(s_lo, s_hi, sub["minor"]):
        major = abs(v / sub["major"] - round(v / sub["major"])) < 1e-6
        if size_name == "small" and not major:
            continue
        f.tick(cx, cy, 3.30 if major else 3.55, 3.95, sub_deg(spec, v),
               look["sub_tick_major" if major else "sub_tick_minor"])
    lab = font("B", look["sub_label"], k)
    for v, s in sub["labels"][size_name]:
        x, y = f.polar(cx, cy, 2.55 if size_name == "large" else 2.35, sub_deg(spec, v))
        f.text(x, y, s, lab)
    cap = sub["caption"][size_name]
    if cap:
        f.text(cx, cy - (1.45 if size_name == "large" else 2.9), cap, font("L" if size_name == "large" else "B", look["sub_caption"], k), tracking=0.06)

    OUT.mkdir(exist_ok=True)
    path = OUT / f"{name}_{size_name}_print.png"
    f.img.save(path)
    return path


if __name__ == "__main__":
    for name in GAUGES:
        for size_name in LOOK:
            print("wrote", make(name, size_name))
