#!/usr/bin/env python3
"""Generate assets/stats.svg: a browser-window style GitHub stats card (transparent background)."""
import datetime
import json
import os
import sys
import urllib.request

USER = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "MOH-SSIN"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/stats.svg"
HIDE = {"Makefile", "CMake", "Shell", "GLSL", "Batchfile"}
COLORS = {
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "C": "#9aa4af", "C++": "#f34b7d", "HTML": "#e34c26",
    "CSS": "#a371f7", "PHP": "#7a86b8", "Python": "#4b8bbe", "Java": "#b07219", "Dockerfile": "#4aa3c2",
    "PLpgSQL": "#4a90c8", "SCSS": "#c6538c", "Vue": "#41b883", "Blade": "#f7523f",
}
ACCENT, TXT, DIM = "#7df9ff", "#e6edf3", "#8b949e"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def api(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


user = api(f"https://api.github.com/users/{USER}")
repos, page = [], 1
while True:
    chunk = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
    repos += chunk
    if len(chunk) < 100:
        break
    page += 1
stars = sum(r["stargazers_count"] for r in repos)
langs = {}
for r in repos:
    if r["fork"]:
        continue
    for k, v in api(r["languages_url"]).items():
        if k not in HIDE:
            langs[k] = langs.get(k, 0) + v
total_l = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]

q = json.dumps({"query": 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}', "variables": {"u": USER}}).encode()
contribs = api("https://api.github.com/graphql", q)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

tiles = [("Contributions", contribs, "last 12 months"), ("Public repos", user["public_repos"], "open source"), ("Stars earned", stars, "across repos"), ("Followers", user["followers"], "on GitHub")]

W, H = 1000, 430
P = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub stats for {USER}: {contribs} contributions, {user["public_repos"]} public repos, {stars} stars, {user["followers"]} followers, top languages {", ".join(k for k, _ in top)}">',
    '<defs>',
    '<linearGradient id="win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0.06"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.015"/></linearGradient>',
    f'<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset="0.5" stop-color="{ACCENT}" stop-opacity="0.8"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient>',
    f'<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0.13"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>',
    f'<clipPath id="clip"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14"/></clipPath>',
    '</defs>',
    f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="url(#win)" stroke="#30363d"/>',
    '<g clip-path="url(#clip)">',
    f'<ellipse cx="800" cy="110" rx="330" ry="170" fill="url(#glow)"/>',
    # title bar
    f'<rect x="1" y="1" width="{W - 2}" height="46" fill="#ffffff" fill-opacity="0.04"/>',
    f'<line x1="1" y1="47" x2="{W - 1}" y2="47" stroke="#30363d"/>',
]
for k, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
    P.append(f'<circle cx="{26 + k * 22}" cy="24" r="6.5" fill="{c}"/>')
# address bar
P += [
    f'<rect x="130" y="9" width="560" height="30" rx="15" fill="#000000" fill-opacity="0.35" stroke="#30363d"/>',
    f'<rect x="150" y="21" width="9" height="7" rx="1.5" fill="{ACCENT}"/>',
    f'<path d="M151.5 21v-2.5a3 3 0 0 1 6 0V21" fill="none" stroke="{ACCENT}" stroke-width="1.4"/>',
    f'<text x="172" y="29" font-family="{MONO}" font-size="13" fill="{DIM}"><tspan fill="{ACCENT}">https</tspan>://github.com/<tspan fill="{TXT}">{USER}</tspan></text>',
    f'<text x="{W - 30}" y="29" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">updated {datetime.date.today().isoformat()}</text>',
    # page header
    f'<text x="40" y="92" font-family="{MONO}" font-size="20" font-weight="700" fill="{ACCENT}">&lt;{USER} /&gt;</text>',
    f'<text x="{W - 40}" y="92" text-anchor="end" font-family="{MONO}" font-size="13" fill="{DIM}">overview   languages   activity</text>',
    f'<line x1="40" y1="108" x2="{W - 40}" y2="108" stroke="#30363d"/>',
    f'<rect x="0" y="107" width="260" height="2" fill="url(#bar)"><animate attributeName="x" values="-260;1000" dur="6s" repeatCount="indefinite"/></rect>',
]
# tiles
tw, th, gx, gy, x0, y0 = 210, 128, 20, 20, 40, 132
for i, (label, val, sub) in enumerate(tiles):
    x = x0 + (i % 2) * (tw + gx)
    y = y0 + (i // 2) * (th + gy)
    P += [
        f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="12" fill="#ffffff" fill-opacity="0.035" stroke="#30363d"/>',
        f'<text x="{x + 20}" y="{y + 30}" font-family="{SANS}" font-size="13" fill="{DIM}">{label}</text>',
        f'<text x="{x + 20}" y="{y + 80}" font-family="{SANS}" font-size="44" font-weight="800" fill="#ffffff" opacity="1">{val:,}'
        f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{0.05 * i + 0.02:.2f};{0.05 * i + 0.12:.2f};1" dur="6s" fill="freeze"/></text>',
        f'<text x="{x + 20}" y="{y + 106}" font-family="{MONO}" font-size="11.5" fill="{ACCENT}" fill-opacity="0.85">{sub}</text>',
    ]
# languages
lx, ly = 530, 140
P.append(f'<text x="{lx}" y="{ly}" font-family="{SANS}" font-size="13" fill="{DIM}">Top languages</text>')
bar_w = 250
for i, (name, size) in enumerate(top):
    pct = size / total_l * 100
    y = ly + 34 + i * 42
    col = COLORS.get(name, "#8b949e")
    w = max(4, bar_w * pct / 100 * (100 / max(p for _, p in [(0, top[0][1] / total_l * 100)])))
    w = bar_w * (size / top[0][1])
    P += [
        f'<circle cx="{lx + 5}" cy="{y - 5}" r="5" fill="{col}"/>',
        f'<text x="{lx + 20}" y="{y}" font-family="{SANS}" font-size="14" fill="{TXT}">{name}</text>',
        f'<rect x="{lx + 130}" y="{y - 10}" width="{bar_w}" height="8" rx="4" fill="#ffffff" fill-opacity="0.07"/>',
        f'<rect x="{lx + 130}" y="{y - 10}" width="{w:.1f}" height="8" rx="4" fill="{col}">'
        f'<animate attributeName="width" values="0;0;{w:.1f}" keyTimes="0;{0.04 * i + 0.05:.2f};{0.04 * i + 0.25:.2f}" dur="6s" fill="freeze"/></rect>',
        f'<text x="{lx + 130 + bar_w + 14}" y="{y}" font-family="{MONO}" font-size="12.5" fill="{DIM}">{pct:.1f}%</text>',
    ]
P += ['</g>', '</svg>']
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write("\n".join(P))
print("ok", contribs, user["public_repos"], stars, user["followers"], [(k, round(v / total_l * 100, 1)) for k, v in top])
