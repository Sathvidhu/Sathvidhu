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


def chart(today):
    calendar = Calendar()
    calendar.feed(get(f"https://github.com/users/{OWNER}/contributions"))
    dates = [today - timedelta(days=i) for i in range(30, 0, -1)]
    # Fail closed if GitHub changes its markup or omits a date.
    values = [calendar.counts[calendar.days[d.isoformat()]] for d in dates]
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


def releases():
    labels = {"Sathvidhu-Mark-Me-Releases": "Mark Me", "Livora-Downloads": "Livora",
              "invoice-app": "Invoice App", "todo-app": "Task Manager", "Mini-Project": "Smart Study Planner"}
    projects = json.loads(get(f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100"))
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
    readme = Path("README.md")
    start, end = "<!-- releases:start -->", "<!-- releases:end -->"
    before, block = readme.read_text(encoding="utf-8").split(start)
    _, after = block.split(end)
    graph = chart(datetime.now(timezone.utc).date())
    content = before + start + "\n" + releases() + "\n" + end + after
    Path("assets/activity.svg").write_text(graph, encoding="utf-8", newline="\n")
    readme.write_text(content, encoding="utf-8", newline="\n")
