#!/usr/bin/env python3
"""Isometric 3D contribution graph (cyan theme, transparent background). Pure SVG, no animation."""
import json, os, sys, urllib.request

USER = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "MOH-SSIN"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/graph3d.svg"

query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
         "weeks{contributionDays{contributionCount weekday}}}}}}")
req = urllib.request.Request("https://api.github.com/graphql",
                             data=json.dumps({"query": query, "variables": {"u": USER}}).encode(),
                             headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "graph3d"})
cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks, total = cal["weeks"], cal["totalContributions"]

NW = len(weeks)
grid = {}
for i, w in enumerate(weeks):
    for d in w["contributionDays"]:
        grid[(i, d["weekday"])] = d["contributionCount"]

a, b = 14.0, 7.0
MAXH = 34
vals = sorted(v for v in grid.values() if v > 0)
peak = max(vals) if vals else 1


def level(v):
    if v <= 0 or not vals:
        return 0
    r = vals.index(v) / max(1, len(vals) - 1)
    return 1 if r < 0.25 else 2 if r < 0.5 else 3 if r < 0.75 else 4


TOP = {1: "#1d7480", 2: "#2aa3b3", 3: "#55d6e6", 4: "#a8f6ff"}


def height(v):
    return 4 + (MAXH - 4) * (v / peak) ** 0.6


def shade(hexc, f):
    h = hexc.lstrip("#")
    r, g, bl = (int(h[k:k + 2], 16) for k in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(bl * f))


PAD = 24
W = int((NW + 7) * a + 2 * PAD)
H = int((NW + 7) * b + MAXH + 2 * PAD + 44)
ox = PAD + 7 * a
oy = PAD + MAXH + 6
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def P(i, j):
    return ox + (i - j) * a, oy + (i + j) * b


def pts(*p):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="3D view of my GitHub contributions: {total} in the last year">']
for (i, j) in sorted(grid, key=lambda c: (c[0] + c[1], c[0])):
    x, y = P(i, j)
    A, B, C, D = (x, y), (x + a, y + b), (x, y + 2 * b), (x - a, y + b)
    v = grid[(i, j)]
    out.append(f'<polygon points="{pts(A, B, C, D)}" fill="#ffffff" fill-opacity="0.045" stroke="#ffffff" stroke-opacity="0.07" stroke-width="0.6"/>')
    lv = level(v)
    if lv:
        h = height(v)
        t = TOP[lv]
        A2, B2, C2, D2 = (A[0], A[1] - h), (B[0], B[1] - h), (C[0], C[1] - h), (D[0], D[1] - h)
        out.append(f'<polygon points="{pts(D2, C2, C, D)}" fill="{shade(t, 0.55)}"/>'
                   f'<polygon points="{pts(B2, C2, C, B)}" fill="{shade(t, 0.78)}"/>'
                   f'<polygon points="{pts(A2, B2, C2, D2)}" fill="{t}"/>')

# caption + legend
ty = H - 22
out.append(f'<text x="{PAD + 6}" y="{ty}" font-family="{MONO}" font-size="15" fill="#e6edf3"><tspan fill="#7df9ff" font-weight="700">{total}</tspan> contributions in the last year</text>')
lx = W - PAD - 200
out.append(f'<text x="{lx - 8}" y="{ty}" text-anchor="end" font-family="{MONO}" font-size="12" fill="#8b949e">Less</text>')
for n, col in enumerate(["#ffffff0f"] + [TOP[k] for k in (1, 2, 3, 4)]):
    out.append(f'<rect x="{lx + n * 22}" y="{ty - 12}" width="14" height="14" rx="3" fill="{col}"/>')
out.append(f'<text x="{lx + 5 * 22 + 4}" y="{ty}" font-family="{MONO}" font-size="12" fill="#8b949e">More</text>')
out.append("</svg>")
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write("\n".join(out))
print("ok", W, H, "total", total, "size", len("\n".join(out)))
