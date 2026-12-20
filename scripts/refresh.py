"""Rebuild public profile assets. No project credentials or writes."""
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
<linearGradient id="line"><stop stop-color="#8fdcff"/><stop offset=".55" stop-color="#bc98ff"/><stop offset="1" stop-color="#ffac99"/></linearGradient>
<linearGradient id="area" x2="0" y2="1"><stop stop-color="#a681ff" stop-opacity=".55"/><stop offset="1" stop-color="#a681ff" stop-opacity=".04"/></linearGradient>
</defs>
<rect width="980" height="276" rx="18" fill="#11152f"/>
<text x="34" y="46" fill="#f5f2ff" font-size="26" font-weight="600">{total} contributions</text>
<text x="938" y="46" text-anchor="end" fill="#c6baff" font-size="20">30 days · {sum(v > 0 for v in values)} active</text>"""]
    for i in range(5):
        y = 216 - i * 33
        svg.append(f'<path d="M64 {y}h870" stroke="#303356"/><text x="47" y="{y+6}" fill="#c2c3dc" font-size="17" text-anchor="end">{ceiling*i//4}</text>')
    svg.append(f'<polygon points="64,216 {line} 934,216" fill="url(#area)"/>')
    svg.append(f'<polyline points="{line}" fill="none" stroke="url(#line)" stroke-width="4" stroke-linejoin="round"/>')
    for i, (x, y) in enumerate(points):
        svg.append(f'<circle cx="{x}" cy="{y:.1f}" r="3.5" fill="#faf7ff"><title>{dates[i]} · {values[i]}</title></circle>')
        if i in (0, 6, 12, 18, 24, 29):
            svg.append(f'<text x="{x}" y="252" text-anchor="middle" fill="#c2c3dc" font-size="18">{dates[i]:%b %d}</text>')
    return "\n".join(svg) + "\n</svg>\n"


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
        rows.append((published, f"**[{label}](https://github.com/{OWNER}/{name}/releases/latest)**　 ·　 {published:%d %b %Y}"))
    if not rows:
        raise ValueError("No releases returned. Preserving previous list.")
    return "\n\n".join(row for _, row in sorted(rows, reverse=True)[:4])


if __name__ == "__main__":
    readme = Path("README.md")
    start, end = "<!-- releases:start -->", "<!-- releases:end -->"
    before, block = readme.read_text(encoding="utf-8").split(start)
    _, after = block.split(end)
    graph = chart(datetime.now(timezone.utc).date())
    content = before + start + "\n" + releases() + "\n" + end + after
    Path("assets/activity.svg").write_text(graph, encoding="utf-8", newline="\n")
    readme.write_text(content, encoding="utf-8", newline="\n")
