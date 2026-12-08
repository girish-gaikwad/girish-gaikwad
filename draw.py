# Draws every card of the profile README into src/: portfolio-styled cards (hero, buttons, terminal,
# featured projects, tech stack) and live GitHub data cards (stats, heatmap, months).
# Run: GH_TOKEN=... python draw.py && python build.py
# A GitHub Action runs both every night so the numbers stay current.
import datetime as dt
import json
import os
import subprocess
import urllib.request
from collections import defaultdict
from html import escape

LOGIN = 'girish-gaikwad'

# Palette matching girish-gaikwad.tech (dark theme) with iberezh card geometry
BG = '#0a0a0a'
SURFACE = '#141417'
SURFACE_ALT = '#111114'
BORDER = '#26262a'
DOT = '#1d1d23'
FG = '#fafafa'
MUTED = '#a1a1aa'
DIM = '#71717a'
BLUE = '#155dfc'
BLUE_HI = '#3080ff'
SKY = '#57b9ff'
VERIFIED = '#1D9BF0'
GREEN = '#00c758'

HEAD_TPL = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{a}">
<style>
/*FONTS*/
.sr{{font-family:'IS',Georgia,'Times New Roman',serif;font-style:italic}}
.s{{font-family:'P',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
.m{{font-family:'GM',ui-monospace,SFMono-Regular,Menlo,monospace}}
.up{{animation:up .7s cubic-bezier(.2,.8,.2,1) both}}
@keyframes up{{from{{opacity:0;transform:translateY(12px)}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
'''


def head(w, h, a, css=''):
    return HEAD_TPL.format(w=w, h=h, a=escape(a, quote=True), css=css)

DOTS = (
    f'<defs><pattern id="g" width="22" height="22" patternUnits="userSpaceOnUse">'
    f'<circle cx="2" cy="2" r="1.15" fill="{DOT}"/></pattern></defs>'
)


def card(w, h):
    return (
        f'<rect width="{w}" height="{h}" rx="22" fill="{BG}"/>'
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#g)"/>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="21.5" fill="none" stroke="{BORDER}"/>'
    )


# Portfolio G monogram from girish-gaikwad.tech/icon.svg
CREST = '''<rect width="64" height="64" rx="16" fill="#111111"/>
<rect x="1" y="1" width="62" height="62" rx="15" fill="none" stroke="#2a2a2a" stroke-width="2"/>
<path d="M42.5 24.5C40.2 20.8 36.4 18.8 31.8 18.8C24.2 18.8 19 24.4 19 32C19 39.7 24.2 45.2 32.1 45.2C38.4 45.2 43.2 41.3 44.1 35.1H32.5V30.4H48.8C49 31.4 49.1 32.5 49.1 33.6C49.1 43.4 42.1 50 32.1 50C21.3 50 13.8 42.4 13.8 32C13.8 21.6 21.4 14 31.9 14C38.4 14 43.8 16.9 46.8 21.8L42.5 24.5Z" fill="#fafafa"/>'''

VERIFIED_ICON = (
    f'<path d="M22.5 12.5c0-1.58-.875-2.95-2.148-3.6.154-.435.238-.905.238-1.4 0-2.21-1.71-3.998-3.818-3.998'
    f'-.47 0-.92.084-1.336.25C14.818 2.415 13.51 1.5 12 1.5s-2.816.917-3.437 2.25c-.415-.165-.866-.25-1.336-.25'
    f'-2.11 0-3.818 1.79-3.818 4 0 .495.083.965.238 1.4-1.272.65-2.147 2.02-2.147 3.6 0 1.457.748 2.795 1.867 3.48'
    f'-.05.19-.083.39-.083.595 0 2.21 1.71 3.998 3.818 3.998.47 0 .92-.084 1.336-.25.62 1.333 1.926 2.25 3.437 2.25'
    f's2.817-.917 3.437-2.25c.415.165.866.25 1.336.25 2.11 0 3.818-1.79 3.818-4 0-.205-.034-.405-.084-.595'
    f' 1.12-.685 1.868-2.023 1.868-3.48zm-11.454 4.34-3.32-3.32 1.415-1.415 1.905 1.905 4.775-4.775 1.415 1.415-6.19 6.19z"'
    f' fill="{VERIFIED}"/>'
)

ARROW_NE = (
    '<path d="M7 17L17 7M7 7h10v10" fill="none" stroke="{c}" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
)

ARROW_R = (
    '<path d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="{c}" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
)


def w(name, s):
    os.makedirs('src', exist_ok=True)
    with open(f'src/{name}.svg', 'w', encoding='utf-8') as fh:
        fh.write(s)


def mono_w(text, size):
    return len(text) * size * 0.6


# ---- 1. Hero card ----
chips = [
    ('Available for freelance', True, True),
    ('AI & RAG Systems', False, True),
    ('Cloud & ETL', False, False),
    ('Pop!_OS · Docker', False, False),
]
cx, chip_svgs = 200.0, []
for i, (label, has_dot, hot) in enumerate(chips):
    pad_l = 30 if has_dot else 15
    cw = mono_w(label, 13) + pad_l + 15
    stroke = BLUE if (hot and not has_dot) else BORDER
    dot_el = f'<circle cx="{cx + 16:.1f}" cy="249" r="4" fill="{GREEN}"/>' if has_dot else ''
    chip_svgs.append(
        f'<g class="up" style="animation-delay:{.42 + i * .07:.2f}s">'
        f'<rect x="{cx:.1f}" y="232" width="{cw:.0f}" height="34" rx="17" fill="{SURFACE}" stroke="{stroke}"/>'
        f'{dot_el}<text x="{cx + pad_l:.1f}" y="253.5" class="m" font-size="13" fill="{FG if has_dot else "#d4d4d8"}">{escape(label)}</text></g>'
    )
    cx += cw + 10

# Signature selection box around "Full Stack Developer"
sel_x, sel_w = 262, 232
sel_box = f'''<g class="up" style="animation-delay:.22s">
<rect x="{sel_x}" y="135" width="{sel_w}" height="38" fill="{BLUE}" fill-opacity="0.12" stroke="{BLUE}" stroke-width="1.5"/>
<rect x="{sel_x - 3}" y="132" width="6" height="6" fill="{BLUE_HI}"/>
<rect x="{sel_x + sel_w - 3}" y="132" width="6" height="6" fill="{BLUE_HI}"/>
<rect x="{sel_x - 3}" y="170" width="6" height="6" fill="{BLUE_HI}"/>
<rect x="{sel_x + sel_w - 3}" y="170" width="6" height="6" fill="{BLUE_HI}"/>
<text x="{sel_x + sel_w / 2:.1f}" y="161" class="s" font-size="20" font-weight="600" fill="{FG}" text-anchor="middle">Full Stack Developer</text>
</g>'''

w(
    'hero',
    head(
        w=1200,
        h=308,
        a='Girish Gaikwad. Full Stack Developer and Product Engineer. Architecting web applications and integrating AI models into production.',
        css='.st{transform-box:fill-box;transform-origin:center;animation:st .6s cubic-bezier(.34,1.56,.64,1) .65s both}'
        '@keyframes st{from{opacity:0;transform:rotate(-10deg) scale(.7)}}',
    )
    + DOTS
    + card(1200, 308)
    + f'''
<g class="up" transform="translate(48,54) scale(1.84375)">{CREST}</g>
<text x="200" y="108" class="sr up" font-size="64" fill="{FG}" style="animation-delay:.08s">Girish Gaikwad</text>
<g class="up" transform="translate(578,74) scale(1.05)" style="animation-delay:.14s">{VERIFIED_ICON}</g>
<text x="200" y="161" class="s up" font-size="21" fill="{MUTED}" style="animation-delay:.2s">I'm a</text>
{sel_box}
<text x="506" y="161" class="s up" font-size="21" fill="#d4d4d8" style="animation-delay:.26s">&amp; Product Engineer</text>
<text x="200" y="206" class="s up" font-size="17" fill="{MUTED}" style="animation-delay:.34s">Architecting scalable web apps and integrating AI models into production.</text>
{''.join(chip_svgs)}
<g class="st"><g transform="rotate(-2 1038 66)">
<rect x="920" y="44" width="236" height="44" rx="11" fill="{BLUE}" stroke="{BLUE_HI}"/>
<text x="1028" y="72" class="m" font-size="14.5" font-weight="600" fill="{FG}" text-anchor="middle">girish-gaikwad.tech</text>
<g transform="translate(1124,57) scale(0.75)">{ARROW_NE.format(c=FG)}</g>
</g></g>
</svg>''',
)

# ---- 2. Link buttons ----
buttons = [
    ('btn-site', 'girish-gaikwad.tech', '', True),
    ('btn-linkedin', 'LinkedIn', '', False),
    ('btn-x', 'X', '@Girish_gaikwad_', False),
    ('btn-leetcode', 'LeetCode', '', False),
    ('btn-email', 'Email', '', False),
]
for name, label, sub, hot in buttons:
    sub_w = mono_w(sub, 14) + 14 if sub else 0
    bw = int(mono_w(label, 16) + sub_w + 42)
    bg, bd = (BLUE, BLUE_HI) if hot else (SURFACE, BORDER)
    sub_svg = (
        f'<tspan font-weight="400" fill="{DIM}" font-size="13.5" dx="12">{escape(sub)}</tspan>'
        if sub
        else ''
    )
    w(
        name,
        head(w=bw, h=46, a=label, css='')
        + f'<rect x="1" y="1" width="{bw - 2}" height="44" rx="12" fill="{bg}" stroke="{bd}"/>'
        + f'<text x="21" y="28.5" class="m" font-size="16" font-weight="600" fill="{FG}">{escape(label)}{sub_svg}</text></svg>',
    )

# ---- 3. Terminal card ----
lines = [
    ('$', 'whoami', 'p'),
    ('', 'girish  ·  full-stack developer  ·  product engineer', 'b'),
    ('', 'Architecting web applications and integrating AI models into production.', 'o'),
    ('$', 'cat now.txt', 'p'),
    ('->', 'shipping GlobalXport (AI trade compliance) & Metric (EqRev)', 'n'),
    ('->', 'building scalable ETL pipelines, RAG & agentic workflows', 'n'),
    ('->', 'Top 50 Google for Startups x Campus Fund · SIH 2024 Finalist', 'n'),
    ('->', 'daily driver: Pop!_OS Linux, Docker, Next.js & PostgreSQL', 'n'),
]
y, out = 112, []
for i, (p, t, k) in enumerate(lines):
    if k == 'p' and i:
        y += 12
    d = 0.35 + i * 0.32
    pc = SKY if p == '$' else DIM
    tc = {'p': FG, 'b': FG, 'o': MUTED, 'n': '#d4d4d8'}[k]
    fw = '700' if k in 'pb' else '400'
    tx = 94 if p == '->' else (88 if p else 64)
    p_el = f'<text x="64" y="{y}" class="m" font-size="17" font-weight="700" fill="{pc}">{escape(p)}</text>' if p else ''
    out.append(
        f'<g class="ty" style="animation-delay:{d:.2f}s">{p_el}'
        f'<text x="{tx}" y="{y}" class="m" font-size="17" font-weight="{fw}" fill="{tc}">{escape(t)}</text></g>'
    )
    y += 33
H = y + 48
out.append(
    f'<g class="ty" style="animation-delay:{0.35 + len(lines) * 0.32:.2f}s">'
    f'<text x="64" y="{y + 10}" class="m" font-size="17" font-weight="700" fill="{SKY}">$</text>'
    f'<rect x="88" y="{y - 5}" width="10" height="19" fill="{BLUE_HI}" class="bl"/></g>'
)
w(
    'terminal',
    head(
        w=1200,
        h=H + 20,
        a='whoami: Girish Gaikwad, full-stack developer and product engineer. Now: shipping GlobalXport and Metric, building ETL pipelines and RAG systems, Top 50 Google for Startups Campus Fund, Pop!_OS Linux.',
        css='.ty{animation:ty .5s steps(18) both}@keyframes ty{from{clip-path:inset(0 100% 0 0)}}'
        '.bl{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}',
    )
    + DOTS
    + card(1200, H + 20)
    + f'''
<rect x="24" y="24" width="1152" height="{H - 28}" rx="14" fill="{SURFACE_ALT}" stroke="{BORDER}"/>
<circle cx="50" cy="52" r="5.5" fill="#ff5f56"/><circle cx="69" cy="52" r="5.5" fill="#ffbd2e"/><circle cx="88" cy="52" r="5.5" fill="#27c93f"/>
<text x="600" y="57" class="m" font-size="13.5" fill="{DIM}" text-anchor="middle">girish@pop-os: ~</text>
<line x1="24" y1="76" x2="1176" y2="76" stroke="{BORDER}"/>
{''.join(out)}
</svg>''',
)

# ---- 4. Featured Projects (2x2 clean vector grid) ----
projects = [
    (
        'proj-1',
        'ENTERPRISE INTELLIGENCE · ETL',
        'Metric (EqRev)',
        ('Regional quick-commerce analytics &', '10,000+ SKU daily GCP pipeline.'),
        ['React', 'Node.js', 'BigQuery'],
        'eqrev.com',
        True,
    ),
    (
        'proj-2',
        'TRADE & LOGISTICS · SAAS',
        'GlobalXport',
        ('AI-powered export compliance, docs &', 'cross-border logistics automation.'),
        ['React', 'Express', 'LLM'],
        'theglobalxport.tech',
        False,
    ),
    (
        'proj-3',
        'GOVTECH · AI FORENSICS',
        'SecureFestOps',
        ('Event security, crowd ops & computer', 'vision forensics for TN Police.'),
        ['Python', 'Node.js', 'Postgres'],
        'case study',
        False,
    ),
    (
        'proj-4',
        'INDUSTRIAL · ENTERPRISE',
        'CNC-Vault',
        ('RBAC-secured backup & restore vault', 'for CNC programs and PLC logic.'),
        ['Next.js', 'Prisma', 'Docker'],
        'cnc-machines.vercel.app',
        False,
    ),
]
for idx, (fname, cat, title, (d1, d2), tags, link_lbl, hot) in enumerate(projects):
    px, tag_els = 42.0, []
    for t in tags:
        tw = mono_w(t, 12.5) + 22
        tag_els.append(
            f'<rect x="{px:.1f}" y="186" width="{tw:.0f}" height="28" rx="8" fill="{SURFACE}" stroke="{BORDER}"/>'
            f'<text x="{px + 11:.1f}" y="204.5" class="m" font-size="12.5" fill="#d4d4d8">{escape(t)}</text>'
        )
        px += tw + 8
    accent_bar = f'<rect x="42" y="34" width="6" height="6" fill="{BLUE_HI}"/>' if hot else ''
    badge_x = 56 if hot else 42
    w(
        fname,
        head(w=580, h=248, a=f'{title}: {d1} {d2}', css='')
        + DOTS
        + card(580, 248)
        + f'''
<g class="up" style="animation-delay:{.08 + idx * .07:.2f}s">
{accent_bar}
<text x="{badge_x}" y="42" class="m" font-size="12" font-weight="600" fill="{SKY}" letter-spacing=".8">{escape(cat)}</text>
<g transform="translate(514,24) scale(0.95)">{ARROW_NE.format(c=MUTED)}</g>
<text x="42" y="98" class="sr" font-size="40" fill="{FG}">{escape(title)}</text>
<text x="42" y="132" class="s" font-size="15" fill="{MUTED}">{escape(d1)}</text>
<text x="42" y="155" class="s" font-size="15" fill="{MUTED}">{escape(d2)}</text>
{''.join(tag_els)}
<text x="538" y="204.5" class="m" font-size="12" fill="{DIM}" text-anchor="end">{escape(link_lbl)}</text>
</g></svg>''',
    )

# ---- 5. Tech Stack card ----
stack_rows = [
    ('LANGUAGES', ['Python', 'TypeScript', 'JavaScript', 'Java', 'C++']),
    ('WEB', ['Next.js', 'React', 'Node.js', 'Express', 'NestJS', 'FastAPI', 'Tailwind']),
    ('DATA & AI', ['PostgreSQL', 'MongoDB', 'MySQL', 'Gemini', 'PyTorch', 'TensorFlow', 'Ollama']),
    ('CLOUD & OPS', ['Docker', 'GCP', 'Azure', 'Pop!_OS', 'Git', 'GitHub']),
]
sy, row_svgs = 114, []
for r_idx, (cat, items) in enumerate(stack_rows):
    row_svgs.append(
        f'<text x="48" y="{sy + 21}" class="m up" font-size="12.5" font-weight="600" fill="{DIM}" '
        f'letter-spacing="1.1" style="animation-delay:{.12 + r_idx * .06:.2f}s">{escape(cat)}</text>'
    )
    sx = 188.0
    for j, item in enumerate(items):
        iw = mono_w(item, 13.5) + 26
        hot_pill = r_idx == 0 and j < 2 or r_idx == 2 and j in (0, 3)
        row_svgs.append(
            f'<g class="up" style="animation-delay:{.14 + r_idx * .06 + j * .03:.2f}s">'
            f'<rect x="{sx:.1f}" y="{sy}" width="{iw:.0f}" height="32" rx="9" fill="{SURFACE}" '
            f'stroke="{BLUE if hot_pill else BORDER}"/>'
            f'<text x="{sx + 13:.1f}" y="{sy + 20.5}" class="m" font-size="13.5" fill="{FG if hot_pill else "#d4d4d8"}">{escape(item)}</text></g>'
        )
        sx += iw + 10
    sy += 46

w(
    'stack',
    head(
        w=1200,
        h=316,
        a='Tech Stack: Python, TypeScript, JavaScript, Java, C++, Next.js, React, Node.js, Express, NestJS, FastAPI, Tailwind, PostgreSQL, MongoDB, MySQL, Gemini, PyTorch, TensorFlow, Ollama, Docker, GCP, Azure, Pop!_OS, Git, GitHub.',
        css='',
    )
    + DOTS
    + card(1200, 316)
    + f'''
<text x="48" y="72" class="sr up" font-size="40" fill="{FG}">Tech Stack</text>
<text x="1152" y="70" class="m up" font-size="13.5" fill="{DIM}" text-anchor="end">languages · frameworks · ai · cloud</text>
<line x1="48" y1="92" x2="1152" y2="92" stroke="{BORDER}"/>
{''.join(row_svgs)}
</svg>''',
)


# ---- 6. Live GitHub numbers ----
def fetch_calendar():
    token = os.environ.get('GH_TOKEN')
    if not token:
        try:
            token = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
        except FileNotFoundError:
            token = ''

    if token:
        q = (
            '{ user(login:"%s"){ contributionsCollection{ contributionCalendar{'
            ' totalContributions weeks{ contributionDays{ date contributionCount } } } } } }' % LOGIN
        )
        req = urllib.request.Request(
            'https://api.github.com/graphql',
            json.dumps({'query': q}).encode(),
            {'Authorization': f'bearer {token}', 'User-Agent': 'profile-readme'},
        )
        cal = json.load(urllib.request.urlopen(req, timeout=15))['data']['user']['contributionsCollection']['contributionCalendar']
        weeks = [[(dt.date.fromisoformat(d['date']), d['contributionCount']) for d in wk['contributionDays']] for wk in cal['weeks']]
        return cal['totalContributions'], weeks

    # Public fallback when running locally without GH_TOKEN
    req = urllib.request.Request(
        f'https://www.girish-gaikwad.tech/api/github',
        headers={'User-Agent': 'profile-readme'},
    )
    data = json.load(urllib.request.urlopen(req, timeout=15))
    raw = [(dt.date.fromisoformat(c['date']), int(c['count'])) for c in data['contributions']]
    raw.sort(key=lambda x: x[0])
    weeks, cur = [], []
    for d, n in raw:
        if d.weekday() == 6 and cur:  # GitHub weeks start on Sunday
            weeks.append(cur)
            cur = []
        cur.append((d, n))
    if cur:
        weeks.append(cur)
    total = data.get('total', {}).get('lastYear') or sum(n for _, n in raw)
    return total, weeks


total_contribs, weeks = fetch_calendar()
days = [d for wk in weeks for d in wk]
today = days[-1][0]
fmt = lambda n: f'{n:,}'
mon = lambda d: d.strftime('%b')

months = defaultdict(int)
for d, n in days:
    months[(d.year, d.month)] += n
full = {k: v for k, v in months.items() if k != (today.year, today.month)} or dict(months)
bk = max(full, key=full.get)
stamp = f'redrawn every night · {today.day} {today.strftime("%b %Y")}'

# stats: 3 tiles
yr = [(d, n) for d, n in days if d > today - dt.timedelta(days=365)]
bd_day, bd_n = max(yr, key=lambda x: x[1])
tiles = [
    (fmt(total_contribs), ['contributions in', 'the last year'], True),
    (fmt(full[bk]), ['most productive month,', dt.date(bk[0], bk[1], 1).strftime('%B %Y')], False),
    (fmt(bd_n), ['record for a single day,', f'{bd_day.day} {bd_day.strftime("%b %Y")}'], False),
]
ts = []
for i, (big, small, hot) in enumerate(tiles):
    x = 48 + i * 376
    if hot:
        bg, bd, fg, sub = BLUE, BLUE_HI, FG, '#dbeafe'
    else:
        bg, bd, fg, sub = SURFACE, BORDER, FG, MUTED
    ts.append(
        f'<g class="up" style="animation-delay:{0.15 + i * 0.1:.2f}s">'
        f'<rect x="{x}" y="108" width="352" height="168" rx="16" fill="{bg}" stroke="{bd}"/>'
        f'<text x="{x + 24}" y="182" class="s" font-size="64" font-weight="700" letter-spacing="-2.4" fill="{fg}">{big}</text>'
        f'<text x="{x + 24}" y="220" class="m" font-size="13.5" fill="{sub}">{escape(small[0])}</text>'
        f'<text x="{x + 24}" y="242" class="m" font-size="13.5" fill="{sub}">{escape(small[1])}</text></g>'
    )

w(
    'stats',
    head(
        w=1200,
        h=316,
        a=f'On GitHub: {tiles[0][0]} contributions in the last year, {tiles[1][0]} in my most productive month, {tiles[2][0]} as my record for a single day.',
        css='',
    )
    + DOTS
    + card(1200, 316)
    + f'''
<text x="48" y="72" class="sr up" font-size="40" fill="{FG}">Github Activity</text>
<text x="1152" y="70" class="m up" font-size="13.5" fill="{DIM}" text-anchor="end">{escape(stamp)}</text>
{''.join(ts)}
</svg>''',
)

# heatmap: last 26 weeks using girish-gaikwad.tech blue ramp
last = weeks[-26:]
vals = sorted(n for wk in last for _, n in wk if n)
cut = [vals[int(len(vals) * f)] for f in (0.25, 0.5, 0.75)] if vals else [1, 2, 3]


def shade(n):
    if not n:
        return '#161b22', '#3f3f46'
    lv = sum(n > c for c in cut)
    return [
        ('#0c2d50', '#93c5fd'),
        ('#005bac', '#e0f2fe'),
        ('#1e90ff', '#09090b'),
        ('#57b9ff', '#09090b'),
    ][lv]


cells, labels, seen = [], [], set()
for ci, wk in enumerate(last):
    x = 48 + ci * 42.4
    for d, n in wk:
        if d.month not in seen and (d.day <= 7 or ci == 0):
            seen.add(d.month)
            labels.append(f'<text x="{x:.1f}" y="112" class="m" font-size="13.5" fill="{MUTED}">{mon(d)}</text>')
        y = 128 + ((d.weekday() + 1) % 7) * 42.4
        bg, fg = shade(n)
        cnt_el = (
            f'<text x="{x + 19:.1f}" y="{y + 23.5:.1f}" class="m" font-size="{12 if n < 100 else 10.5}" '
            f'font-weight="600" fill="{fg}" text-anchor="middle">{n}</text>'
            if n
            else ''
        )
        cells.append(
            f'<g class="pop" style="animation-delay:{ci * 0.024:.3f}s">'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="38" height="38" rx="7" fill="{bg}"/>{cnt_el}</g>'
        )

six = sum(n for wk in last for _, n in wk)
legend = ''.join(
    f'<rect x="{1000 + k * 22}" y="453" width="16" height="16" rx="4" fill="{c}"/>'
    for k, c in enumerate(['#161b22', '#0c2d50', '#005bac', '#1e90ff', '#57b9ff'])
)
w(
    'heatmap',
    head(
        w=1200,
        h=490,
        a=f'{fmt(six)} contributions in the last 6 months, shown per day.',
        css='.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.34,1.56,.64,1) both}'
        '@keyframes pop{from{opacity:0;transform:scale(.4)}}',
    )
    + DOTS
    + card(1200, 490)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="700" letter-spacing="-1" fill="{SKY}">{fmt(six)}<tspan fill="{FG}" font-size="22" font-weight="600" letter-spacing="0" dx="10">contributions in the last 6 months</tspan></text>
<text x="1152" y="70" class="m up" font-size="13.5" fill="{DIM}" text-anchor="end">proof of progress</text>
{''.join(labels)}{''.join(cells)}
<text x="48" y="466" class="m" font-size="13.5" fill="{DIM}">contributions per day</text>
<text x="990" y="466" class="m" font-size="13.5" fill="{DIM}" text-anchor="end">less</text>{legend}<text x="1112" y="466" class="m" font-size="13.5" fill="{DIM}">more</text>
</svg>''',
)

# months: last 12 months as bars
keys = sorted(months)[-12:]
top = max(months[k] for k in keys) or 1
bars = []
for i, k in enumerate(keys):
    n = months[k]
    h = max(3, 190 * n / top)
    x = 48 + i * 92.5
    y = 300 - h
    hot = k == bk
    so_far = (
        f'<text x="{x + 45:.1f}" y="346" class="m" font-size="11.5" fill="{DIM}" text-anchor="middle">so far</text>'
        if k == (today.year, today.month)
        else ''
    )
    bars.append(
        f'<rect x="{x + 12:.1f}" y="{y:.1f}" width="66" height="{h:.1f}" rx="6" fill="{BLUE_HI if hot else "#27272d"}" class="bar" style="animation-delay:{0.1 + i * 0.06:.2f}s"/>'
        f'<text x="{x + 45:.1f}" y="{y - 10:.1f}" class="m up" font-size="13.5" font-weight="600" fill="{SKY if hot else "#d4d4d8"}" text-anchor="middle" style="animation-delay:{0.45 + i * 0.06:.2f}s">{fmt(n)}</text>'
        f'<text x="{x + 45:.1f}" y="326" class="m" font-size="13.5" fill="{MUTED}" text-anchor="middle">{dt.date(k[0], k[1], 1).strftime("%b")}</text>'
        + so_far
    )
first = next((months[k] for k in keys if months[k]), 0)
w(
    'months',
    head(
        w=1200,
        h=370,
        a=f'Contributions per month over the last 12 months, from {first} to {fmt(full[bk])}.',
        css='.bar{transform-box:fill-box;transform-origin:bottom;animation:gr .9s cubic-bezier(.2,.8,.2,1) both}'
        '@keyframes gr{from{transform:scaleY(0)}}',
    )
    + DOTS
    + card(1200, 370)
    + f'''
<text x="48" y="72" class="sr up" font-size="38" fill="{FG}">From {first} to <tspan fill="{SKY}">{fmt(full[bk])}</tspan> a month</text>
<line x1="48" y1="300.5" x2="1152" y2="300.5" stroke="{BORDER}"/>
{''.join(bars)}
</svg>''',
)

print('drawn', today, '| last year:', total_contribs, '| top month:', full[bk], '| best day:', bd_n)
