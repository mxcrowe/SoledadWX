"""What each gauge shows: its scales, markers, lettering and subdial.

Read by make_faces.py (the printed artwork) and build_gauge.py (the applied
markers and the hands), so the two always agree. Plain Python, no Blender.

Every dial is the same size and shape: a 270-degree main scale from lower left
to lower right, with a subdial at six o'clock. Two sizes of artwork:
'large' for the Gauges page, 'small' for the Console's cards (fewer, bolder marks).
"""

DIAL_R = 16.6                  # mm; the printed area is the whole dial
SWEEP = 270.0                  # main scale, centred on twelve o'clock
SUB_C, SUB_R = (0.0, -7.0), 4.2
SUB_SWEEP = 240.0


def main_deg(spec, v):
    """Angle of value v on the main scale, clockwise from twelve o'clock."""
    lo, hi = spec["range"]
    v = min(max(v, lo - 0.02 * (hi - lo)), hi + 0.02 * (hi - lo))
    return -SWEEP / 2 + SWEEP * (v - lo) / (hi - lo)


def sub_deg(spec, v):
    lo, hi = spec["sub"]["range"]
    v = min(max(v, lo), hi)
    return -SUB_SWEEP / 2 + SUB_SWEEP * (v - lo) / (hi - lo)


def frange(lo, hi, step):
    n = int(round((hi - lo) / step))
    return [round(lo + i * step, 6) for i in range(n + 1)]


GAUGES = {
    "barometer": dict(
        range=(29.0, 31.0),
        track=dict(minor=0.02, major=0.1, small_minor=0.05),
        markers=dict(minor=0.1, major=0.5, double=[30.0]),
        numerals=dict(large=[(29.0, "29"), (29.5, "29.5"), (30.0, "30"), (30.5, "30.5"), (31.0, "31")],
                      small=[(29.0, "29"), (30.0, "30"), (31.0, "31")]
                      + [(v, "." + str(round(v * 10) % 10)) for v in (29.2, 29.4, 29.6, 29.8, 30.2, 30.4, 30.6, 30.8)]),
        lines=dict(large=[(6.1, "MOUNT SOLEDAD", "B", 0.95, 0.12), (4.95, "LA JOLLA, CALIFORNIA", "L", 0.46, 0.08),
                          (-1.85, "BAROMETER", "L", 0.58, 0.14), (-13.55, "INCHES", "L", 0.46, 0.10)],
                   small=[(5.6, "PRESSURE", "B", 1.25, 0.12), (-13.4, "inHg", "U", 1.25, 0.02)]),
        sub=dict(range=(-0.10, 0.10), minor=0.01, major=0.05,
                 labels=dict(large=[(-0.10, "-10"), (-0.05, "-5"), (0.0, "0"), (0.05, "+5"), (0.10, "+10")],
                             small=[(-0.10, "-"), (0.0, "0"), (0.10, "+")]),
                 caption=dict(large="3 HOURS", small="")),
        hands=dict(main="pressure", tell="pressure three hours ago", sub="change over three hours"),
        study=dict(main=30.14, tell=30.06, sub=0.07),
    ),
    "wind": dict(
        range=(0.0, 40.0),
        track=dict(minor=1.0, major=5.0, small_minor=1.0),
        markers=dict(minor=5.0, major=10.0, double=[]),
        numerals=dict(large=[(0.0, "0"), (10.0, "10"), (20.0, "20"), (30.0, "30"), (40.0, "40")],
                      small=[(0.0, "0"), (10.0, "10"), (20.0, "20"), (30.0, "30"), (40.0, "40")]),
        lines=dict(large=[(6.1, "MOUNT SOLEDAD", "B", 0.95, 0.12), (4.95, "LA JOLLA, CALIFORNIA", "L", 0.46, 0.08),
                          (-1.85, "WIND SPEED", "L", 0.58, 0.14), (-13.55, "KNOTS", "L", 0.46, 0.10)],
                   small=[(6.0, "WIND SPEED", "B", 1.02, 0.10), (-13.4, "kt", "U", 1.35, 0.02)]),
        sub=dict(range=(0.0, 40.0), minor=2.0, major=10.0,
                 labels=dict(large=[(0.0, "0"), (10.0, "10"), (20.0, "20"), (30.0, "30"), (40.0, "40")],
                             small=[(0.0, "0"), (20.0, "20"), (40.0, "40")]),
                 caption=dict(large="GUST", small="GUST")),
        hands=dict(main="wind speed now", tell="today's peak gust", sub="gust now"),
        study=dict(main=12.0, tell=24.0, sub=17.0),
    ),
}


FRAME_R = DIAL_R + 4.2         # half the rendered frame (mm): build_gauge.py's camera shows +/- this


def page_spec():
    """What the page needs to turn the hands: scales, sweeps and pivots (as fractions of the frame)."""
    out = {}
    for name, g in GAUGES.items():
        out[name] = dict(range=list(g["range"]), sweep=SWEEP, sub_range=list(g["sub"]["range"]), sub_sweep=SUB_SWEEP,
                         sub_pivot=[0.5 + SUB_C[0] / (2 * FRAME_R), 0.5 - SUB_C[1] / (2 * FRAME_R)],
                         hands=g["hands"])
    return out


if __name__ == "__main__":
    import json
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "spec.json"
    with open(path, "w") as fh:
        json.dump(page_spec(), fh, indent=1)
    print("wrote", path)
