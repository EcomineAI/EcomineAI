"""Draw the contribution skyline SVGs from the public GitHub contribution calendar."""
import datetime as dt
import re
import urllib.request
from pathlib import Path

USER = 'EcomineAI'
OUT = Path(__file__).resolve().parent.parent / 'assets'
FONT = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
THEMES = {
    'light': dict(bg='#f4f1ea', ink='#141414', mut='#57534a', empty='#e2dccd', edge='#cfc8b8',
                  levels=['', '#8fc9a2', '#4da56c', '#2a8350', '#166534']),
    'dark': dict(bg='#111214', ink='#e8e5dd', mut='#a9a59b', empty='#1e2025', edge='#2d3037',
                 levels=['', '#14532d', '#15803d', '#22a654', '#5dff8f']),
}


def fetch():
    req = urllib.request.Request(f'https://github.com/users/{USER}/contributions',
                                 headers={'User-Agent': 'Mozilla/5.0'})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    counts = {}
    for cell, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', html):
        m = re.match(r'\s*([\d,]+) contribution', text)
        counts[cell] = int(m[1].replace(',', '')) if m else 0
    days = []
    for tag in re.findall(r'<td[^>]*data-date=[^>]*>', html):
        date = re.search(r'data-date="([^"]+)"', tag)[1]
        cell = re.search(r'\bid="([^"]+)"', tag)[1]
        level = int(re.search(r'data-level="(\d)"', tag)[1])
        days.append((dt.date.fromisoformat(date), counts[cell], level))
    if len(days) < 350:
        raise SystemExit(f'Only found {len(days)} days; GitHub may have changed its page. Keeping the old images.')
    return sorted(days)


def shade(color, factor):
    return '#' + ''.join(f'{int(int(color[i:i + 2], 16) * factor):02x}' for i in (1, 3, 5))


def draw(days, t):
    start = days[0][0]
    peak = max(c for _, c, _ in days) or 1
    wx, wy, dx, dy = 20, 4.6, -11, 8
    ox, oy = 100, 130
    body = []
    weeks = {}
    for day, count, level in days:
        weeks.setdefault((day - start).days // 7, []).append(((day - start).days % 7, count, level))

    def pts(*p):
        return ' '.join(f'{round(x, 1):g},{round(y, 1):g}' for x, y in p)

    for w in sorted(weeks):
        g = []
        for d, count, level in weeks[w]:
            h = 8 + 105 * (count / peak) ** .5 if count else 0
            x, y = ox + w * wx + d * dx, oy + w * wy + d * dy
            ux, uy, vx, vy = wx * .84, wy * .84, dx * .84, dy * .84
            a, b = (x, y - h), (x + ux, y + uy - h)
            c, e = (x + ux + vx, y + uy + vy - h), (x + vx, y + vy - h)
            color = t['levels'][level or 1] if count else t['empty']
            if h:
                g.append(f'<polygon points="{pts(e, c, (c[0], c[1] + h), (e[0], e[1] + h))}" fill="{shade(color, .72)}"/>')
                g.append(f'<polygon points="{pts(b, c, (c[0], c[1] + h), (b[0], b[1] + h))}" fill="{shade(color, .52)}"/>')
            g.append(f'<polygon points="{pts(a, b, c, e)}" fill="{color}"/>')
        body.append(f'<g class="w" style="animation-delay:{w * 25}ms">{"".join(g)}</g>')

    total = sum(c for _, c, _ in days)
    active = sum(1 for _, c, _ in days if c)
    best = run = 0
    for _, c, _ in days:
        run = run + 1 if c else 0
        best = max(best, run)
    top_day, top, _ = max(days, key=lambda d: d[1])
    stats = [(total, 'contributions'), (active, 'active days'), (best, 'day best streak'),
             (top, f'on {top_day:%b} {top_day.day}, the busiest day')]
    text = ''.join(f'<text x="48" y="{336 + i * 34}" font-size="18" fill="{t["mut"]}">'
                   f'<tspan font-size="24" font-weight="700" fill="{t["ink"]}">{n}</tspan> {label}</text>'
                   for i, (n, label) in enumerate(stats))
    label = '; '.join(f'{n} {s}' for n, s in stats)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 480" role="img" aria-label="Last year on GitHub: {label}">'
            '<style>@media (prefers-reduced-motion:no-preference){.w{animation:r .5s ease-out both}}'
            '@keyframes r{from{opacity:0;transform:translateY(-24px)}}</style>'
            f'<rect width="1200" height="480" fill="{t["bg"]}"/>'
            f'<g font-family="{FONT}"><text x="1152" y="66" text-anchor="end" font-size="24" font-weight="700" fill="{t["ink"]}">My last year on GitHub</text>'
            f'<text x="1152" y="96" text-anchor="end" font-size="17" fill="{t["mut"]}">{start:%b %Y} to {days[-1][0]:%b %Y}</text>{text}</g>'
            f'{"".join(body)}</svg>\n')


if __name__ == '__main__':
    data = fetch()
    for name, theme in THEMES.items():
        (OUT / f'skyline-{name}.svg').write_text(draw(data, theme), encoding='utf8', newline='\n')
    print(sum(c for _, c, _ in data), 'contributions drawn')
