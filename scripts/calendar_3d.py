"""Project 365 days of public calendar data onto a shaded 3D grid."""
from datetime import timedelta
from math import sqrt

# Top, shaded side and lit side. Match the profile's scarlet activity scale.
PALETTE = [
    ("#32232f", "#170f19", "#211720"),
    ("#ad2540", "#570b24", "#840f2a"),
    ("#ed2946", "#840a29", "#c11336"),
    ("#ff5965", "#9d0d2f", "#ed1e3e"),
    ("#ffb0a0", "#bb1330", "#ff3a49"),
]


def block(n, peak):
    level = int(n > 0) + (n >= 3) + (n >= 6) + (n >= 10)
    top, dark, light = PALETTE[level]
    h = 5 + (round(83 * sqrt(n / peak)) if n else 0)
    edge = "#ffdad2" if n else "#835864"
    return f"""<g id="c{n}">
<path fill="{dark}" d="M0 -{h}l9 9v{h}l-9-9Z"/>
<path fill="{light}" d="M9 {9-h}l14.4-2v{h}L9 9Z"/>
<path fill="{top}" stroke="{edge}" stroke-opacity=".4" stroke-width=".65" d="M0 -{h}l14.4-2 9 9-14.4 2Z"/>
</g>"""


def render_calendar(today, counts, mobile=False):
    start = today - timedelta(days=364)
    sunday = start - timedelta(days=(start.weekday() + 1) % 7)
    days = [start + timedelta(days=i) for i in range(365)]
    values = [counts[d] for d in days]
    peak = max(values)
    best = days[values.index(peak)]
    w, h = (548, 668) if mobile else (980, 420)
    defs = "\n".join(block(n, peak) for n in sorted(set(values)))
    period = f"{start:%d %b %Y} – {today:%d %b %Y}"
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Segoe UI,Arial,sans-serif">
<title>3D contribution calendar · {period} · {sum(values)} contributions</title>
<defs>
{defs}
<linearGradient id="panel" x2=".96" y2=".42"><stop stop-color="#300b16"/><stop offset=".5" stop-color="#110d13"/><stop offset="1" stop-color="#09090e"/></linearGradient>
<radialGradient id="halo"><stop stop-color="#c41734" stop-opacity=".23"/><stop offset="1" stop-color="#650922" stop-opacity="0"/></radialGradient>
<clipPath id="frame"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="url(#panel)"/>
<ellipse cx="{w-100}" cy="{h//2}" rx="330" ry="245" fill="url(#halo)"/>
<g transform="translate({w} 0) scale(-1 1)" stroke="#fd4158" stroke-width="1.4" fill="none" opacity=".31">
<path d="M0 0L171 29M0 0L128 65M0 0L88 111M0 0L28 140M0 0L5 176M3 26Q5 22 10 23Q12 16 19 16Q20 10 28 9Q28 4 31 0M1 56Q7 50 11 55Q13 40 30 38Q33 27 50 25Q53 12 64 11Q66 4 72 0M2 87Q10 77 17 85Q23 64 47 59Q58 42 81 40Q85 20 107 18Q107 8 119 0M3 129Q12 112 25 125Q32 93 66 83Q80 57 116 57Q126 32 163 28"/>
</g>
<path d="M30 37h29" stroke="#ff3546" stroke-width="6"/>
<text x="73" y="46" font-size="26" font-weight="700" fill="#fff5f4">3D contribution calendar</text>
<text x="30" y="77" font-size="19" fill="#efb9bd">{period}</text>"""]
    bands = [(0, 26, 243), (26, 53, 521)] if mobile else [(0, 53, 257)]
    for lo, hi, origin in bands:
        left = 23 if mobile else 32
        labels = []
        # Paint the farthest week first, Sunday to Saturday within a week.
        for week in reversed(range(lo, hi)):
            x = left + (week - lo) * 16
            y = origin - (week - lo) * 2.2
            for row in range(7):
                date = sunday + timedelta(days=7 * week + row)
                if not start <= date <= today:
                    continue
                n = counts[date]
                svg.append(f'<use href="#c{n}" x="{x+10*row}" y="{y+10*row:.1f}"><title>{date} · {n}</title></use>')
                if date.day == 1:
                    labels.append((x, y, date))
        for x, y, date in labels:
            svg.append(f'<path d="M{x+76} {y+75:.1f}l5 5" stroke="#ff5a72" stroke-width="2"/>')
            svg.append(f'<text x="{x+83}" y="{y+100:.1f}" fill="#eacbd1" font-size="18" text-anchor="middle">{date:%b}</text>')
    peak_label = f"Peak day · {best:%d %b} · {peak}" if peak else "No contributions"
    svg.append(f'<path d="M26 {h-58}H{w-26}" stroke="#59202e"/>')
    svg.append(f'<text x="28" y="{h-23}" font-size="18" font-weight="600" fill="#ffadb4">{peak_label}</text>')
    svg.append(f'<text x="{w-225}" y="{h-23}" fill="#edd1d6" font-size="17">Less</text>')
    for i, (color, _, _) in enumerate(PALETTE):
        svg.append(f'<rect x="{w-177+i*20}" y="{h-36}" width="15" height="15" rx="3" fill="{color}"/>')
    svg.append(f'<text x="{w-71}" y="{h-23}" fill="#edd1d6" font-size="17">More</text>')
    svg.append(f'</g><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" stroke="#702030" stroke-width="1.6" fill="none"/></svg>')
    return "\n".join(svg) + "\n"
