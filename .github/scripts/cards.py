"""Gera os cards de stats, linguagens e streak do README em SVG (tema ciano/roxo)."""
import json, os, sys, urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "lukinhapdm")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"
BG, CY, PU, TX, MU, LN = "#0A0A0F", "#22D3EE", "#8B5CF6", "#C9D1D9", "#8B949E", "#21262D"
FONT = "font-family:'Segoe UI',Ubuntu,Sans-Serif"

Q = """query($u:String!){user(login:$u){
 followers{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  totalIssueContributions restrictedContributionsCount
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": Q, "variables": {"u": USER}}).encode(),
        {"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        sys.exit(data["errors"])
    return data["data"]["user"]


def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{{FONT}}}.t{{fill:{CY};font-size:18px;font-weight:600}}'
            f'.l{{fill:{TX};font-size:14px}}.v{{fill:{CY};font-size:14px;font-weight:700}}'
            f'.m{{fill:{MU};font-size:12px}}</style>'
            f'<rect width="{w}" height="{h}" rx="10" fill="{BG}"/>'
            + (f'<text x="25" y="35" class="t">{title}</text>' if title else "") + body + "</svg>")


def stats(u):
    c = u["contributionsCollection"]
    rows = [
        ("Contributions (last year)", c["contributionCalendar"]["totalContributions"]),
        ("Commits (last year)", c["totalCommitContributions"] + c["restrictedContributionsCount"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Issues", c["totalIssueContributions"]),
        ("Stars earned", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
        ("Repositories", u["repositories"]["totalCount"]),
    ]
    body = "".join(
        f'<circle cx="31" cy="{y - 5}" r="4" fill="{PU}"/><text x="45" y="{y}" class="l">{k}</text>'
        f'<text x="370" y="{y}" class="v" text-anchor="end">{v}</text>'
        for (k, v), y in zip(rows, range(68, 400, 24)))
    return card(395, 205, "GitHub Stats", body)


def langs(u):
    tot = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]
            tot.setdefault(n["name"], [0, n["color"] or MU])[0] += e["size"]
    top = sorted(tot.items(), key=lambda x: -x[1][0])[:8]
    s = sum(v[0] for _, v in top) or 1
    body, x = '<clipPath id="b"><rect x="25" y="52" width="295" height="8" rx="4"/></clipPath><g clip-path="url(#b)">', 25.0
    for _, (sz, col) in top:
        w = 295 * sz / s
        body += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="8" fill="{col}"/>'
        x += w
    body += "</g>"
    for i, (n, (sz, col)) in enumerate(top):
        cx, cy = 25 + (i % 2) * 150, 88 + (i // 2) * 26
        body += (f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{col}"/>'
                 f'<text x="{cx + 16}" y="{cy}" class="l">{n} <tspan class="m">{100 * sz / s:.1f}%</tspan></text>')
    return card(345, 205, "Most Used Languages", body)


def fmt(d):
    return date.fromisoformat(d).strftime("%b %-d")


def streak(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best, run, start, bs, be = 0, 0, None, None, None
    for d in days:
        if d["contributionCount"]:
            run, start = run + 1, start if run else d["date"]
            if run > best:
                best, bs, be = run, start, d["date"]
        else:
            run = 0
    i = len(days) - 1
    if i >= 0 and not days[i]["contributionCount"]:
        i -= 1  # hoje ainda sem contribuição não quebra o streak
    cur, end = 0, days[i]["date"] if i >= 0 else None
    while i >= 0 and days[i]["contributionCount"]:
        cur, i = cur + 1, i - 1
    cs = days[i + 1]["date"] if cur else None
    rng = lambda a, b: f"{fmt(a)} - {fmt(b)}" if a else "-"
    col = lambda x, n, lab, sub, cls="l": (
        f'<text x="{x}" y="105" class="v" style="font-size:28px" text-anchor="middle">{n}</text>'
        f'<text x="{x}" y="140" class="{cls}" text-anchor="middle">{lab}</text>'
        f'<text x="{x}" y="165" class="m" text-anchor="middle">{sub}</text>')
    body = (f'<line x1="165" y1="30" x2="165" y2="175" stroke="{LN}"/><line x1="330" y1="30" x2="330" y2="175" stroke="{LN}"/>'
            f'<circle cx="247.5" cy="88" r="32" fill="none" stroke="{PU}" stroke-width="5"/>'
            + col(82.5, cal["totalContributions"], "Contributions", "Last year")
            + col(247.5, cur, "Current Streak", rng(cs, end), "l\" style=\"fill:" + PU + ";font-weight:700")
            + col(412.5, best, "Longest Streak", rng(bs, be)))
    return card(495, 205, "", body)


if __name__ == "__main__":
    u = fetch() if os.environ.get("GH_TOKEN") else json.load(open(os.environ["MOCK"]))
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("stats", stats), ("langs", langs), ("streak", streak)):
        open(f"{OUT}/{name}.svg", "w").write(fn(u))
