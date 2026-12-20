"""Generate a self-contained, script-free profile animation."""
from datetime import timedelta

WEEKS = 53
ROWS = 7
PITCH = 17
LEFT, TOP = 48, 88
TAIL = 8


def route(columns):
    """Find a short left-to-right sweep without doubling back over the tail.

    At each column, choose entry and exit rows bracketing every active day.
    Keep the least vertical travel for each possible exit.
    """
    paths = {y: (0, [y]) for y in range(ROWS)}
    for active in columns:
        choices = {}
        for end in range(ROWS):
            options = [(cost + abs(end - start), rows + [end])
                       for start, (cost, rows) in paths.items()
                       if all(min(start, end) <= day <= max(start, end) for day in active)]
            if options:
                choices[end] = min(options)
        paths = choices
    _, rows = min(paths.values())
    path = [(-1, rows[0])]
    for x, (start, end) in enumerate(zip(rows, rows[1:])):
        step = 1 if end >= start else -1
        path.extend((x, y) for y in range(start, end + step, step))
    path.extend((x, rows[-1]) for x in range(len(columns), len(columns) + TAIL + 4))
    return path


def render(today, counts, *, still=False):
    # Columns begin on Sunday. Leave future days blank in the final column.
    first = today - timedelta(days=7 * (WEEKS - 1) + (today.weekday() + 1) % 7)
    cells = {}
    columns = [set() for _ in range(WEEKS)]
    for i in range((today - first).days + 1):
        day = first + timedelta(days=i)
        x, y = divmod(i, ROWS)
        cells[x, y] = counts.get(day, 0)
        if cells[x, y]:
            columns[x].add(y)

    path = route(columns)
    steps = len(path) + 16
    seconds = steps * 0.098
    colors = ("#2b1a22", "#852038", "#bd1834", "#ee2b43", "#ff7374")
    frames = []
    eaten = {}
    for i, (x, y) in enumerate(path):
        if cells.get((x, y)):
            eaten[x, y] = i
        if 0 < i < len(path) - 1:
            # CSS interpolates straight runs at a constant speed.
            if (path[i-1][0] == x == path[i+1][0] or
                    path[i-1][1] == y == path[i+1][1]):
                continue
        frames.append(f"{100*i/steps:.4f}%{{transform:translate({LEFT+x*PITCH}px,{TOP+y*PITCH}px)}}")
    frames.append(f"100%{{transform:translate({LEFT+path[-1][0]*PITCH}px,{TOP+path[-1][1]*PITCH}px)}}")
    styles = ["@keyframes crawl{" + "".join(frames) + "}",
              f".piece{{animation:crawl {seconds:.3f}s linear infinite both}}"]
    grid = []
    for (x, y), count in cells.items():
        px, py = LEFT + x*PITCH - 6, TOP + y*PITCH - 6
        grid.append(f'<rect x="{px}" y="{py}" width="12" height="12" rx="3" fill="{colors[0]}"/>')
        if not count:
            continue
        level = 1 + (count >= 3) + (count >= 6) + (count >= 10)
        tick = eaten[x, y]
        t = 100*tick/steps
        styles.append(f"@keyframes eat{tick}{{0%,{t-.12:.4f}%{{opacity:1}}"
                      f"{t:.4f}%,{100*(len(path)-1)/steps:.4f}%{{opacity:0}}100%{{opacity:1}}}}")
        grid.append(f'<rect class="food" x="{px}" y="{py}" width="12" height="12" rx="3" '
                    f'fill="{colors[level]}" style="animation:eat{tick} {seconds:.3f}s linear infinite"/>')
    styles.append("@media (prefers-reduced-motion:reduce){.piece,.food{animation:none!important}}")
    legend = "".join(f'<rect x="{801+i*18}" y="34" width="13" height="13" rx="3" fill="{c}"/>'
                     for i, c in enumerate(colors))
    pieces = []
    for i in range(TAIL, -1, -1):
        size = 14 - i * .85
        color = ("#fffaf6", "#ffe0dc", "#ffb9b6", "#ff8c92", "#ff6977",
                 "#ff4158", "#ef233f", "#c01839", "#922135")[i]
        shape = f'<rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" rx="4" fill="{color}"/>'
        if i == 0:
            shape = ('<rect x="-8" y="-8" width="16" height="16" rx="5" fill="#fff8f4" stroke="#ff394e" stroke-width="2"/>'
                     '<path d="M-5-3L-1 1Q-5 5-5-3M5-3L1 1Q5 5 5-3" fill="#180a11"/>')
        x, y = path[12-i]
        pieces.append(f'<g class="piece" transform="translate({LEFT+x*PITCH} {TOP+y*PITCH})" '
                      f'style="animation-delay:{.098*(i-12):.3f}s">{shape}</g>')
    if still:
        styles.clear()
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="980" height="230" viewBox="0 0 980 230" font-family="Segoe UI,Arial,sans-serif">
<title>Contribution snake · {len(eaten)} active days from {first} through {today}</title>
<defs>
<linearGradient id="bg" x2="1" y2=".3"><stop stop-color="#350b16"/><stop offset=".44" stop-color="#100c12"/><stop offset=".83" stop-color="#0d0b10"/><stop offset="1" stop-color="#240a13"/></linearGradient>
<clipPath id="panel"><rect x="1" y="1" width="978" height="228" rx="18"/></clipPath>
<clipPath id="track"><rect x="19" y="74" width="942" height="134"/></clipPath>
<style>{''.join(styles)}</style>
</defs>
<g clip-path="url(#panel)">
<rect width="980" height="230" fill="url(#bg)"/>
<path d="M980 0L855 15M980 0L878 64M980 0L925 78M980 0L963 116M944 0Q946 4 950 4Q952 12 958 14Q962 13 965 21Q970 20 976 27M901 0Q903 9 912 8Q917 25 928 33Q936 30 944 51Q957 43 970 68" stroke="#ff5069" opacity=".23" fill="none" stroke-width="1.5"/>
<path d="M34 40h30" stroke="#ff3546" stroke-width="6"/>
<text x="78" y="49" font-size="26" font-weight="700" fill="#fff5f2">Contribution snake</text>
<g fill="#ffd5da" font-size="17"><text x="752" y="47">Less</text>{legend}<text x="898" y="47">More</text></g>
{''.join(grid)}
<g clip-path="url(#track)">{''.join(pieces)}</g>
</g>
<rect x="1" y="1" width="978" height="228" rx="18" stroke="#702030" fill="none" stroke-width="1.6"/>
</svg>
"""
