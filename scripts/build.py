#!/usr/bin/env python3
"""Regenerate the profile README images in assets/ from public GitHub data (stdlib only)."""
import datetime as dt
import html
import json
import os
import re
import sys
import textwrap
import urllib.request

USER = "SengQT"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

BG, PANEL, LINE = "#0b0f14", "#10161d", "#1e2731"
TEXT, MUTED, DIM = "#d4dae1", "#7d8794", "#4a5461"
ACCENT = "#1793d1"  # Arch blue
LEVELS = ["#151c24", "#0d3b5c", "#0f5f93", "#1584c4", "#5cc0f5"]
FONT = "ui-monospace,'SFMono-Regular','JetBrains Mono',Menlo,Consolas,monospace"
LANG_COLORS = {"Rust": "#dea584", "Python": "#3572a5", "Shell": "#89e051", "Lua": "#4b6cd1",
               "CSS": "#8a63d2", "TypeScript": "#3178c6", "JavaScript": "#f1e05a"}

# (repo, display name, description) - descriptions kept here so the cards read the same everywhere
PROJECTS = [
    ("sakura-dotfiles-rework-by-seng", "dotfiles-rework",
     "A complete Hyprland desktop for Arch Linux: login and lock screens, bar, dock, 6 switchable "
     "themes and a Wi-Fi panel. Helpers ported from Python to Rust, one-script installer."),
    ("AoooTerminalErrorSound", "AoooTerminalErrorSound",
     "Plays a sound clip every time a terminal command exits non-zero."),
    ("NetworkTools", "NetworkTools",
     "Multi-threaded port scanner: full 65535 range, JSON reports, zero dependencies."),
]


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    if os.environ.get("GITHUB_TOKEN") and "api.github.com" in url:
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode()
        return (body, r.headers) if raw else json.loads(body)


def esc(s):
    return html.escape(str(s), quote=True)


def parse_calendar(page):
    """Return {date: count} from github.com/users/<u>/contributions."""
    ids = dict(re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', page))
    by_id = {i: d for d, i in ids.items()}
    days = {d: 0 for d in ids}
    for for_id, text in re.findall(r'for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"(\d+) contribution", text)
        if for_id in by_id and m:
            days[by_id[for_id]] = int(m.group(1))
    return days


def streaks(days):
    ordered = [days[d] for d in sorted(days)]
    longest = run = 0
    for c in ordered:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for i, c in enumerate(reversed(ordered)):
        if c:
            current += 1
        elif i:  # today may still be empty
            break
    return current, longest


def level(c, peak):
    if not c:
        return 0
    return min(4, 1 + int(3 * c / max(peak, 1)))


def hero(total, repos):
    logo = r"""                  -`
                 .o+`
                `ooo/
               `+oooo:
              `+oooooo:
              -+oooooo+:
            `/:-:++oooo+:
           `/++++/+++++++:
          `/++++++++++++++:
         `/+++ooooooooooooo/`
        ./ooosssso++osssssso+`
       .oossssso-````/ossssss+`
      -osssssso.      :ssssssso.
     :osssssss/        osssso+++.
    /ossssssss/        +ssssooo/-
  `/ossssso+/:-        -:/+osssso+-
 `+sso+:-`                 `.-/+oso:
`++:.                           `-/+/
.`                                 `/""".split("\n")
    info = [("", "sengqt@arch"), ("", "-----------"),
            ("OS", "Arch Linux x86_64"), ("WM", "Hyprland"), ("Shell", "bash"), ("Terminal", "kitty"),
            ("Languages", "Rust · Python · TypeScript"), ("Focus", "network security, dev tooling"),
            ("Workflow", "AI-assisted, then reviewed by hand"),
            ("Repos", f"{repos} maintained"), ("Activity", f"{total} contributions this year"),
            ("Status", "503 · busy building")]
    W, H, lh, t0 = 900, 448, 17, 1.4
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" font-size="13" role="img" '
           f'aria-label="sengqt@arch: fastfetch showing Arch Linux, Hyprland, Rust, Python, TypeScript">',
           "<style>text{white-space:pre}"
           ".f{opacity:0;animation:in .35s ease-out forwards}"
           "@keyframes in{from{opacity:0;transform:translateX(-4px)}to{opacity:1;transform:none}}"
           "@media (prefers-reduced-motion:reduce){.f{animation:none;opacity:1}}</style>",
           f'<rect width="{W}" height="{H}" rx="12" fill="{BG}" stroke="{LINE}"/>',
           f'<path d="M0 12a12 12 0 0 1 12-12h{W-24}a12 12 0 0 1 12 12v24H0z" fill="{PANEL}"/>',
           f'<line x1="0" y1="36" x2="{W}" y2="36" stroke="{LINE}"/>']
    for i in range(3):
        out.append(f'<circle cx="{22+i*18}" cy="18" r="5" fill="{DIM}"/>')
    out.append(f'<text x="{W/2}" y="22" fill="{MUTED}" text-anchor="middle">sengqt@arch: ~</text>')
    # typed command, revealed one character at a time
    cmd = "fastfetch"
    cw = 7.82
    steps = ";".join(str(round(i * cw, 1)) for i in range(len(cmd) + 1))
    out += [f'<clipPath id="t"><rect x="{28+16*cw}" y="50" width="0" height="20">'
            f'<animate attributeName="width" values="{steps}" dur=".9s" begin=".3s" fill="freeze" calcMode="discrete"/>'
            "</rect></clipPath>",
            f'<text x="28" y="64"><tspan fill="{ACCENT}">sengqt@arch</tspan><tspan fill="{MUTED}"> ~ $ </tspan></text>',
            f'<text x="{28+16*cw}" y="64" fill="{TEXT}" clip-path="url(#t)">{cmd}</text>']
    for i, row in enumerate(logo):
        out.append(f'<text class="f" style="animation-delay:{t0+i*0.03:.2f}s" x="28" y="{92+i*lh}" '
                   f'fill="{ACCENT}">{esc(row)}</text>')
    for i, (k, v) in enumerate(info):
        y, d = 92 + i * (lh + 4), t0 + 0.4 + i * 0.12
        if not k:
            out.append(f'<text class="f" style="animation-delay:{d:.2f}s" x="370" y="{y}" '
                       f'fill="{ACCENT if i == 0 else DIM}" font-weight="700">{esc(v)}</text>')
        else:
            out.append(f'<text class="f" style="animation-delay:{d:.2f}s" x="370" y="{y}">'
                       f'<tspan fill="{ACCENT}" font-weight="700">{esc(k)}</tspan>'
                       f'<tspan x="470" fill="{TEXT}">{esc(v)}</tspan></text>')
    d = t0 + 0.4 + len(info) * 0.12
    y = 92 + len(info) * (lh + 4) + 4
    for i, c in enumerate([BG, "#e06c75", "#98c379", "#e5c07b", ACCENT, "#c678dd", "#56b6c2", TEXT]):
        out.append(f'<rect class="f" style="animation-delay:{d:.2f}s" x="{370+i*26}" y="{y}" '
                   f'width="24" height="14" rx="2" fill="{c}" stroke="{LINE}"/>')
    py = 92 + len(logo) * lh + 8
    out += [f'<text class="f" style="animation-delay:{d+.2:.2f}s" x="28" y="{py}">'
            f'<tspan fill="{ACCENT}">sengqt@arch</tspan><tspan fill="{MUTED}"> ~ $ </tspan></text>',
            f'<rect class="f" style="animation-delay:{d+.2:.2f}s" x="{28+16*cw}" y="{py-12}" width="8" height="15" fill="{TEXT}">'
            '<animate attributeName="fill-opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>',
            "</svg>"]
    return "\n".join(out)


def card(name, desc, langs, commits, pushed, wide):
    W = 900 if wide else 443
    lines = textwrap.wrap(desc, 100 if wide else 46)
    H = 104 + 19 * len(lines)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" font-size="13" role="img" '
           f'aria-label="{esc(name)}: {esc(desc)}">',
           "<style>.b{transform-origin:left;animation:g .9s cubic-bezier(.2,.7,.2,1) both}"
           "@keyframes g{from{transform:scaleX(0)}}"
           "@media (prefers-reduced-motion:reduce){.b{animation:none}}</style>",
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="10" fill="{BG}" stroke="{LINE}"/>',
           f'<rect x=".5" y="10" width="3" height="28" rx="1.5" fill="{ACCENT}"/>',
           f'<text x="22" y="32" fill="{TEXT}" font-size="16" font-weight="700">{esc(name)}</text>',
           f'<text x="{W-22}" y="32" fill="{MUTED}" text-anchor="end">{commits} commits · {pushed}</text>']
    for i, ln in enumerate(lines):
        out.append(f'<text x="22" y="{60+i*19}" fill="{MUTED}">{esc(ln)}</text>')
    by = 60 + 19 * len(lines) - 2
    total, x, bw = sum(langs.values()) or 1, 22.0, W - 44
    out.append(f'<g class="b"><rect x="22" y="{by}" width="{bw}" height="6" rx="3" fill="{LINE}"/>')
    for lang, n in langs.items():
        w = bw * n / total
        out.append(f'<rect x="{x:.1f}" y="{by}" width="{max(w, 1):.1f}" height="6" fill="{LANG_COLORS.get(lang, MUTED)}"/>')
        x += w
    out.append("</g>")
    lx, ly = 22, by + 26
    for lang, n in list(langs.items())[:5 if wide else 3]:
        label = f"{lang} {100*n/total:.0f}%"
        out += [f'<circle cx="{lx+4}" cy="{ly-4}" r="4" fill="{LANG_COLORS.get(lang, MUTED)}"/>',
                f'<text x="{lx+13}" y="{ly}" fill="{TEXT}">{esc(label)}</text>']
        lx += 22 + len(label) * 7.8
    out.append("</svg>")
    return "\n".join(out)


def graph(days):
    dates = sorted(days)
    peak = max(days.values() or [0])
    total = sum(days.values())
    cur, best = streaks(days)
    first = dt.date.fromisoformat(dates[0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
    cell, gap, x0, y0 = 12, 3, 52, 110
    weeks = (dt.date.fromisoformat(dates[-1]) - start).days // 7 + 1
    W, H = 900, y0 + 7 * (cell + gap) + 44
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" font-size="13" role="img" '
           f'aria-label="{total} contributions in the last year, longest streak {best} days">',
           "<style>.c{opacity:0;animation:p .4s ease-out forwards}@keyframes p{from{opacity:0}to{opacity:1}}"
           "@media (prefers-reduced-motion:reduce){.c{animation:none;opacity:1}}</style>",
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="10" fill="{BG}" stroke="{LINE}"/>']
    for i, (num, lab) in enumerate([(total, "contributions, last 12 months"),
                                    (f"{best}d", "longest streak, 12 months"), (f"{cur}d", "current streak")]):
        x = 24 + i * 300
        out += [f'<text x="{x}" y="40" fill="{TEXT}" font-size="22" font-weight="700">{num}</text>',
                f'<text x="{x}" y="64" fill="{MUTED}" font-size="12">{lab}</text>']
    last_month = None
    for d in dates:
        day = dt.date.fromisoformat(d)
        w, wd = (day - start).days // 7, (day.weekday() + 1) % 7
        x, y = x0 + w * (cell + gap), y0 + wd * (cell + gap)
        lv = level(days[d], peak)
        anim = f' class="c" style="animation-delay:{0.3 + w*0.025:.2f}s"' if lv else ""
        out.append(f'<rect{anim} x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lv]}">'
                   f"<title>{days[d]} on {d}</title></rect>")
        if wd == 0 and day.month != last_month and day.day <= 7:
            out.append(f'<text x="{x}" y="{y0-8}" fill="{MUTED}">{day:%b}</text>')
            last_month = day.month
    for wd, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        out.append(f'<text x="18" y="{y0 + wd*(cell+gap) + 10}" fill="{DIM}">{lab}</text>')
    ly = H - 30
    out.append(f'<text x="{x0 + weeks*(cell+gap) - 5*(cell+gap) - 44}" y="{ly+10}" fill="{DIM}" text-anchor="end">less</text>')
    for i, c in enumerate(LEVELS):
        out.append(f'<rect x="{x0 + weeks*(cell+gap) - (5-i)*(cell+gap) - 36}" y="{ly}" width="{cell}" height="{cell}" rx="3" fill="{c}"/>')
    out += [f'<text x="{x0 + weeks*(cell+gap) - 30}" y="{ly+10}" fill="{DIM}">more</text>', "</svg>"]
    return "\n".join(out)


def commit_count(repo):
    body, headers = get(f"https://api.github.com/repos/{USER}/{repo}/commits?per_page=1", raw=True)
    m = re.search(r'page=(\d+)>; rel="last"', headers.get("Link", ""))
    return int(m.group(1)) if m else len(json.loads(body))


def self_check():
    page = ('<td data-date="2026-01-04" id="a" data-level="0"></td><td data-date="2026-01-05" id="b" data-level="1"></td>'
            '<td data-date="2026-01-06" id="c"></td>'
            '<tool-tip for="a">No contributions on January 4th.</tool-tip>'
            '<tool-tip for="b">3 contributions on January 5th.</tool-tip>'
            '<tool-tip for="c">1 contribution on January 6th.</tool-tip>')
    days = parse_calendar(page)
    assert days == {"2026-01-04": 0, "2026-01-05": 3, "2026-01-06": 1}, days
    assert streaks(days) == (2, 2)
    assert streaks({"a": 1, "b": 1, "c": 0}) == (2, 2)  # empty today keeps the streak
    assert streaks({"a": 1, "b": 0, "c": 0}) == (0, 1)
    assert [level(c, 8) for c in (0, 1, 4, 8)] == [0, 1, 2, 4]


def main():
    self_check()
    days = parse_calendar(get(f"https://github.com/users/{USER}/contributions", raw=True)[0])
    if len(days) < 300:
        sys.exit(f"calendar parse failed: only {len(days)} days found")
    os.makedirs(OUT, exist_ok=True)
    files = {"hero.svg": hero(sum(days.values()), len(PROJECTS)), "activity.svg": graph(days)}
    for i, (repo, name, desc) in enumerate(PROJECTS):
        meta = get(f"https://api.github.com/repos/{USER}/{repo}")
        langs = get(f"https://api.github.com/repos/{USER}/{repo}/languages")
        pushed = dt.datetime.fromisoformat(meta["pushed_at"].replace("Z", "+00:00")).strftime("%b %Y")
        files[f"card-{name}.svg"] = card(name, desc, langs, commit_count(repo), pushed, wide=i == 0)
    for fname, svg in files.items():
        with open(os.path.join(OUT, fname), "w") as f:
            f.write(svg + "\n")
    print("wrote", ", ".join(files), f"| {sum(days.values())} contributions")


if __name__ == "__main__":
    main()
