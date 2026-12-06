"""Draw the README plates in the 'Anatomical Atlas' style (docs/STYLE.md).

Engraving-style line art on parchment: ink outlines, hatching for shadow, lettered
callouts. Flat colours only, no gradients. Everything is an illustration: no patient
image or number is used here.

Run:  python assets/src/make_art.py   (writes assets/*.svg, deterministic)
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

import numpy as np
from matplotlib.path import Path as MPath

OUT = Path(__file__).resolve().parents[1]

# --- palette (docs/STYLE.md): one meaning per colour ---------------------------------
PAPER, PAPER_DK = "#EFE6D2", "#E3D5B8"
INK, INK_SOFT, RULE = "#2B231C", "#5E5044", "#B8A684"
OXBLOOD = "#9B3A2E"     # FLAIR swelling volume
INDIGO = "#2F4868"      # ADC tissue density
OCHRE = "#B5852A"       # lower-quality scan
VERDIGRIS = "#4C7A5C"   # control passed
PLUM = "#6E3F66"        # control failed

SERIF = "'IM Fell English', 'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, serif"
FOOTER = "Research prototype. Not medical advice. · Data: Dan S. / openastrocytoma.com"


# --- small geometry helpers ------------------------------------------------------------
def cubic_points(d: str, steps: int = 24) -> list[tuple[float, float]]:
    """Sample an 'M x y C ... [Z]' path made only of absolute cubic segments."""
    toks = re.findall(r"[MCZ]|-?\d*\.?\d+", d)
    pts, i, cur = [], 0, (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if t == "M":
            cur = (float(toks[i + 1]), float(toks[i + 2])); pts.append(cur); i += 3
        elif t == "C":
            i += 1
            while i + 5 < len(toks) + 1 and i < len(toks) and toks[i] not in "MCZ":
                p1 = (float(toks[i]), float(toks[i + 1])); p2 = (float(toks[i + 2]), float(toks[i + 3]))
                p3 = (float(toks[i + 4]), float(toks[i + 5])); i += 6
                for k in range(1, steps + 1):
                    u = k / steps
                    a, b, c, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
                    pts.append((a * cur[0] + b * p1[0] + c * p2[0] + e * p3[0],
                                a * cur[1] + b * p1[1] + c * p2[1] + e * p3[1]))
                cur = p3
        elif t == "Z":
            i += 1
        else:
            i += 1
    return pts


def smooth_path(pts: list[tuple[float, float]]) -> str:
    """Catmull-Rom through points, as cubic Beziers."""
    if len(pts) < 2:
        return ""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    p = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def hatch_segments(inside, x0, y0, x1, y1, angle_deg, spacing, step=1.0):
    """Parallel hatch lines across a box, keeping only runs where inside(x, y) holds."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = math.hypot(x1 - x0, y1 - y0) / 2
    segs = []
    k = -half
    while k <= half:
        run = []
        t = -half
        while t <= half:
            x, y = cx + nx * k + dx * t, cy + ny * k + dy * t
            if x0 <= x <= x1 and y0 <= y <= y1 and inside(x, y):
                run.append((x, y))
            elif run:
                if len(run) > 2:
                    segs.append((run[0], run[-1]))
                run = []
            t += step
        if len(run) > 2:
            segs.append((run[0], run[-1]))
        k += spacing
    return segs


def seg_path(segs) -> str:
    return " ".join(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" for a, b in segs)


def ticks_along(pts, length=(2.5, 6.0), every=4.5, side=1, rng=None):
    """Short engraving ticks perpendicular to a polyline (the shaded wall of a sulcus)."""
    rng = rng or random.Random(0)
    out, acc = [], 0.0
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L == 0:
            continue
        acc += L
        if acc < every:
            continue
        acc = 0.0
        nx, ny = -(yb - ya) / L * side, (xb - xa) / L * side
        ln = rng.uniform(*length)
        out.append(((xb, yb), (xb + nx * ln, yb + ny * ln)))
    return out


# --- paper, frame, footer --------------------------------------------------------------
def paper(w: int, h: int, seed: int = 1) -> str:
    rng = random.Random(seed)
    parts = [f'<rect width="{w}" height="{h}" fill="{PAPER}"/>']
    for _ in range(3):  # foxing: soft irregular stains, flat colour
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(40, 110)
        pts = [(cx + r * (0.75 + 0.25 * rng.random()) * math.cos(t),
                cy + r * (0.75 + 0.25 * rng.random()) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        parts.append(f'<path d="{smooth_path(pts + pts[:3])}" fill="{PAPER_DK}" opacity="0.45"/>')
    specks = " ".join(f"M{rng.uniform(0, w):.0f} {rng.uniform(0, h):.0f}h0.01" for _ in range(int(w * h / 900)))
    parts.append(f'<path d="{specks}" stroke="{INK_SOFT}" stroke-width="1.3" stroke-linecap="round" opacity="0.22"/>')
    parts.append(f'<rect x="12" y="12" width="{w - 24}" height="{h - 24}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    parts.append(f'<rect x="18" y="18" width="{w - 36}" height="{h - 36}" fill="none" stroke="{INK}" stroke-width="0.6"/>')
    return "\n".join(parts)


def footer(w: int, h: int) -> str:
    return (f'<text x="{w - 34}" y="{h - 28}" text-anchor="end" font-family="{SERIF}" '
            f'font-size="12" font-style="italic" fill="{INK_SOFT}">{FOOTER}</text>')


def svg(w: int, h: int, body: str, label: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{label}">\n{body}\n</svg>\n')


def draw_on(i: int, total_delay: float = 2.4, dur: float = 1.1) -> str:
    """SMIL that draws a pathLength=1 stroke on. Static renderers show the finished line."""
    b = total_delay * i
    return (f'<animate attributeName="stroke-dashoffset" values="1;1;0" keyTimes="0;{min(b / (b + dur), 0.99) if b else 0};1" '
            f'dur="{b + dur:.2f}s" fill="freeze"/>')


# --- the brain -------------------------------------------------------------------------
CEREBRUM = ("M30 190 C18 130 70 62 150 40 C220 20 330 14 395 42 C455 66 492 112 488 160 "
            "C486 188 470 204 446 209 C425 213 410 214 400 222 C414 240 410 266 386 279 "
            "C340 300 250 308 180 300 C130 294 90 282 62 266 C40 252 32 222 30 190 Z")
CEREBELLUM = ("M74 252 C58 292 104 342 176 344 C228 346 262 326 266 302 "
              "C236 300 150 296 74 252 Z")
BRAINSTEM = "M258 292 C268 322 270 352 262 384 C276 390 292 390 300 384 C298 352 306 322 322 292 Z"

MAJOR_SULCI = [
    "M401 222 C365 206 310 196 240 186 C222 183 210 176 203 164",   # lateral fissure
    "M252 22 C258 55 270 80 266 105 C262 128 280 150 288 186",       # central sulcus
    "M304 30 C312 60 318 88 312 112 C308 135 322 158 326 190",       # precentral
    "M206 34 C212 60 226 86 222 112 C218 135 226 150 222 168",       # postcentral
    "M318 70 C350 66 392 74 440 96",                                  # superior frontal
    "M322 128 C352 122 392 130 452 146",                              # inferior frontal
    "M385 250 C340 238 280 228 222 214 C196 208 178 196 168 180",    # superior temporal
    "M368 276 C320 274 262 268 200 258",                              # inferior temporal
    "M214 120 C186 112 150 112 112 128 C98 134 90 142 84 152",       # intraparietal
    "M92 78 C100 100 96 124 104 140",                                 # transverse occipital
    "M52 170 C62 186 64 210 58 232",                                  # lunate
    "M372 212 C368 202 364 192 360 182",                              # ascending ramus
    "M388 216 C392 208 398 200 404 192",                              # anterior ramus
]


def brain(seed: int = 7, animate: bool = True) -> str:
    """Lateral view of a right hemisphere (front to the right), engraving style.

    Local coordinates span roughly x 18..495, y 14..392.
    """
    rng = random.Random(seed)
    outline = cubic_points(CEREBRUM, 30)
    poly = MPath(outline)
    inside = lambda x, y: poly.contains_point((x, y))  # noqa: E731
    deep = lambda x, y, m: all(inside(x + m * math.cos(t), y + m * math.sin(t))  # noqa: E731
                               for t in np.linspace(0, 2 * math.pi, 8, endpoint=False))
    major_pts = [cubic_points(d, 20) for d in MAJOR_SULCI]
    major_flat = np.array([p for pts in major_pts for p in pts])

    parts = []
    # brainstem and cerebellum sit behind the cerebrum, so draw them first
    stem_poly = MPath(cubic_points(BRAINSTEM, 20))
    parts.append(f'<path d="{BRAINSTEM}" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    stem_h = hatch_segments(lambda x, y: stem_poly.contains_point((x, y)) and x > 298 - (y - 292) * 0.02,
                            250, 290, 330, 392, 90, 3.2)
    parts.append(f'<path d="{seg_path(stem_h)}" stroke="{INK_SOFT}" stroke-width="0.6"/>')
    ridges = [((262, 310 + 9 * k), (318 - k, 308 + 9 * k)) for k in range(3)]
    parts.append(f'<path d="{seg_path(ridges)}" stroke="{INK}" stroke-width="0.9" fill="none"/>')

    cb_poly = MPath(cubic_points(CEREBELLUM, 24))
    parts.append(f'<path d="{CEREBELLUM}" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    folia = []
    for k in range(14):
        row = []
        for x in np.arange(60, 272, 2.0):
            y = 262 + 6.2 * k + 0.0016 * (x - 170) ** 2 - 0.06 * (x - 170)
            if cb_poly.contains_point((x, y)):
                row.append((float(x), float(y)))
            elif len(row) > 3:
                folia.append(row); row = []
        if len(row) > 3:
            folia.append(row)
    parts.append("".join(f'<path d="{smooth_path(r[::3] + [r[-1]])}" fill="none" stroke="{INK}" stroke-width="0.8"/>'
                         for r in folia))

    # cerebrum: paper fill, then shadow hatching along the underside
    parts.append(f'<path d="{CEREBRUM}" fill="{PAPER}"/>')
    shade = hatch_segments(lambda x, y: inside(x, y) and not inside(x - 8, y + 36), 10, 10, 500, 320, 58, 2.7)
    deep_shade = hatch_segments(lambda x, y: inside(x, y) and not inside(x - 4, y + 15), 10, 10, 500, 320, -40, 3.0)
    parts.append(f'<path d="{seg_path(shade)}" stroke="{INK_SOFT}" stroke-width="0.55"/>')
    parts.append(f'<path d="{seg_path(deep_shade)}" stroke="{INK_SOFT}" stroke-width="0.5"/>')

    # folds: space-filling meanders. Each fold grows as a smoothly turning line and stops
    # when it gets within SEP px of another line, which gives the labyrinth of gyri.
    SEP, STEP = 11.5, 2.0
    W_, H_ = 520, 420
    occ = np.zeros((H_, W_), bool)
    yy, xx = np.mgrid[-8:9, -8:9]
    disk = (xx ** 2 + yy ** 2) <= (SEP / 2) ** 2

    def stamp(x, y):
        ix, iy = int(round(x)), int(round(y))
        if 8 <= ix < W_ - 8 and 8 <= iy < H_ - 8:
            occ[iy - 8:iy + 9, ix - 8:ix + 9] |= disk

    def free(x, y):
        ix, iy = int(round(x)), int(round(y))
        return 0 <= ix < W_ and 0 <= iy < H_ and not occ[iy, ix]

    for pts in major_pts:
        dense = cubic_points(smooth_path(pts), 12)
        for x, y in dense:
            stamp(x, y)

    def walk(x, y, th):
        trail, kap = [(x, y)], 0.0
        lag = int(SEP / STEP) + 2
        Lmax = rng.uniform(60, 190)
        while len(trail) * STEP < Lmax:
            kap = max(-0.14, min(0.14, kap + rng.gauss(0, 0.04)))
            th += kap
            nx_, ny_ = x + STEP * math.cos(th), y + STEP * math.sin(th)
            if not (free(nx_, ny_) and deep(nx_, ny_, 6)):
                break
            x, y = nx_, ny_
            trail.append((x, y))
            if len(trail) > lag:
                stamp(*trail[-lag])
        return trail

    seeds = [(gx + rng.uniform(-4, 4), gy + rng.uniform(-4, 4))
             for gx in np.arange(30, 495, 9.0) for gy in np.arange(20, 305, 9.0)]
    rng.shuffle(seeds)
    minor = []
    for sx, sy in seeds:
        if not (free(sx, sy) and deep(sx, sy, 8)):
            continue
        th = rng.uniform(0, 2 * math.pi)
        a = walk(sx, sy, th)
        b = walk(sx, sy, th + math.pi)
        line = b[::-1] + a[1:]
        for x, y in line:
            stamp(x, y)
        if len(line) * STEP >= 22:
            minor.append(line)

    tick_rng = random.Random(seed + 1)
    ticks = []
    n = len(minor)
    for i, line in enumerate(minor):
        pts = line[::3] + ([line[-1]] if len(line) % 3 != 1 else [])
        d = smooth_path(pts)
        t = 0.6 + 1.6 * i / max(n, 1)
        anim = (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{t / (t + 0.4):.3f};1" '
                f'dur="{t + 0.4:.2f}s" fill="freeze"/>') if animate else ""
        parts.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.15" stroke-linecap="round">{anim}</path>')
        ticks += ticks_along(line, (1.6, 4.2), 3.4, 1, tick_rng)
        ticks += ticks_along(line, (0.8, 2.0), 5.0, -1, tick_rng)
    for i, (d, pts) in enumerate(zip(MAJOR_SULCI, major_pts)):
        anim = draw_on(i, 0.12, 1.0) if animate else ""
        parts.append(f'<path d="{d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0" fill="none" '
                     f'stroke="{INK}" stroke-width="1.8" stroke-linecap="round">{anim}</path>')
        ticks += ticks_along(pts, (2.5, 6.0), 4.0, 1, tick_rng)
        ticks += ticks_along(pts, (1.0, 2.5), 4.5, -1, tick_rng)
    parts.append(f'<path d="{seg_path(ticks)}" stroke="{INK_SOFT}" stroke-width="0.55"/>')

    parts.append(f'<path d="{CEREBRUM}" fill="none" stroke="{INK}" stroke-width="2.3" stroke-linejoin="round"/>')
    return "\n".join(parts)


# --- plate I: banner -------------------------------------------------------------------
LABELS = [  # letter, point on the brain, label position (local coords)
    ("A", (420, 100), (502, 58)),
    ("B", (170, 72), (132, 8)),
    ("C", (52, 196), (-14, 160)),
    ("D", (300, 262), (356, 344)),
    ("E", (150, 326), (82, 380)),
    ("F", (284, 368), (336, 392)),
]
LEGEND = ["Frontal lobe", "Parietal lobe", "Occipital lobe", "Temporal lobe", "Cerebellum", "Brain stem"]
FLAGGED = {0, 3, 14, 18, 19}   # lower-quality scans, in date order (bundle README)


def banner() -> str:
    W, H = 1280, 500
    ox, oy, sc = 70, 40, 0.98
    body = [paper(W, H, seed=3)]
    g = [f'<g transform="translate({ox} {oy}) scale({sc})">', brain()]
    # the area the case is about: a dashed oxblood ring, no more precise than the reports
    g.append(f'<circle cx="394" cy="206" r="27" fill="none" stroke="{OXBLOOD}" stroke-width="2" stroke-dasharray="5 4">'
             f'<animate attributeName="stroke-dashoffset" values="0;-18" dur="3s" repeatCount="indefinite"/></circle>')
    g.append(f'<path d="M388 206h12M394 200v12" stroke="{OXBLOOD}" stroke-width="1.6"/>')
    # leader lines and letters
    for i, (letter, (px, py), (lx, ly)) in enumerate(LABELS):
        g.append(f'<g opacity="1"><animate attributeName="opacity" values="0;0;1" keyTimes="0;0.7;1" dur="{2.2 + 0.2 * i:.1f}s" fill="freeze"/>'
                 f'<path d="M{px} {py}L{lx + 8} {ly - 5}" stroke="{INK}" stroke-width="0.8"/>'
                 f'<circle cx="{px}" cy="{py}" r="2.2" fill="{INK}"/>'
                 f'<text x="{lx}" y="{ly}" font-family="{SERIF}" font-size="19" font-style="italic" fill="{INK}">{letter}</text></g>')
    # the scan plane: an axial slice moving through the head, as the scanner sees it
    g.append(f'<g><animateTransform attributeName="transform" type="translate" values="0 40;0 300;0 40" dur="9s" '
             f'repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/>'
             f'<path d="M-6 0H510" stroke="{OXBLOOD}" stroke-width="1.2" stroke-dasharray="7 4"/>'
             f'<path d="M-6 -5v10M510 -5v10" stroke="{OXBLOOD}" stroke-width="1.2"/>'
             f'<text x="514" y="4" font-family="{SERIF}" font-size="12" font-style="italic" fill="{OXBLOOD}">axial slice</text></g>')
    g.append("</g>")
    body += g

    tx = 640
    body.append(f'<text x="{tx}" y="86" font-family="{SERIF}" font-size="14" letter-spacing="3.5" fill="{INK_SOFT}">PLATE I · SUNDAI HACK 152 · AN OPEN CASE</text>')
    body.append(f'<text x="{tx - 3}" y="152" font-family="{SERIF}" font-size="66" font-weight="700" fill="{INK}">open-tumor-board</text>')
    body.append(f'<path d="M{tx} 172H{tx + 250}M{tx + 290} 172H{tx + 540}" stroke="{INK}" stroke-width="0.9"/>'
                f'<path d="M{tx + 270} 165l7 7-7 7-7-7z" fill="{OXBLOOD}"/>')
    for k, line in enumerate(["Twenty brain scans, three years, several machines.",
                              "We measure every one the same way and check",
                              "whether anything actually changed."]):
        body.append(f'<text x="{tx}" y="{210 + 30 * k}" font-family="{SERIF}" font-size="23" font-style="italic" fill="{INK}">{line}</text>')
    # legend
    for i, name in enumerate(LEGEND):
        x, y = tx + (i % 3) * 196, 318 + (i // 3) * 24
        body.append(f'<text x="{x}" y="{y}" font-family="{SERIF}" font-size="15" fill="{INK}"><tspan font-style="italic">{"ABCDEF"[i]}.</tspan> {name}</text>')
    body.append(f'<circle cx="{tx + 6}" cy="{362}" r="6" fill="none" stroke="{OXBLOOD}" stroke-width="1.6" stroke-dasharray="3 2"/>'
                f'<text x="{tx + 20}" y="367" font-family="{SERIF}" font-size="15" fill="{INK}">roughly where the 2023 surgery was (drawing, not his scan)</text>')
    # the twenty scans
    y = 420
    body.append(f'<text x="{tx}" y="{y + 5}" font-family="{SERIF}" font-size="13" font-style="italic" fill="{INK_SOFT}">Dec 2023</text>')
    body.append(f'<path d="M{tx + 62} {y}H{tx + 545}" stroke="{INK}" stroke-width="0.8"/>')
    for i in range(20):
        cx = tx + 74 + i * 24.5
        if i in FLAGGED:
            dot = f'<circle cx="{cx:.1f}" cy="{y}" r="5.2" fill="{PAPER}" stroke="{OCHRE}" stroke-width="2"'
        else:
            dot = f'<circle cx="{cx:.1f}" cy="{y}" r="4.6" fill="{INK}"'
        body.append(dot + f' opacity="1"><animate attributeName="opacity" values="0;0;1" keyTimes="0;{(0.3 + i * 0.12) / (0.6 + i * 0.12):.3f};1" '
                    f'dur="{0.6 + i * 0.12:.2f}s" fill="freeze"/></circle>')
    body.append(f'<text x="{tx + 555}" y="{y + 5}" font-family="{SERIF}" font-size="13" font-style="italic" fill="{INK_SOFT}">Nov 2026</text>')
    body.append(f'<circle cx="{tx + 6}" cy="{y + 26}" r="4.6" fill="{INK}"/><text x="{tx + 16}" y="{y + 30}" font-family="{SERIF}" font-size="13" fill="{INK_SOFT}">one scan</text>'
                f'<circle cx="{tx + 96}" cy="{y + 26}" r="5.2" fill="{PAPER}" stroke="{OCHRE}" stroke-width="2"/>'
                f'<text x="{tx + 108}" y="{y + 30}" font-family="{SERIF}" font-size="13" fill="{INK_SOFT}">older machine or odd settings, read with care</text>')
    body.append(f'<text x="34" y="{H - 28}" font-family="{SERIF}" font-size="12" font-style="italic" fill="{INK_SOFT}">Fig. 1. Right side of the brain, front to the right. Engraving after the atlases; illustration only.</text>')
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               "Plate I: an engraved drawing of the right side of a brain with lettered lobes, a dashed circle "
               "near the front-temporal region, and twenty dots for twenty scans. Illustration, not patient data.")


# --- plate II: how it works ------------------------------------------------------------
def mini_axial(cx, cy, rx, ry, seed) -> str:
    """A tiny top-down brain slice, engraved."""
    rng = random.Random(seed)
    out = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>',
           f'<path d="M{cx} {cy - ry + 3}V{cy + ry - 3}" stroke="{INK}" stroke-width="0.8"/>']
    for side in (-1, 1):
        for k in range(5):
            yy = cy - ry * 0.65 + k * ry * 0.32
            x0 = cx + side * rx * 0.2
            w = rx * rng.uniform(0.35, 0.55)
            out.append(f'<path d="M{x0:.1f} {yy:.1f}q{side * w / 2:.1f} {-rng.uniform(2, 5):.1f} {side * w:.1f} {rng.uniform(-2, 2):.1f}" '
                       f'fill="none" stroke="{INK}" stroke-width="0.7"/>')
    out.append(f'<path d="M{cx - rx * 0.22} {cy - 3}q{rx * 0.08} 6 0 10M{cx + rx * 0.22} {cy - 3}q{-rx * 0.08} 6 0 10" '
               f'fill="none" stroke="{INK}" stroke-width="0.9"/>')
    return "".join(out)


def how_it_works() -> str:
    W, H = 1280, 420
    body = [paper(W, H, seed=11)]
    body.append(f'<text x="40" y="62" font-family="{SERIF}" font-size="14" letter-spacing="3.5" fill="{INK_SOFT}">PLATE II · HOW IT WORKS</text>')
    xs = [40, 286, 532, 778, 1024]
    cw = 216
    caps = [("Fig. 2. Twenty scans", ["Three years of MRIs,", "three image types each."]),
            ("Fig. 3. One grid", ["Every scan lined up", "voxel for voxel (data lab)."]),
            ("Fig. 4. Measure", ["Same rule on every scan:", "swelling, and how dense."]),
            ("Fig. 5. Try to break it", ["Healthy side must stay flat.", "Other cut-offs, same answer."]),
            ("Fig. 6. The answer", ["A trend with error bars,", "and how big is real."])]
    for i, x in enumerate(xs):
        body.append(f'<rect x="{x}" y="86" width="{cw}" height="270" fill="none" stroke="{INK}" stroke-width="0.8"/>')
        t, lines = caps[i]
        body.append(f'<text x="{x + 14}" y="302" font-family="{SERIF}" font-size="18" font-weight="700" fill="{INK}">{t}</text>')
        for k, ln in enumerate(lines):
            body.append(f'<text x="{x + 14}" y="{326 + 19 * k}" font-family="{SERIF}" font-size="15" font-style="italic" fill="{INK_SOFT}">{ln}</text>')

    # Fig 2: fanned film sheets
    cx, cy = xs[0] + 108, 180
    for k, ang in enumerate((-14, -5, 5)):
        body.append(f'<g transform="rotate({ang} {cx} {cy + 60})"><rect x="{cx - 52}" y="{cy - 62}" width="104" height="124" '
                    f'fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>'
                    f'<rect x="{cx - 46}" y="{cy - 56}" width="92" height="112" fill="none" stroke="{INK}" stroke-width="0.5"/>'
                    + (mini_axial(cx, cy, 30, 38, 20 + k) if k == 2 else "") + "</g>")
    body.append(f'<g font-family="{SERIF}" font-size="11" font-style="italic" fill="{INK_SOFT}"><text x="{cx + 40}" y="{cy + 74}">×20</text></g>')

    # Fig 3: slice with a fine grid and a ring of alignment marks
    cx, cy = xs[1] + 108, 176
    body.append(f'<circle cx="{cx}" cy="{cy}" r="70" fill="none" stroke="{INK}" stroke-width="0.9"/>')
    marks = "".join(f'<path d="M{cx + 70 * math.cos(math.radians(a)):.1f} {cy + 70 * math.sin(math.radians(a)):.1f}'
                    f'L{cx + (78 if a % 30 == 0 else 74) * math.cos(math.radians(a)):.1f} {cy + (78 if a % 30 == 0 else 74) * math.sin(math.radians(a)):.1f}" '
                    f'stroke="{INK}" stroke-width="0.9"/>' for a in range(0, 360, 10))
    body.append(marks)
    body.append(mini_axial(cx, cy, 44, 54, 31))
    grid = "".join(f'<path d="M{cx - 54} {cy - 54 + k * 12}H{cx + 54}M{cx - 54 + k * 12} {cy - 54}V{cy + 54}" stroke="{INDIGO}" stroke-width="0.4"/>' for k in range(10))
    body.append(f'<g opacity="0.7">{grid}<animate attributeName="opacity" values="0;0.7;0.7;0" dur="4s" repeatCount="indefinite"/></g>')
    body.append(f'<path d="M{cx - 82} {cy}H{cx + 82}M{cx} {cy - 82}V{cy + 82}" stroke="{OXBLOOD}" stroke-width="0.9" stroke-dasharray="4 3"/>')

    # Fig 4: dividers measuring a hatched patch (oxblood = swelling, indigo = density)
    cx, cy = xs[2] + 108, 200
    blob = smooth_path([(cx - 70, cy + 20), (cx - 50, cy - 4), (cx - 18, cy + 2), (cx - 8, cy + 26), (cx - 40, cy + 44), (cx - 66, cy + 36), (cx - 70, cy + 20)])
    body.append(f'<clipPath id="b4"><path d="{blob}"/></clipPath><path d="{blob}" fill="{PAPER}" stroke="{OXBLOOD}" stroke-width="1.4"/>'
                f'<g clip-path="url(#b4)">' + "".join(f'<path d="M{cx - 90 + k * 4} {cy - 20}l40 80" stroke="{OXBLOOD}" stroke-width="0.7"/>' for k in range(30)) + "</g>")
    blob2 = smooth_path([(cx + 14, cy + 30), (cx + 30, cy + 8), (cx + 60, cy + 12), (cx + 70, cy + 34), (cx + 44, cy + 50), (cx + 18, cy + 44), (cx + 14, cy + 30)])
    body.append(f'<clipPath id="b5"><path d="{blob2}"/></clipPath><path d="{blob2}" fill="{PAPER}" stroke="{INDIGO}" stroke-width="1.4"/>'
                f'<g clip-path="url(#b5)">' + "".join(f'<path d="M{cx} {cy + k * 3.4}h90" stroke="{INDIGO}" stroke-width="0.7"/>' for k in range(18))
                + "".join(f'<path d="M{cx + k * 3.4} {cy}v70" stroke="{INDIGO}" stroke-width="0.5"/>' for k in range(26)) + "</g>")
    piv = (cx - 2, cy - 92)
    body.append(f'<g><animateTransform attributeName="transform" type="rotate" values="0 {piv[0]} {piv[1]};-4 {piv[0]} {piv[1]};0 {piv[0]} {piv[1]}" dur="3.5s" repeatCount="indefinite"/>'
                f'<path d="M{piv[0]} {piv[1]}L{cx - 62} {cy + 18}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>'
                f'<path d="M{piv[0]} {piv[1]}L{cx - 62} {cy + 18}" stroke="{PAPER}" stroke-width="1"/></g>')
    body.append(f'<g><animateTransform attributeName="transform" type="rotate" values="0 {piv[0]} {piv[1]};4 {piv[0]} {piv[1]};0 {piv[0]} {piv[1]}" dur="3.5s" repeatCount="indefinite"/>'
                f'<path d="M{piv[0]} {piv[1]}L{cx - 14} {cy + 24}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>'
                f'<path d="M{piv[0]} {piv[1]}L{cx - 14} {cy + 24}" stroke="{PAPER}" stroke-width="1"/></g>')
    body.append(f'<circle cx="{piv[0]}" cy="{piv[1]}" r="7" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/><circle cx="{piv[0]}" cy="{piv[1]}" r="2" fill="{INK}"/>'
                f'<path d="M{piv[0]} {piv[1] - 7}v-12" stroke="{INK}" stroke-width="2"/>')
    body.append(f'<g font-family="{SERIF}" font-size="12" font-style="italic"><text x="{cx + 14}" y="{cy - 40}" fill="{OXBLOOD}">swelling</text>'
                f'<text x="{cx + 14}" y="{cy - 24}" fill="{INDIGO}">density</text></g>')

    # Fig 5: a balance: this side vs the mirror side, settling level
    cx, cy = xs[3] + 108, 150
    body.append(f'<path d="M{cx} {cy}V{cy + 110}M{cx - 34} {cy + 116}H{cx + 34}" stroke="{INK}" stroke-width="2.4"/>'
                f'<path d="M{cx - 26} {cy + 116}l8 -8h36l8 8" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>')
    body.append("".join(f'<path d="M{cx - 2 + k * 1.6} {cy + 8}V{cy + 108}" stroke="{INK_SOFT}" stroke-width="0.4"/>' for k in range(3)))
    pan = lambda px: (f'<path d="M{px} {cy}L{px - 26} {cy + 52}M{px} {cy}L{px + 26} {cy + 52}" stroke="{INK}" stroke-width="0.8"/>'  # noqa: E731
                      f'<path d="M{px - 32} {cy + 52}q32 22 64 0z" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>')
    body.append(f'<g><animateTransform attributeName="transform" type="rotate" values="-7 {cx} {cy};5 {cx} {cy};-2 {cx} {cy};0 {cx} {cy};0 {cx} {cy}" '
                f'keyTimes="0;0.25;0.5;0.7;1" dur="5s" repeatCount="indefinite"/>'
                f'<path d="M{cx - 80} {cy}H{cx + 80}" stroke="{INK}" stroke-width="3"/>' + pan(cx - 78) + pan(cx + 78) +
                f'<text x="{cx - 78}" y="{cy + 80}" text-anchor="middle" font-family="{SERIF}" font-size="12" font-style="italic" fill="{INK}">this side</text>'
                f'<text x="{cx + 78}" y="{cy + 80}" text-anchor="middle" font-family="{SERIF}" font-size="12" font-style="italic" fill="{INK}">mirror side</text></g>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/>')

    # Fig 6: small chart, ruled paper, hatched band, points appearing
    x0, y0, w, h = xs[4] + 18, 104, 180, 150
    rule = "".join(f'<path d="M{x0} {y0 + k * 10}H{x0 + w}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.4}"/>' for k in range(16))
    rule += "".join(f'<path d="M{x0 + k * 10} {y0}V{y0 + h}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.4}"/>' for k in range(19))
    body.append(rule)
    body.append(f'<rect x="{x0}" y="{y0 + 70}" width="{w}" height="34" fill="{PAPER_DK}"/>'
                f'<text x="{x0 + 4}" y="{y0 + 116}" font-family="{SERIF}" font-size="10.5" font-style="italic" fill="{INK_SOFT}">noise floor</text>')
    rng = random.Random(5)
    ys = [y0 + 40 + 6 * i - (i > 4) * (6 * (i - 4)) + rng.uniform(-4, 4) for i in range(12)]
    ys = [max(y0 + 50, min(v, y0 + 96)) for v in ys]
    pts = [(x0 + 10 + i * 15, ys[i]) for i in range(12)]
    band_top = [(x, y - 9) for x, y in pts]; band_bot = [(x, y + 9) for x, y in pts][::-1]
    body.append(f'<clipPath id="bb"><path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in band_top + band_bot)} Z"/></clipPath>'
                f'<g clip-path="url(#bb)">' + "".join(f'<path d="M{x0 - 40 + k * 4} {y0}l40 {h}" stroke="{OXBLOOD}" stroke-width="0.6"/>' for k in range(70)) + "</g>")
    body.append(f'<path d="{smooth_path(pts)}" fill="none" stroke="{OXBLOOD}" stroke-width="1.8" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0">'
                f'<animate attributeName="stroke-dashoffset" values="1;0;0;1" keyTimes="0;0.4;0.85;1" dur="6s" repeatCount="indefinite"/></path>')
    for i, (x, y) in enumerate(pts):
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{OXBLOOD}" opacity="1"><animate attributeName="opacity" '
                    f'values="0;0;1;1;0" keyTimes="0;{0.4 * i / 12:.3f};{0.4 * i / 12 + 0.02:.3f};0.85;1" dur="6s" repeatCount="indefinite"/></circle>')
    body.append(f'<path d="M{x0} {y0}V{y0 + h}H{x0 + w}" fill="none" stroke="{INK}" stroke-width="1.2"/>')

    # pointing hands between figures, the old way of saying "next"
    for x in xs[1:]:
        ax = x - 30
        body.append(f'<g transform="translate({ax} 186)"><path d="M0 0h14" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 2">'
                    f'<animate attributeName="stroke-dashoffset" values="8;0" dur="1.6s" repeatCount="indefinite"/></path>'
                    f'<path d="M14 -5l8 5-8 5z" fill="{INK}"/></g>')
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               "Plate II, how it works, in five engraved figures: twenty scans, one grid, measure with dividers, "
               "a balance comparing this side with the mirror side, and a small chart with an error band.")


# --- plate III: what the result will look like -----------------------------------------
def mockup() -> str:
    W, H = 1280, 560
    body = [paper(W, H, seed=21)]
    body.append(f'<text x="40" y="62" font-family="{SERIF}" font-size="14" letter-spacing="3.5" fill="{INK_SOFT}">PLATE III · WHAT THE RESULT WILL LOOK LIKE</text>')
    body.append(f'<text x="40" y="104" font-family="{SERIF}" font-size="30" font-weight="700" fill="{INK}">Did anything really change across twenty scans?</text>')
    x0, y0, w, h = 70, 140, 760, 330
    rule = "".join(f'<path d="M{x0} {y0 + k * 10}H{x0 + w}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.35}"/>' for k in range(34))
    rule += "".join(f'<path d="M{x0 + k * 10} {y0}V{y0 + h}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.35}"/>' for k in range(77))
    body.append(rule)
    # noise floor, stippled
    rng = random.Random(9)
    stip = " ".join(f"M{rng.uniform(x0, x0 + w):.0f} {rng.uniform(y0 + 230, y0 + 290):.0f}h0.01" for _ in range(900))
    body.append(f'<path d="{stip}" stroke="{INK_SOFT}" stroke-width="1.6" stroke-linecap="round" opacity="0.5"/>')
    body.append(f'<text x="{x0 + 10}" y="{y0 + 308}" font-family="{SERIF}" font-size="14" font-style="italic" fill="{INK_SOFT}">'
                f'the stippled band is the noise floor: a change inside it could just be the machine</text>')
    # illustrative series (shape only)
    xs = [x0 + 30 + i * 37 for i in range(20)]
    base = [60, 120, 150, 185, 205, 220, 214, 222, 216, 226, 230, 218, 214, 222, 232, 220, 224, 222, 216, 208]
    ys = [y0 + b + rng.uniform(-5, 5) for b in base]
    top = [(x, y - 16) for x, y in zip(xs, ys)]; bot = [(x, y + 16) for x, y in zip(xs, ys)][::-1]
    body.append(f'<clipPath id="band"><path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in top + bot)} Z"/></clipPath>'
                f'<g clip-path="url(#band)">' + "".join(f'<path d="M{x0 - 200 + k * 5} {y0}l200 {h}" stroke="{OXBLOOD}" stroke-width="0.7"/>' for k in range(240)) + "</g>")
    body.append(f'<path d="{smooth_path(list(zip(xs, ys)))}" fill="none" stroke="{OXBLOOD}" stroke-width="2.4" pathLength="1" '
                f'stroke-dasharray="1" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" values="1;0" dur="3.5s" fill="freeze"/></path>')
    for i, (x, y) in enumerate(zip(xs, ys)):
        if i in FLAGGED:
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{PAPER}" stroke="{OCHRE}" stroke-width="2.2"/>')
        else:
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{OXBLOOD}"/>')
    for x, lab in ((xs[1] + 18, "surgery"), (xs[7] + 18, "a new treatment"), (xs[15] + 18, "another")):
        body.append(f'<path d="M{x:.1f} {y0 + 6}V{y0 + h}" stroke="{INK_SOFT}" stroke-width="1" stroke-dasharray="2 4"/>'
                    f'<text x="{x + 5:.1f}" y="{y0 + 20}" font-family="{SERIF}" font-size="13" font-style="italic" fill="{INK_SOFT}">{lab}</text>')
    body.append(f'<path d="M{x0} {y0}V{y0 + h}H{x0 + w}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    body.append(f'<text x="{x0 - 14}" y="{y0 + h / 2}" text-anchor="middle" transform="rotate(-90 {x0 - 14} {y0 + h / 2})" '
                f'font-family="{SERIF}" font-size="14" font-style="italic" fill="{OXBLOOD}">swelling around the cavity (mL)</text>')
    body.append(f'<text x="{x0 + w}" y="{y0 + h + 22}" text-anchor="end" font-family="{SERIF}" font-size="14" font-style="italic" fill="{INK_SOFT}">scan 1 to scan 20</text>')

    # the stamp
    body.append(f'<g transform="rotate(-9 470 250)" opacity="0.8"><rect x="300" y="214" width="340" height="66" fill="none" stroke="{PLUM}" stroke-width="3"/>'
                f'<rect x="306" y="220" width="328" height="54" fill="none" stroke="{PLUM}" stroke-width="1"/>'
                f'<text x="470" y="258" text-anchor="middle" font-family="{SERIF}" font-size="28" font-weight="700" letter-spacing="5" fill="{PLUM}">MOCK-UP · NOT RESULTS</text></g>')

    # ledger of controls
    lx, ly = 880, 140
    body.append(f'<rect x="{lx}" y="{ly}" width="360" height="330" fill="none" stroke="{INK}" stroke-width="0.9"/>'
                f'<path d="M{lx} {ly + 44}H{lx + 360}" stroke="{INK}" stroke-width="0.6"/>'
                f'<text x="{lx + 18}" y="{ly + 30}" font-family="{SERIF}" font-size="20" font-weight="700" fill="{INK}">Can we break it?</text>')
    items = [("The healthy side stays flat", "if it moves, we're measuring the machine"),
             ("Shuffle the scan order", "a made-up trend should vanish"),
             ("Other brightness cut-offs", "the answer shouldn't flip"),
             ("Agrees with the radiologists", "checked against all 20 reports")]
    for i, (a, b) in enumerate(items):
        y = ly + 84 + i * 62
        body.append(f'<rect x="{lx + 18}" y="{y - 14}" width="16" height="16" fill="none" stroke="{INK}" stroke-width="1.3"/>'
                    f'<text x="{lx + 46}" y="{y}" font-family="{SERIF}" font-size="17" fill="{INK}">{a}</text>'
                    f'<text x="{lx + 46}" y="{y + 20}" font-family="{SERIF}" font-size="14" font-style="italic" fill="{INK_SOFT}">{b}</text>')
    body.append(f'<text x="{lx + 18}" y="{ly + 318}" font-family="{SERIF}" font-size="13" font-style="italic" fill="{INK_SOFT}">'
                f'□ not run yet   <tspan fill="{VERDIGRIS}">✓ passed</tspan>   <tspan fill="{PLUM}">✗ failed</tspan></text>')
    body.append(f'<text x="34" y="{H - 28}" font-family="{SERIF}" font-size="12" font-style="italic" fill="{INK_SOFT}">'
                f'Fig. 7. Made-up shape to show the layout. The real chart comes from the analysis.</text>')
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               "Plate III, a mock-up of the planned result chart with made-up shapes, stamped MOCK-UP NOT RESULTS: "
               "a line across twenty scans with a hatched error band, a stippled noise floor, and a ledger of checks.")


if __name__ == "__main__":
    for name, fn in (("banner", banner), ("how-it-works", how_it_works), ("mockup-result", mockup)):
        (OUT / f"{name}.svg").write_text(fn())
        print("wrote", name)
