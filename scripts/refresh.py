"""Rebuild public profile assets. No project credentials or writes."""
from html import escape
import json
import os
import re
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

OWNER = "Sathvidhu"


def get(url):
    headers = {"User-Agent": "Sathvidhu-profile"}
    if url.startswith("https://api.github.com/") and os.getenv("PROFILE_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["PROFILE_TOKEN"]
    with urlopen(Request(url, headers=headers), timeout=25) as response:
        return response.read().decode()


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields:
            self.days[fields["data-date"]] = fields["id"]
        if tag == "tool-tip":
            self.target = fields.get("for")

    def handle_data(self, value):
        match = re.match(r"(No|[\d,]+) contributions? on ", value.strip())
        if self.target and match:
            count = match[1].replace(",", "")
            self.counts[self.target] = 0 if count == "No" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None


def history(today, joined):
    counts = {}
    for year in range(joined.year, today.year + 1):
        calendar = Calendar()
        calendar.feed(get(f"https://github.com/users/{OWNER}/contributions"
                          f"?from={year}-01-01&to={year}-12-31"))
        for key, element in calendar.days.items():
            day = datetime.strptime(key, "%Y-%m-%d").date()
            if joined <= day <= today and day.year == year:
                counts[day] = calendar.counts[element]
    # Never publish an incomplete calendar as an apparent break in a streak.
    if len(counts) != (today - joined).days + 1:
        raise ValueError("Incomplete public contribution calendar")
    return counts


def streaks(values):
    """Oldest first, including today's partial count."""
    run = best = 0
    for n in values[:-1]:
        run = run + 1 if n else 0
        best = max(best, run)
    if values[-1]:
        run += 1
    return run, max(best, run)


def card(title, icon, number, subtitle, metrics, description):
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="414" height="234" viewBox="0 0 414 234" font-family="Segoe UI,Arial,sans-serif">
<title>{description}</title>
<defs>
<linearGradient id="bg" x2="1" y2=".4"><stop stop-color="#0c0b10"/><stop offset=".55" stop-color="#170c12"/><stop offset="1" stop-color="#380c18"/></linearGradient>
<linearGradient id="red" x2=".3" y2="1"><stop stop-color="#ff7278"/><stop offset="1" stop-color="#e81137"/></linearGradient>
<pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><circle cx="2" cy="2" r="1.4" fill="#0b0409" opacity=".48"/></pattern>
<clipPath id="box"><rect x="3" y="4" width="408" height="226" rx="16"/></clipPath>
</defs>
<g clip-path="url(#box)">
<rect width="414" height="234" fill="url(#bg)"/>
<path d="M410 0H304L198 160H410Z" fill="url(#dots)"/>
<g transform="translate(412 4) scale(-1 1)" fill="none" stroke="#e2485c" stroke-width="1.1" opacity=".38">
<path d="M0 0L216 31M0 0L196 84M0 0L158 158M0 0L60 160M0 0L12 160M56 0Q55 4 51 7Q50 16 46 20Q37 23 33 33Q19 32 16 43Q8 39 4 47M115 0Q110 10 104 15Q97 32 88 38Q75 41 66 66Q40 63 34 91Q12 88 7 100M186 0Q179 20 167 24Q158 47 143 61Q124 69 105 105Q66 101 55 147Q31 142 12 157"/>
</g>
<path d="M26 27h5v18h-5zm8 0h2v18h-2z" fill="#ff4254" transform="skewX(-14) translate(9)"/>
<text x="47" y="43" font-size="20" fill="#fff3f3" font-weight="700">{title}</text>
<g transform="translate(325 87)">{icon}</g>
<text x="24" y="109" font-size="54" font-weight="700" letter-spacing="-2" fill="#fff">{number}</text>
<text x="26" y="138" font-size="15" fill="#ff9ba4">{subtitle}</text>
<path d="M3 158H411V230H3Z" fill="#100d12"/>
<path d="M3 158H411M139 174v40M275 174v40" stroke="#51212e"/>
</g>
<rect x="3" y="4" width="408" height="226" rx="16" fill="none" stroke="#782336" stroke-width="1.4"/>"""]
    for x, (value, label) in zip((71, 207, 343), metrics):
        svg.append(f'<text x="{x}" y="191" text-anchor="middle" font-size="21" font-weight="700" fill="#ff6473">{value}</text>')
        svg.append(f'<text x="{x}" y="213" text-anchor="middle" font-size="14" fill="#e4d7dc">{label}</text>')
    return "\n".join(svg) + "\n</svg>\n"


def profile_cards(today, counts, projects):
    bars = """<g fill="url(#red)" stroke="#200818" stroke-width="3" transform="rotate(-8)">
<rect x="-40" y="4" width="21" height="34" rx="5"/>
<rect x="-11" y="-14" width="21" height="52" rx="5"/>
<rect x="18" y="-36" width="21" height="74" rx="5"/>
</g><path d="M-46-12L-20-34H-9M-20-43L-9-34L-20-23" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>"""
    flame = """<path d="M-4-53C11-20-25-21-22 3Q-34-5-30-20C-56 11-32 44 0 44C37 44 55 7 28-26Q31-7 18-4Q29-31-4-53Z" fill="url(#red)" stroke="#190911" stroke-width="3"/>
<path d="M0 38C-30 28-4 9 0-7Q17 4 11 16Q18 15 19 9Q25 31 0 38" fill="#ffe5d6"/>"""
    ordered = [counts[d] for d in sorted(counts)]
    current, best = streaks(ordered)
    year = ordered[-365:]
    total = sum(year)
    active = sum(n > 0 for n in year)
    stars = sum(p["stargazers_count"] for p in projects if not p["fork"])
    stats = card("GitHub statistics", bars, f"{total:,}", "Contributions in the last 365 days",
                 [(active, "Active days"), (len(projects), "Public repos"), (stars, "Stars earned")],
                 f"{total} contributions on {active} days in the past 365 days. Public repositories: {len(projects)}. Stars: {stars}.")
    def days(n):
        return f"{n} day" if n == 1 else f"{n} days"
    streak = card("Contribution streak", flame, days(current), "Current streak",
                  [(days(best), "Longest streak"), (sum(ordered[-7:]), "7-day total"),
                   (today.strftime("%d %b"), "Updated")],
                  f"Current streak {days(current)}, longest streak {days(best)} as of {today}")
    return stats, streak


def chart(today, counts):
    dates = [today - timedelta(days=i) for i in range(30, 0, -1)]
    values = [counts[d] for d in dates]
    ceiling = max(4, (max(values) + 3) // 4 * 4)
    points = [(64 + i * 30, 216 - 132 * v / ceiling) for i, v in enumerate(values)]
    line = " ".join(f"{x},{y:.1f}" for x, y in points)
    total = sum(values)
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="980" height="276" viewBox="0 0 980 276" font-family="Segoe UI,Arial,sans-serif">
<title>{total} contributions from {dates[0]} through {dates[-1]}</title>
<defs>
<linearGradient id="line"><stop stop-color="#ff344c"/><stop offset=".55" stop-color="#ff7b77"/><stop offset="1" stop-color="#ff374d"/></linearGradient>
<linearGradient id="area" x2="0" y2="1"><stop stop-color="#f21636" stop-opacity=".55"/><stop offset="1" stop-color="#f21636" stop-opacity=".04"/></linearGradient>
<linearGradient id="panel" x2=".93" y2=".38"><stop stop-color="#340d16"/><stop offset=".4" stop-color="#100d12"/><stop offset="1" stop-color="#0a0b10"/></linearGradient>
<clipPath id="card"><rect width="980" height="276" rx="18"/></clipPath>
<path id="web" stroke="#ff5361" stroke-width="1.3" fill="none" opacity=".32" d="M0 0L171 29M0 0L117 58M0 0L73 92M0 0L28 140M0 0L5 176M3 26Q5 22 10 23Q12 16 19 16Q20 10 28 9Q28 4 31 0M1 56Q7 50 11 55Q13 40 30 38Q33 27 50 25Q53 12 64 11Q66 4 72 0M2 87Q10 77 17 85Q23 64 47 59Q58 42 81 40Q85 20 107 18Q107 8 119 0M3 129Q12 112 25 125Q32 93 66 83Q80 57 116 57Q126 32 163 28Q162 9 176 0"/>
</defs>
<g clip-path="url(#card)">
<rect width="980" height="276" fill="url(#panel)"/>
<use href="#web" transform="translate(980 0) scale(-.72 .72)"/>
<path d="M34 37h29" stroke="#ff3546" stroke-width="6"/>
<text x="78" y="46" fill="#fff6f2" font-size="28" font-weight="700">{total} contributions</text>
<text x="852" y="46" text-anchor="end" fill="#ffa1a5" font-size="22" font-weight="600">{sum(v > 0 for v in values)} active days out of 30</text>
</g>
<rect x="1" y="1" width="978" height="274" rx="18" stroke="#60232c" fill="none" stroke-width="1.5"/>"""]
    for i in range(5):
        y = 216 - i * 33
        svg.append(f'<path d="M64 {y}h870" stroke="#39212a"/><text x="47" y="{y+6}" fill="#d2c3c8" font-size="17" text-anchor="end">{ceiling*i//4}</text>')
    svg.append(f'<polygon points="64,216 {line} 934,216" fill="url(#area)"/>')
    svg.append(f'<polyline points="{line}" fill="none" stroke="url(#line)" stroke-width="4.5" stroke-linejoin="round"/>')
    for i, (x, y) in enumerate(points):
        svg.append(f'<circle cx="{x}" cy="{y:.1f}" r="4" stroke="#bb1230" stroke-width="1.6" fill="#fff6f2"><title>{dates[i]} · {values[i]}</title></circle>')
        if i in (0, 6, 12, 18, 24, 29):
            svg.append(f'<text x="{x}" y="252" text-anchor="middle" fill="#d2c3c8" font-size="19">{dates[i]:%b %d}</text>')
    return "\n".join(svg) + "\n</svg>\n"


def release_card(label, published):
    name = escape(label if len(label) <= 24 else label[:23] + "…")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="414" height="94" viewBox="0 0 414 94" font-family="Segoe UI,Arial,sans-serif">
<title>{escape(label)} · {published:%d %b %Y}</title>
<defs>
<linearGradient id="panel"><stop stop-color="#360c18"/><stop offset=".45" stop-color="#140e14"/><stop offset="1" stop-color="#0d0c11"/></linearGradient>
</defs>
<rect x="3" y="4" width="408" height="86" rx="15" fill="url(#panel)" stroke="#692331"/>
<g transform="translate(20 23)">
<rect width="48" height="48" rx="13" fill="#49101f" stroke="#93263c"/>
<path d="M11 13L12 26L26 40L40 26L26 12Z" stroke="#ff5869" stroke-width="2.8" stroke-linejoin="round" fill="none"/>
<circle cx="19" cy="20" r="3" fill="#ffd7d6"/>
</g>
<text x="86" y="42" fill="#fff7f5" font-size="{16 if len(label) > 19 else 20}" font-weight="700">{name}</text>
<text x="86" y="66" fill="#ff9ba2" font-size="15">{published:%d %b %Y}</text>
<path d="M371 55l16-16m-15 0h15v15" fill="none" stroke="#ff6172" stroke-width="2.5" stroke-linecap="round"/>
</svg>
"""


def releases(projects):
    labels = {"Sathvidhu-Mark-Me-Releases": "Mark Me", "Livora-Downloads": "Livora",
              "invoice-app": "Invoice App", "todo-app": "Task Manager", "Mini-Project": "Smart Study Planner"}
    rows = []
    for repo in projects:
        name = repo["name"]
        if repo["private"] or repo["fork"] or repo["archived"] or name == OWNER:
            continue
        try:
            release = json.loads(get(f"https://api.github.com/repos/{OWNER}/{name}/releases/latest"))
        except HTTPError as error:
            if error.code != 404:
                raise
            continue
        published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
        label = labels.get(name, name.replace("-", " ").replace("_", " "))
        rows.append((published, name, label))
    if not rows:
        raise ValueError("No releases returned. Preserving previous list.")
    folder = Path("assets/releases")
    folder.mkdir(parents=True, exist_ok=True)
    cards = ['<p align="center">']
    for published, name, label in sorted(rows, reverse=True)[:4]:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise ValueError("Unexpected repository name")
        path = folder / f"{name}.svg"
        path.write_text(release_card(label, published), encoding="utf-8", newline="\n")
        cards.append(
            f'<a href="https://github.com/{OWNER}/{name}/releases/latest">'
            f'<img src="./{path.as_posix()}" width="414" alt="{escape(label)} · {published:%d %b %Y}"></a>'
        )
    return "\n".join(cards + ["</p>"])



if __name__ == "__main__":
    from snake import render
    from calendar_3d import render_calendar

    readme = Path("README.md")
    start, end = "<!-- releases:start -->", "<!-- releases:end -->"
    before, block = readme.read_text(encoding="utf-8").split(start)
    _, after = block.split(end)
    today = datetime.now(timezone.utc).date()
    user = json.loads(get(f"https://api.github.com/users/{OWNER}"))
    joined = datetime.fromisoformat(user["created_at"].replace("Z", "+00:00")).date()
    projects = []
    for page in range(1, 1 + (user["public_repos"] + 99) // 100):
        batch = json.loads(get(f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}"))
        projects.extend(p for p in batch if not p["private"])
    if len({p["name"] for p in projects}) != user["public_repos"]:
        raise ValueError("Incomplete public repository list")
    counts = history(today, joined)
    stats, streak = profile_cards(today, counts, projects)
    graph = chart(today, counts)
    desktop_grid = render_calendar(today, counts)
    mobile_grid = render_calendar(today, counts, mobile=True)
    snake = render(today, counts)
    still = render(today, counts, still=True)
    content = before + start + "\n" + releases(projects) + "\n" + end + after
    Path("assets/activity.svg").write_text(graph, encoding="utf-8", newline="\n")
    Path("assets/stats.svg").write_text(stats, encoding="utf-8", newline="\n")
    Path("assets/streak.svg").write_text(streak, encoding="utf-8", newline="\n")
    Path("assets/snake.svg").write_text(snake, encoding="utf-8", newline="\n")
    Path("assets/snake-still.svg").write_text(still, encoding="utf-8", newline="\n")
    Path("assets/calendar-3d.svg").write_text(desktop_grid, encoding="utf-8", newline="\n")
    Path("assets/calendar-3d-mobile.svg").write_text(mobile_grid, encoding="utf-8", newline="\n")
    readme.write_text(content, encoding="utf-8", newline="\n")
