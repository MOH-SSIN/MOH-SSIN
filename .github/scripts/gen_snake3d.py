#!/usr/bin/env python3
"""Isometric 3D snake over the GitHub contribution calendar (transparent background, pure SVG/SMIL)."""
import json, os, sys, urllib.request

USER = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "MOH-SSIN"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/snake3d.svg"

q = json.dumps({"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionCount weekday}}}}}}", "variables": {"u": USER}}).encode()
req = urllib.request.Request("https://api.github.com/graphql", data=q, headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "snake3d"})
weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

NW = len(weeks)
grid = {}
for i, w in enumerate(weeks):
    for d in w["contributionDays"]:
        grid[(i, d["weekday"])] = d["contributionCount"]

a, b = 14.0, 7.0            # iso half-width / half-height of one tile
MAXH = 26
vals = sorted(v for v in grid.values() if v > 0)


def level(v):
    if v <= 0 or not vals:
        return 0
    r = vals.index(v) / max(1, len(vals) - 1)
    return 1 if r < 0.25 else 2 if r < 0.5 else 3 if r < 0.75 else 4


HEIGHT = {0: 0, 1: 7, 2: 12, 3: 19, 4: MAXH}
TOP = {1: "#1d7480", 2: "#2aa3b3", 3: "#55d6e6", 4: "#a8f6ff"}


def shade(hexc, f):
    h = hexc.lstrip("#")
    r, g, bl = (int(h[k:k + 2], 16) for k in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(bl * f))


PAD = 24
W = int((NW + 7) * a + 2 * PAD)
H = int((NW + 7) * b + MAXH + 2 * PAD + 14)
ox = PAD + 7 * a
oy = PAD + MAXH + 6


def P(i, j):
    return ox + (i - j) * a, oy + (i + j) * b


def pts(*p):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


# snake route: column by column, alternating direction
route = []
for i in range(NW):
    days = [j for j in range(7) if (i, j) in grid]
    route += [(i, j) for j in (days if i % 2 == 0 else list(reversed(days)))]
N = len(route)
DT = 0.085
T = N * DT
order = {c: n for n, c in enumerate(route)}

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="3D isometric snake eating my GitHub contributions">']
cells = sorted(grid, key=lambda c: (c[0] + c[1], c[0]))
base, blocks = [], []
for (i, j) in cells:
    x, y = P(i, j)
    A, B, C, D = (x, y), (x + a, y + b), (x, y + 2 * b), (x - a, y + b)
    base.append(f'<polygon points="{pts(A, B, C, D)}" fill="#ffffff" fill-opacity="0.045" stroke="#ffffff" stroke-opacity="0.07" stroke-width="0.6"/>')
    lv = level(grid[(i, j)])
    if lv:
        h = HEIGHT[lv]
        t = TOP[lv]
        A2, B2, C2, D2 = (A[0], A[1] - h), (B[0], B[1] - h), (C[0], C[1] - h), (D[0], D[1] - h)
        f = order[(i, j)] * DT / T
        anim = f'<animate attributeName="opacity" dur="{T:.2f}s" repeatCount="indefinite" values="1;1;0;0;1" keyTimes="0;{f:.4f};{min(f + 0.004, 0.99):.4f};0.996;1"/>'
        blocks.append(f'<g>{anim}<polygon points="{pts(D2, C2, C, D)}" fill="{shade(t, 0.55)}"/><polygon points="{pts(B2, C2, C, B)}" fill="{shade(t, 0.78)}"/><polygon points="{pts(A2, B2, C2, D2)}" fill="{t}"/></g>')
out += base
out += blocks


def centre(c):
    x, y = P(*c)
    return x, y + b


cx0, cy0 = centre(route[0])
d = "M0,0"
px, py = cx0, cy0
for c in route[1:]:
    x, y = centre(c)
    d += f" l{x - px:.1f},{y - py:.1f}"
    px, py = x, y
out.append(f'<defs><path id="route" d="{d}"/></defs>')


def cube(cx, cy, col, s=0.62, hgt=10):
    sa, sb = a * s, b * s
    top = [(cx, cy - hgt - sb), (cx + sa, cy - hgt), (cx, cy - hgt + sb), (cx - sa, cy - hgt)]
    left = [(cx - sa, cy - hgt), (cx, cy - hgt + sb), (cx, cy + sb), (cx - sa, cy)]
    right = [(cx + sa, cy - hgt), (cx, cy - hgt + sb), (cx, cy + sb), (cx + sa, cy)]
    return (f'<polygon points="{pts(*left)}" fill="{shade(col, 0.55)}"/><polygon points="{pts(*right)}" fill="{shade(col, 0.78)}"/>'
            f'<polygon points="{pts(*top)}" fill="{col}"/>')


SEG = 9
for k in range(SEG - 1, -1, -1):
    col = "#b6ff3b" if k == 0 else "#7fe03a"
    op = 1.0 if k == 0 else max(0.35, 0.92 - k * 0.07)
    out.append(f'<g opacity="{op:.2f}">{cube(cx0, cy0, col, 0.7 if k == 0 else 0.6)}'
               f'<animateMotion dur="{T:.2f}s" begin="{k * DT * 1.25:.3f}s" repeatCount="indefinite"><mpath href="#route"/></animateMotion></g>')
out.append("</svg>")
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write("\n".join(out))
print("ok", W, H, "weeks", NW, "route", N, "loop", f"{T:.1f}s", "size", len("\n".join(out)))
