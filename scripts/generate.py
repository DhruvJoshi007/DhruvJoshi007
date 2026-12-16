#!/usr/bin/env python3
"""Generate every animated SVG used by the profile README.

Runs locally or in GitHub Actions (stdlib only). Live data comes from the
GitHub API; set GITHUB_TOKEN for higher rate limits and GraphQL streak data.
"""
import datetime as dt
import json
import os
import re
import time
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "DhruvJoshi007")
NAME = "Dhruv Joshi"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)

FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SF Mono', 'Cascadia Code', Consolas, 'Liberation Mono', Menlo, monospace"
CYAN, VIOLET, PINK, BG, BG2, MUTED, TEXT = "#22d3ee", "#a78bfa", "#f472b6", "#0b0f1a", "#141029", "#8b93a7", "#e6edf3"

TAGLINE = "AI systems  ·  Browser games  ·  Health-tech apps"
TYPING = [
    "> building AI agents that check their own work",
    "> making 3D games that run right in your browser",
    "> shipping health-tech apps: UNI-HEALTH, Raksha-ID",
    "> training ML models on polymer chemistry",
    "> always learning. always shipping.",
]
TECH = ["Python", "TypeScript", "JavaScript", "React", "React Native", "Expo", "FastAPI",
        "LangGraph", "Firebase", "Three.js", "Vite", "Unreal Engine", "scikit-learn", "HTML/CSS"]
FEATURED = {
    "twin-stars": "Twin Stars",
    "apex-night": "Apex Nights",
    "dream-world": "Dream World",
    "Self---Correcting-RAG-": "Self-Correcting RAG",
    "CodeTutor": "CodeMentor",
    "MAMAGUARD": "MamaGuard",
}
LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
    "CSS": "#663399", "C++": "#f34b7d", "Java": "#b07219", "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051", "Kotlin": "#A97BFF", "Swift": "#F05138", "C": "#555555",
}

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


# ---------------------------------------------------------------- data
def get(url, data=None):
    headers = {"User-Agent": "profile-svg-generator", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    return json.loads(body) if body.lstrip().startswith(("{", "[")) else body


def contribution_days():
    """Return [(date, count)] for the past year."""
    if TOKEN:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
                      "weeks{contributionDays{date contributionCount}}}}}}", "variables": {"u": USER}}
        try:
            d = get("https://api.github.com/graphql", json.dumps(q).encode())
            weeks = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            return [(x["date"], x["contributionCount"]) for w in weeks for x in w["contributionDays"]]
        except Exception as e:  # fall through to HTML
            print("graphql failed:", e)
    try:
        html = get(f"https://github.com/users/{USER}/contributions")
    except Exception as e:
        print("contributions page failed:", e)
        return []
    dates = dict(re.findall(r'data-date="([\d-]+)"[^>]*?id="([^"]+)"', html))
    dates = {v: k for k, v in dates.items()} or {
        i: d for d, i in re.findall(r'id="([^"]+)"[^>]*?data-date="([\d-]+)"', html)}
    counts = {}
    for fid, txt in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.match(r"\s*(\d+) contribution", txt)
        counts[fid] = int(m.group(1)) if m else 0
    return sorted((d, counts.get(i, 0)) for i, d in dates.items())


def streaks(days):
    today = dt.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for i, (d, c) in enumerate(reversed(days)):
        if c:
            current += 1
        elif i == 0:  # today may be empty without breaking the streak
            continue
        else:
            break
    return current, longest


def collect():
    user = get(f"https://api.github.com/users/{USER}")
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"]]
    langs = {}
    for r in repos:
        try:
            for k, v in get(r["languages_url"]).items():
                langs[k] = langs.get(k, 0) + v
        except Exception as e:
            print("languages failed for", r["name"], e)
    days = contribution_days()
    cur, longest = streaks(days)
    return {
        "user": user,
        "repos": repos,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "stars": sum(r["stargazers_count"] for r in repos),
        "forks": sum(r["forks_count"] for r in repos),
        "contrib": sum(c for _, c in days) if days else None,
        "streak": cur if days else None,
        "longest": longest if days else None,
    }


# ---------------------------------------------------------------- helpers
def svg(w, h, body, style="", title=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f'<style>{style}{REDUCED}</style>{body}</svg>\n')


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", name)


def card_bg(w, h, gid):
    return (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG2}"/></linearGradient>'
            f'<linearGradient id="{gid}b" x1="0" y1="0" x2="1" y2="0" spreadMethod="repeat">'
            f'<stop offset="0" stop-color="{CYAN}"/><stop offset=".33" stop-color="{VIOLET}"/>'
            f'<stop offset=".66" stop-color="{PINK}"/><stop offset="1" stop-color="{CYAN}"/>'
            f'<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1 0" '
            f'dur="4s" repeatCount="indefinite"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="url(#{gid})"/>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="none" stroke="url(#{gid}b)" '
            f'stroke-width="1.5" stroke-opacity=".8"/>')


# ---------------------------------------------------------------- static art
def header():
    w, h = 1200, 320
    blobs = [(220, 90, 170, CYAN, 0), (980, 120, 190, VIOLET, -6), (620, 300, 160, PINK, -12)]
    b = "".join(f'<circle class="blob" style="animation-delay:{d}s" cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
                for x, y, r, c, d in blobs)
    import random
    rnd = random.Random(7)
    stars = "".join(
        f'<circle class="star" style="animation-delay:{rnd.uniform(0,4):.2f}s;animation-duration:{rnd.uniform(2,5):.2f}s" '
        f'cx="{rnd.randint(10,w-10)}" cy="{rnd.randint(10,h-60)}" r="{rnd.choice([1,1,1.5,2])}" fill="#fff"/>'
        for _ in range(70))
    wave = ("M0 40 Q150 0 300 40 T600 40 T900 40 T1200 40 T1500 40 T1800 40 T2100 40 T2400 40 V120 H0Z")
    style = (
        ".blob{filter:url(#blur);opacity:.45;animation:drift 18s ease-in-out infinite}"
        "@keyframes drift{0%,100%{transform:translate(0,0)}33%{transform:translate(80px,-30px)}"
        "66%{transform:translate(-60px,40px)}}"
        ".star{animation:tw 3s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}"
        ".name{animation:up 1.2s cubic-bezier(.2,.8,.2,1) both}"
        ".tag{animation:up 1.2s .35s cubic-bezier(.2,.8,.2,1) both}"
        "@keyframes up{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}"
        ".w1{animation:wave 12s linear infinite}.w2{animation:wave 8s linear infinite reverse}"
        "@keyframes wave{from{transform:translateX(0)}to{transform:translateX(-600px)}}"
        ".hi{transform-box:fill-box;transform-origin:70% 70%;animation:hand 2.4s ease-in-out infinite}"
        "@keyframes hand{0%,60%,100%{transform:rotate(0)}10%,30%{transform:rotate(16deg)}20%,40%{transform:rotate(-8deg)}}"
    )
    body = (
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG2}"/></linearGradient>'
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="50"/></filter>'
        '<filter id="glow"><feGaussianBlur stdDeviation="6" result="g"/><feMerge><feMergeNode in="g"/>'
        '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<linearGradient id="txt" x1="0" y1="0" x2="1" y2="0" spreadMethod="repeat">'
        f'<stop offset="0" stop-color="{CYAN}"/><stop offset=".33" stop-color="{VIOLET}"/>'
        f'<stop offset=".66" stop-color="{PINK}"/><stop offset="1" stop-color="{CYAN}"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1 0" dur="6s" '
        'repeatCount="indefinite"/></linearGradient>'
        f'<clipPath id="r"><rect width="{w}" height="{h}" rx="24"/></clipPath>'
        '<pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1" fill="#ffffff" opacity=".06"/></pattern></defs>'
        f'<g clip-path="url(#r)"><rect width="{w}" height="{h}" fill="url(#bg)"/>'
        f'<rect width="{w}" height="{h}" fill="url(#dots)"/>{b}{stars}'
        f'<g class="name"><text x="600" y="150" text-anchor="middle" font-family="{FONT}" font-size="76" '
        f'font-weight="800" fill="url(#txt)" filter="url(#glow)" letter-spacing="2">{NAME}</text></g>'
        f'<text class="hi" x="850" y="118" font-size="44">👋</text>'
        f'<g class="tag"><text x="600" y="200" text-anchor="middle" font-family="{FONT}" font-size="24" '
        f'fill="{TEXT}" opacity=".85" letter-spacing="1">{escape(TAGLINE)}</text></g>'
        f'<g transform="translate(0 {h-70})"><path class="w1" d="{wave}" fill="{VIOLET}" opacity=".18"/>'
        f'<path class="w2" d="{wave}" fill="{CYAN}" opacity=".14" transform="translate(0 14)"/></g></g>'
    )
    # inner <g> for wave2 needs its own translate; wrap so CSS transform doesn't override it
    body = body.replace(f'<path class="w2" d="{wave}" fill="{CYAN}" opacity=".14" transform="translate(0 14)"/>',
                        f'<g transform="translate(0 14)"><path class="w2" d="{wave}" fill="{CYAN}" opacity=".14"/></g>')
    write("header.svg", svg(w, h, body, style, f"{NAME}: {TAGLINE}"))


def typing():
    w, h, fs = 900, 56, 24
    cw = fs * 0.6
    n = len(TYPING)
    slot = 4.0
    total = n * slot
    f = 100 / n  # percent of cycle per slot
    style = [f".l{{opacity:0;animation:show {total}s infinite}}"
             f"@keyframes show{{0%,{f-0.01:.3f}%{{opacity:1}}{f:.3f}%,100%{{opacity:0}}}}"
             ".caret{animation:blink .8s steps(1) infinite}@keyframes blink{50%{opacity:0}}"]
    groups = []
    for i, line in enumerate(TYPING):
        lw = len(line) * cw
        chars = len(line)
        t1, t2, t3 = f * 0.45, f * 0.80, f * 0.95
        style.append(
            f"@keyframes k{i}{{0%{{transform:translateX(0);animation-timing-function:steps({chars})}}"
            f"{t1:.3f}%{{transform:translateX({lw:.1f}px)}}"
            f"{t2:.3f}%{{transform:translateX({lw:.1f}px);animation-timing-function:steps({chars})}}"
            f"{t3:.3f}%,100%{{transform:translateX(0)}}}}"
            f".m{i}{{animation:k{i} {total}s infinite {i*slot}s}}"
            f".g{i}{{animation-delay:{i*slot}s}}")
        x0 = (w - lw) / 2
        groups.append(
            f'<g class="l g{i}"><text x="{x0:.1f}" y="37" font-family="{MONO}" font-size="{fs}" '
            f'fill="{CYAN}" textLength="{lw:.1f}" lengthAdjust="spacingAndGlyphs">{escape(line)}</text>'
            f'<g class="m{i}"><rect x="{x0-2:.1f}" y="6" width="{lw+12:.1f}" height="44" fill="{BG}"/>'
            f'<rect class="caret" x="{x0:.1f}" y="12" width="3" height="32" fill="{PINK}"/></g></g>')
    # reduced motion: show the first line statically
    style.append("@media (prefers-reduced-motion: reduce){.g0{opacity:1}.m0 rect:first-child{display:none}}")
    body = (f'<rect width="{w}" height="{h}" rx="12" fill="{BG}"/>' + "".join(groups))
    write("typing.svg", svg(w, h, body, "".join(style), " / ".join(TYPING)))


def divider():
    w, h = 1000, 24
    style = (".d{stroke-dasharray:12 10;animation:run 1.2s linear infinite}"
             "@keyframes run{to{stroke-dashoffset:-22}}"
             ".p{animation:pulse 2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
             "@keyframes pulse{50%{transform:scale(1.6);opacity:.4}}")
    body = (f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/>'
            f'</linearGradient></defs><line class="d" x1="0" y1="12" x2="{w}" y2="12" stroke="url(#g)" stroke-width="2"/>'
            f'<circle class="p" cx="{w/2}" cy="12" r="5" fill="{VIOLET}"/>')
    write("divider.svg", svg(w, h, body, style, "divider"))


def footer():
    w, h = 1200, 120
    wave = "M0 60 Q150 20 300 60 T600 60 T900 60 T1200 60 T1500 60 T1800 60 T2100 60 T2400 60 V0 H0Z"
    style = (".a{animation:m 10s linear infinite}.b{animation:m 7s linear infinite reverse}"
             "@keyframes m{to{transform:translateX(-600px)}}")
    body = (f'<g transform="scale(1,-1) translate(0 -{h})">'
            f'<path class="a" d="{wave}" fill="{VIOLET}" opacity=".35"/>'
            f'<g transform="translate(0 18)"><path class="b" d="{wave}" fill="{CYAN}" opacity=".3"/></g>'
            f'<g transform="translate(0 36)"><path class="a" d="{wave}" fill="{PINK}" opacity=".25"/></g></g>')
    write("footer.svg", svg(w, h, body, style, "footer"))


def tech():
    w, pad, gap, ch, fs = 1000, 24, 12, 40, 15
    chips, x, y = [], pad, pad
    for i, t in enumerate(TECH):
        cw = len(t) * 8.6 + 36
        if x + cw > w - pad:
            x, y = pad, y + ch + gap
        chips.append((x, y, cw, t, i))
        x += cw + gap
    h = y + ch + pad
    # center each row
    rows = {}
    for c in chips:
        rows.setdefault(c[1], []).append(c)
    out = []
    colors = [CYAN, VIOLET, PINK]
    for row in rows.values():
        rw = row[-1][0] + row[-1][2] - row[0][0]
        shift = (w - rw) / 2 - row[0][0]
        for cx, cy, cw, t, i in row:
            c = colors[i % 3]
            out.append(
                f'<g class="c" style="animation-delay:{i*0.08:.2f}s,{i*0.25:.2f}s">'
                f'<rect x="{cx+shift:.1f}" y="{cy}" width="{cw:.1f}" height="{ch}" rx="20" fill="{c}" '
                f'fill-opacity=".1" stroke="{c}" stroke-opacity=".6"/>'
                f'<circle cx="{cx+shift+18:.1f}" cy="{cy+ch/2}" r="4" fill="{c}"/>'
                f'<text x="{cx+shift+30:.1f}" y="{cy+ch/2+5}" font-family="{FONT}" font-size="{fs}" '
                f'fill="{TEXT}">{escape(t)}</text></g>')
    style = (".c{transform-box:fill-box;transform-origin:center;"
             "animation:pop .6s cubic-bezier(.3,1.6,.5,1) both,bob 4s ease-in-out infinite}"
             "@keyframes pop{from{opacity:0;transform:scale(.4)}}"
             "@keyframes bob{50%{transform:translateY(-4px)}}"
             ".sh{animation:sweep 5s ease-in-out infinite}@keyframes sweep{from{transform:translateX(-300px)}"
             "60%,to{transform:translateX(1300px)}}")
    body = (f'<defs><linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
            f'</linearGradient><clipPath id="cl"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs>'
            f'<g clip-path="url(#cl)"><rect width="{w}" height="{h}" fill="{BG}"/>{"".join(out)}'
            f'<rect class="sh" x="0" y="0" width="200" height="{h}" fill="url(#s)"/></g>')
    write("tech.svg", svg(w, int(h), body, style, "Tech stack: " + ", ".join(TECH)))


# ---------------------------------------------------------------- live data art
def days(n):
    return f"{n} day{'' if n == 1 else 's'}"


def stats(d):
    w, h = 495, 220
    fmt = lambda v: "—" if v is None else f"{v:,}"
    top = d["langs"][0][0] if d["langs"] else "—"
    rows = [("Public repositories", fmt(len(d["repos"]))), ("Stars earned", fmt(d["stars"])),
            ("Current streak", "—" if d["streak"] is None else days(d['streak'])),
            ("Longest streak", "—" if d["longest"] is None else days(d['longest'])),
            ("Top language", top)]
    items = "".join(
        f'<g class="row" style="animation-delay:{0.3+i*0.15:.2f}s" transform="translate(28 {72+i*28})">'
        f'<circle cx="5" cy="-5" r="4" fill="{[CYAN, VIOLET, PINK][i % 3]}"/>'
        f'<text x="20" y="0" font-family="{FONT}" font-size="14" fill="{MUTED}">{k}</text>'
        f'<text x="250" y="0" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="700" '
        f'fill="{TEXT}">{escape(str(v))}</text></g>' for i, (k, v) in enumerate(rows))
    c = d["contrib"]
    r, circ = 52, 2 * 3.14159 * 52
    style = (".row{opacity:0;animation:fin .6s ease-out forwards}"
             "@keyframes fin{from{opacity:0;transform:translate(28px,0)}to{opacity:1}}"
             f".ring{{stroke-dasharray:{circ:.1f};stroke-dashoffset:{circ:.1f};"
             "animation:fill 1.6s .4s cubic-bezier(.2,.8,.2,1) forwards,spin 8s linear infinite}"
             "@keyframes fill{to{stroke-dashoffset:0}}"
             ".orb{transform-origin:390px 125px;animation:orbit 6s linear infinite}"
             "@keyframes orbit{to{transform:rotate(360deg)}}"
             ".num{opacity:0;animation:fade .8s 1.2s forwards}@keyframes fade{to{opacity:1}}")
    body = (card_bg(w, h, "sb") +
            f'<text x="28" y="40" font-family="{FONT}" font-size="18" font-weight="700" fill="{CYAN}">'
            f'{escape(NAME)}\'s GitHub stats</text>{items}'
            f'<circle cx="390" cy="125" r="{r}" fill="none" stroke="#ffffff" stroke-opacity=".08" stroke-width="8"/>'
            f'<circle class="ring" cx="390" cy="125" r="{r}" fill="none" stroke="url(#sbb)" stroke-width="8" '
            f'stroke-linecap="round" transform="rotate(-90 390 125)"/>'
            f'<g class="orb"><circle cx="390" cy="{125-r-14}" r="3" fill="{PINK}"/></g>'
            f'<g class="num"><text x="390" y="128" text-anchor="middle" font-family="{FONT}" font-size="26" '
            f'font-weight="800" fill="{TEXT}">{fmt(c)}</text>'
            f'<text x="390" y="148" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{MUTED}">'
            f'contributions</text><text x="390" y="162" text-anchor="middle" font-family="{FONT}" '
            f'font-size="11" fill="{MUTED}">past year</text></g>'
            f'<text x="{w-16}" y="{h-12}" text-anchor="end" font-family="{FONT}" font-size="9" fill="{MUTED}" '
            f'opacity=".6">updated {dt.date.today().isoformat()}</text>')
    write("stats.svg", svg(w, h, body, style, f"GitHub stats for {USER}"))


def languages(d):
    w, h = 495, 220
    langs = d["langs"][:6]
    tot = sum(v for _, v in d["langs"]) or 1
    bars = []
    for i, (name, v) in enumerate(langs):
        pct = v / tot * 100
        col = LANG_COLORS.get(name, VIOLET)
        y = 70 + i * 23
        bars.append(
            f'<g class="lr" style="animation-delay:{0.2+i*0.12:.2f}s">'
            f'<text x="28" y="{y}" font-family="{FONT}" font-size="13" fill="{TEXT}">{escape(name)}</text>'
            f'<rect x="150" y="{y-9}" width="260" height="8" rx="4" fill="#ffffff" fill-opacity=".07"/>'
            f'<rect class="bar" style="animation-delay:{0.3+i*0.12:.2f}s" x="150" y="{y-9}" '
            f'width="{max(260*pct/100, 4):.1f}" height="8" rx="4" fill="{col}"/>'
            f'<text x="467" y="{y}" text-anchor="end" font-family="{FONT}" font-size="12" fill="{MUTED}">'
            f'{pct:.1f}%</text></g>')
    style = (".lr{opacity:0;animation:fin .5s ease-out forwards}@keyframes fin{to{opacity:1}}"
             ".bar{transform-box:fill-box;transform-origin:left;transform:scaleX(0);"
             "animation:grow 1.2s cubic-bezier(.2,.8,.2,1) forwards}@keyframes grow{to{transform:scaleX(1)}}")
    body = (card_bg(w, h, "lb") +
            f'<text x="28" y="40" font-family="{FONT}" font-size="18" font-weight="700" fill="{CYAN}">'
            f'Most used languages</text>' + "".join(bars))
    write("languages.svg", svg(w, h, body, style, "Most used languages"))


def wrap(text, n, lines=2):
    words, out, cur = text.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > n:
            out.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: n - 1].rstrip(" ,.:;") + "…"
    return out


def projects(d):
    by = {r["name"]: r for r in d["repos"]}
    w, h = 480, 150
    style = (".bd{stroke-dasharray:180 1000;animation:trace 5s linear infinite}"
             "@keyframes trace{to{stroke-dashoffset:-1180}}"
             ".in{animation:fin .8s ease-out both}@keyframes fin{from{opacity:0;transform:translateY(8px)}}"
             ".dot{animation:pulse 2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
             "@keyframes pulse{50%{transform:scale(1.5)}}")
    made = []
    for slug, title in FEATURED.items():
        r = by.get(slug)
        if not r:
            continue
        desc = wrap(r["description"] or "", 58)
        lang = r["language"] or "—"
        col = LANG_COLORS.get(lang, VIOLET)
        lines = "".join(f'<text x="24" y="{78+i*20}" font-family="{FONT}" font-size="13" fill="{MUTED}">'
                        f'{escape(t)}</text>' for i, t in enumerate(desc))
        body = (card_bg(w, h, "pb") +
                f'<rect class="bd" x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="none" '
                f'stroke="url(#pbb)" stroke-width="3"/>'
                f'<g class="in"><text x="24" y="44" font-family="{FONT}" font-size="20" font-weight="700" '
                f'fill="{TEXT}">{escape(title)}</text>'
                f'<text x="{w-24}" y="44" text-anchor="end" font-family="{FONT}" font-size="12" fill="{CYAN}">'
                f'view repo →</text>{lines}'
                f'<circle class="dot" cx="30" cy="{h-24}" r="6" fill="{col}"/>'
                f'<text x="44" y="{h-19}" font-family="{FONT}" font-size="12" fill="{TEXT}">{escape(lang)}</text>'
                f'<text x="{w-24}" y="{h-19}" text-anchor="end" font-family="{FONT}" font-size="12" '
                f'fill="{MUTED}">★ {r["stargazers_count"]}  ·  {r["forks_count"]} fork{"" if r["forks_count"] == 1 else "s"}</text></g>')
        fn = f"project-{slug.strip('-').lower()}.svg"
        (OUT / "projects").mkdir(exist_ok=True)
        (OUT / "projects" / fn).write_text(svg(w, h, body, style, f"{title}: {r['description'] or ''}"),
                                           encoding="utf-8")
        made.append((slug, title, fn))
        print("wrote projects/" + fn)
    return made


def snake_placeholder():
    """Shown only until the workflow's first run replaces it with the real snake."""
    for name in ("snake-dark.svg", "snake-light.svg"):
        if not (OUT / name).exists():
            body = (f'<rect width="880" height="120" rx="12" fill="{BG}"/><text x="440" y="66" text-anchor="middle" '
                    f'font-family="{FONT}" font-size="15" fill="{MUTED}">🐍 the contribution snake appears after the '
                    f'first workflow run</text>')
            write(name, svg(880, 120, body, "", "contribution snake placeholder"))


if __name__ == "__main__":
    snake_placeholder()
    header()
    typing()
    divider()
    footer()
    tech()
    data = collect()
    stats(data)
    languages(data)
    projects(data)
