"""Build the profile's stat SVGs from GitHub data.

Run from the repo root (needs the GitHub CLI, logged in as jiahui-1101):
    python scripts/build_stats.py
Then commit the files in assets/ yourself.
"""
import json
import subprocess
from datetime import date

USER = "jiahui-1101"
# Cloud-pink palette: Mountbatten Pink, Silver Pink, Almond, Taupe Gray, Old Lavender, peach, black, white
BG, CARD, LINE, TEXT, MUTED = "#fbf8f6", "#ffffff", "#e8dedb", "#1d1a1b", "#7d7478"
LIME, GREEN, AMBER = "#836871", "#a37e84", "#e9a988"
FONT = "font-family='Segoe UI, Inter, -apple-system, Helvetica, Arial, sans-serif'"

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  repositories(ownerAffiliations:OWNER, first:100, privacy:PUBLIC){ totalCount nodes{
    stargazerCount isFork
    languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } }
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } } } }
"""


def fetch():
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={USER}"],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout
    return json.loads(out)["data"]["user"]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def stats_card(u):
    repos = u["repositories"]
    cc = u["contributionsCollection"]
    items = [
        ("Contributions (last year)", cc["contributionCalendar"]["totalContributions"], LIME),
        ("Commits (last year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"], GREEN),
        ("Pull requests", cc["totalPullRequestContributions"], AMBER),
        ("Public repositories", repos["totalCount"], "#917f88"),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"]), "#cdadab"),
        ("Followers", u["followers"]["totalCount"], "#1d1a1b"),
    ]
    w, h = 495, 200
    rows = []
    for i, (label, value, color) in enumerate(items):
        col, row = i % 2, i // 2
        x, y = 24 + col * 236, 70 + row * 42
        rows.append(f"<circle cx='{x + 5}' cy='{y - 5}' r='5' fill='{color}'/>"
                    f"<text x='{x + 18}' y='{y}' fill='{MUTED}' font-size='13'>{label}</text>"
                    f"<text x='{x + 218}' y='{y}' fill='{TEXT}' font-size='15' font-weight='700' text-anchor='end'>{value}</text>")
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' {FONT}>"
            f"<rect x='.5' y='.5' width='{w - 1}' height='{h - 1}' rx='14' fill='{BG}' stroke='{LINE}'/>"
            f"<text x='24' y='38' fill='{LIME}' font-size='18' font-weight='700'>Wong Jia Hui’s GitHub</text>"
            f"<text x='{w - 24}' y='38' fill='{MUTED}' font-size='11' text-anchor='end'>updated {date.today():%d %b %Y}</text>"
            + "".join(rows) + "</svg>")


def languages_card(u):
    totals = {}
    for r in u["repositories"]["nodes"]:
        if r["isFork"]:
            continue
        for e in r["languages"]["edges"]:
            n = e["node"]
            t = totals.setdefault(n["name"], [0, n["color"] or "#888"])
            t[0] += e["size"]
    top = sorted(totals.items(), key=lambda kv: -kv[1][0])[:8]
    whole = sum(v[0] for _, v in top) or 1
    w, h = 495, 200
    bar, x = [], 24
    for name, (size, color) in top:
        bw = size / whole * (w - 48)
        bar.append(f"<rect x='{x:.1f}' y='56' width='{max(bw, 1):.1f}' height='12' fill='{color}'/>")
        x += bw
    legend = []
    for i, (name, (size, color)) in enumerate(top):
        col, row = i % 2, i // 2
        lx, ly = 24 + col * 236, 100 + row * 26
        legend.append(f"<circle cx='{lx + 5}' cy='{ly - 4}' r='5' fill='{color}'/>"
                      f"<text x='{lx + 16}' y='{ly}' fill='{TEXT}' font-size='13'>{esc(name)}</text>"
                      f"<text x='{lx + 218}' y='{ly}' fill='{MUTED}' font-size='13' text-anchor='end'>{size / whole * 100:.1f}%</text>")
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' {FONT}>"
            f"<rect x='.5' y='.5' width='{w - 1}' height='{h - 1}' rx='14' fill='{BG}' stroke='{LINE}'/>"
            f"<text x='24' y='38' fill='{LIME}' font-size='18' font-weight='700'>Languages by code size</text>"
            f"<clipPath id='c'><rect x='24' y='56' width='{w - 48}' height='12' rx='6'/></clipPath><g clip-path='url(#c)'>"
            + "".join(bar) + "</g>" + "".join(legend) + "</svg>")


def activity_card(u):
    days = [d for wk in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in wk["contributionDays"]]
    weeks = [sum(d["contributionCount"] for d in days[i:i + 7]) for i in range(0, len(days), 7)]
    w, h, pad, top, bottom = 1000, 260, 50, 60, 40
    peak = max(weeks) or 1
    step = (w - 2 * pad) / max(len(weeks) - 1, 1)
    pts = [(pad + i * step, h - bottom - v / peak * (h - top - bottom)) for i, v in enumerate(weeks)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pad},{h - bottom} {line} {pts[-1][0]:.1f},{h - bottom}"
    grid = "".join(f"<line x1='{pad}' x2='{w - pad}' y1='{y}' y2='{y}' stroke='{LINE}'/>"
                   for y in (top, (top + h - bottom) / 2, h - bottom))
    months, seen = [], set()
    for i in range(0, len(days), 7):
        d = date.fromisoformat(days[i]["date"])
        key = (d.year, d.month)
        if key not in seen and d.day <= 7:
            seen.add(key)
            months.append(f"<text x='{pad + i // 7 * step:.1f}' y='{h - 14}' fill='{MUTED}' font-size='12' text-anchor='middle'>{d:%b}</text>")
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' {FONT}>"
            f"<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{GREEN}' stop-opacity='.45'/>"
            f"<stop offset='1' stop-color='{GREEN}' stop-opacity='0'/></linearGradient>"
            f"<linearGradient id='l' x1='0' x2='1'><stop offset='0' stop-color='{GREEN}'/><stop offset='.6' stop-color='{LIME}'/><stop offset='1' stop-color='{AMBER}'/></linearGradient></defs>"
            f"<rect x='.5' y='.5' width='{w - 1}' height='{h - 1}' rx='14' fill='{BG}' stroke='{LINE}'/>{grid}"
            f"<text x='{pad}' y='36' fill='{LIME}' font-size='18' font-weight='700'>Weekly contributions · last 12 months</text>"
            f"<text x='{w - pad}' y='36' fill='{MUTED}' font-size='13' text-anchor='end'>{total} contributions · peak week {peak}</text>"
            f"<polygon points='{area}' fill='url(#g)'/><polyline points='{line}' fill='none' stroke='url(#l)' stroke-width='3' stroke-linejoin='round'/>"
            + "".join(months) + "</svg>")


if __name__ == "__main__":
    data = fetch()
    for name, svg in (("stats", stats_card(data)), ("languages", languages_card(data)), ("activity", activity_card(data))):
        with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"assets/{name}.svg")
