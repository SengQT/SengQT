#!/usr/bin/env python3
"""Profile README images (stdlib only).

  build.py                         cards + activity graph into assets/ (daily workflow)
  build.py status cooking|online|offline THEME_DIR OUT_DIR [SONG]   fastfetch header for the `status` branch
                                   (laptop); SONG is "artist<TAB>title" from playerctl
  build.py stale OUT_DIR           mark the header offline if the laptop stopped reporting (workflow)
"""
import base64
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
               "CSS": "#8a63d2", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "QML": "#44a51c"}

# (repo, display name, description) - descriptions kept here so the cards read the same everywhere.
# repo is "name" under USER or "owner/name"; the first two cards are full width.
PROJECTS = [
    ("sakura-dotfiles-rework-by-seng", "dotfiles-rework",
     "A complete Hyprland desktop for Arch Linux: login and lock screens, bar, dock, 6 switchable "
     "themes and a Wi-Fi panel. Helpers ported from Python to Rust, one-script installer."),
    ("STEP-Projects/Aws-final", "Aws-final",
     "School final project: track company equipment taken to events. Installable PWA that scans "
     "barcodes to check out, verify and return items; admin dashboard catches what is overdue or missing. "
     "Next.js, TypeScript, PostgreSQL on AWS RDS, S3, Amplify."),
    ("codexandria", "Codexandria",
     "VS Code extension with offline beginner guides on writing code and building apps in 15 languages, "
     "plus starter projects and search over your own docs."),
    ("AoooTerminalErrorSound", "AoooTerminalErrorSound",
     "Plays a sound clip every time a terminal command exits non-zero."),
    ("NetworkTools", "NetworkTools",
     "Multi-threaded port scanner: full 65535 range, JSON reports, zero dependencies."),
    ("Homelab", "Homelab",
     "Self-hosted Docker stacks on a Tailscale-only Arch box: media, notes, notifications and "
     "monitoring. Sanitized configs, secrets never committed."),
    ("pinboard", "pinboard",
     "A sticky note pinned to the Hyprland desktop: tick off to-dos, keep a dated history and export it "
     "to a spreadsheet."),
    ("days-left", "days-left",
     "Birthdays and other yearly dates with the days left, shown on Hyprland after login or opening the lid."),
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


# `fastfetch` on the laptop; live or private lines (uptime, memory/disk use, local IP, battery) left out
FASTFETCH = [
    ("OS", "Arch Linux x86_64"), ("Host", "ASUS TUF Gaming A17 FA706QM"), ("Kernel", "Linux 7.3.11-arch1-2"),
    ("Packages", "1111 (pacman)"), ("Shell", "bash 5.3.20"), ("Display", "1920x1080 @ 144 Hz [Built-in]"),
    ("Window Manager", "Hyprland 0.57.2 (Wayland)"), ("Terminal", "kitty"),
    ("CPU", "AMD Ryzen 7 5800H (16) @ 4.46 GHz"), ("GPU 1", "NVIDIA GeForce RTX 3060 Laptop GPU [Discrete]"),
    ("GPU 2", "AMD Radeon Vega Mobile Series [Integrated]"), ("Memory", "15.02 GiB"), ("Locale", "en_US.UTF-8"),
]
STALE_AFTER = 20 * 60  # no heartbeat for this long -> shown offline


def read_theme(theme_dir):
    """{name, bg, fg, c: [color0..15]} from a sakura-themes folder (theme.conf + kitty.conf)."""
    kitty = dict(re.findall(r"^(\w+)\s+(#[0-9a-fA-F]{6})", open(os.path.join(theme_dir, "kitty.conf")).read(), re.M))
    name = re.search(r'^NAME="([^"]+)"', open(os.path.join(theme_dir, "theme.conf")).read(), re.M).group(1)
    return {"name": name, "bg": kitty["background"], "fg": kitty["foreground"],
            "c": [kitty[f"color{i}"] for i in range(16)]}


def picture():
    """Your own picture for the logo slot, like kitty-greeting.sh does; none -> text only."""
    for ext, mime in (("png", "png"), ("jpg", "jpeg"), ("jpeg", "jpeg"), ("webp", "webp")):
        p = os.path.join(OUT, f"fastfetch.{ext}")
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f"data:image/{mime};base64," + base64.b64encode(f.read()).decode()
    return None


def hero(t, online, seen, song=None, cooking=False):
    """The kitty window running fastfetch, in theme t, with the cooking / online / last-seen status."""
    c, fg = t["c"], t["fg"]
    lh, cw, t0 = 19, 7.82, 1.4
    mods = list(FASTFETCH)
    if online and song:  # fastfetch's own Media module format: "title - artist"
        artist, title = song
        text = f"{title} - {artist}" if artist else title
        mods.append(("Media", text if len(text) <= 70 else text[:69] + "…"))
    rows = 2 + len(mods) + 3  # title, separator, modules, break, 2 colour rows
    img = picture()
    pw = rows * 2 * cw if img else 0  # fastfetch sizes the picture in cells: height = lines, width = 2x
    ix = 28 + (pw + 3 * cw if img else 0)
    W, H = 900, 92 + rows * lh + 40
    label = "cooking" if cooking else "online" if online else "offline"
    status = (f'<tspan fill="{c[3 if cooking else 2]}">●</tspan> {label}' if online else f"○ offline · last seen {esc(seen)}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FONT}" font-size="13" role="img" aria-label="sengqt@sengqt running fastfetch in the '
           f'{esc(t["name"])} theme, {label}">',
           "<style>text{white-space:pre}.f{opacity:0;animation:in .35s ease-out forwards}"
           "@keyframes in{from{opacity:0;transform:translateX(-4px)}to{opacity:1;transform:none}}"
           "@media (prefers-reduced-motion:reduce){.f{animation:none;opacity:1}}</style>",
           f'<rect width="{W}" height="{H}" rx="12" fill="{t["bg"]}" stroke="#fff" stroke-opacity=".08"/>',
           f'<path d="M0 12a12 12 0 0 1 12-12h{W-24}a12 12 0 0 1 12 12v24H0z" fill="{c[0]}"/>']
    out += [f'<circle cx="{22+i*18}" cy="18" r="5" fill="{c[8]}"/>' for i in range(3)]
    out += [f'<text x="{W/2}" y="22" fill="{c[8]}" text-anchor="middle">kitty · {esc(t["name"])}</text>',
            f'<text x="{W-20}" y="22" fill="{c[8] if not online else fg}" text-anchor="end">{status}</text>']
    prompt = "[sengqt@sengqt ~]$ "
    steps = ";".join(str(round(i * cw, 1)) for i in range(len("fastfetch") + 1))
    out += [f'<clipPath id="t"><rect x="{28+len(prompt)*cw:.1f}" y="50" width="0" height="20">'
            f'<animate attributeName="width" values="{steps}" dur=".9s" begin=".3s" fill="freeze" calcMode="discrete"/>'
            "</rect></clipPath>",
            f'<text x="28" y="64" fill="{fg}">{prompt}</text>',
            f'<text x="{28+len(prompt)*cw:.1f}" y="64" fill="{fg}" clip-path="url(#t)">fastfetch</text>']
    if img:
        out += [f'<clipPath id="p"><rect x="28" y="79" width="{pw:.0f}" height="{rows*lh}" rx="6"/></clipPath>',
                f'<image class="f" style="animation-delay:{t0}s" href="{img}" x="28" y="79" width="{pw:.0f}" '
                f'height="{rows*lh}" preserveAspectRatio="xMidYMid slice" clip-path="url(#p)"/>']

    def line(i, body):
        return f'<g class="f" style="animation-delay:{t0+.2+i*.09:.2f}s">{body}</g>'

    def y(i):
        return 92 + i * lh

    # fastfetch colours from config.jsonc: title "95" = color13, keys "91" = color9, values foreground
    out.append(line(0, f'<text x="{ix:.1f}" y="{y(0)}" font-weight="700"><tspan fill="{c[13]}">sengqt</tspan>'
                       f'<tspan fill="{fg}">@</tspan><tspan fill="{c[13]}">sengqt</tspan></text>'))
    out.append(line(1, f'<text x="{ix:.1f}" y="{y(1)}" fill="{fg}">-------------</text>'))
    for i, (k, v) in enumerate(mods, start=2):
        out.append(line(i, f'<text x="{ix:.1f}" y="{y(i)}"><tspan fill="{c[9]}" font-weight="700">{esc(k)}</tspan>'
                           f'<tspan fill="{fg}">: {esc(v)}</tspan></text>'))
        if k == "Media":  # little equalizer after the song
            x0 = ix + (len(k) + 2 + len(v) + 2) * cw
            out.append(line(i, "".join(
                f'<rect x="{x0 + b*5:.1f}" y="{y(i)-11}" width="3" height="11" fill="{c[10]}">'
                f'<animate attributeName="height" values="{hv}" dur="{.8 + b*.17:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="y" values="{";".join(str(y(i) - int(h)) for h in hv.split(";"))}" '
                f'dur="{.8 + b*.17:.2f}s" repeatCount="indefinite"/></rect>'
                for b, hv in enumerate(["3;11;5;9;3", "8;3;11;4;8", "5;9;3;11;5", "10;4;8;3;10"]))))
    blocks = "".join(f'<rect x="{ix + col*3*cw:.1f}" y="{y(len(mods) + 3 + r) - 13}" width="{3*cw:.1f}" '
                     f'height="{lh}" fill="{c[r*8+col]}"/>' for r in range(2) for col in range(8))
    out.append(line(len(mods) + 3, blocks))
    py = H - 20
    out += [f'<g class="f" style="animation-delay:{t0+1.8:.2f}s"><text x="28" y="{py}" fill="{fg}">{prompt}</text></g>',
            f'<rect x="{28+len(prompt)*cw:.1f}" y="{py-12}" width="8" height="15" fill="{fg}" fill-opacity="0">'
            '<animate attributeName="fill-opacity" values="0;1;1;0;0" keyTimes="0;.01;.5;.51;1" dur="1.1s" '
            f'begin="{t0+1.8}s" repeatCount="indefinite"/></rect>',
            "</svg>"]
    return "\n".join(out)


def write_status(out_dir, theme, online, ts, song=None, cooking=False):
    seen = dt.datetime.fromtimestamp(ts).astimezone().strftime("%-d %b %H:%M %Z")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "hero.svg"), "w") as f:
        f.write(hero(theme, online, seen, song, cooking) + "\n")
    with open(os.path.join(out_dir, "state.json"), "w") as f:
        json.dump({"theme": theme, "online": online, "ts": ts, "seen": seen, "song": song}, f)


def is_stale(state, now):
    return state["online"] and now - state["ts"] > STALE_AFTER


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


def full_name(repo):
    return repo if "/" in repo else f"{USER}/{repo}"


def commit_count(repo):
    body, headers = get(f"https://api.github.com/repos/{full_name(repo)}/commits?per_page=1", raw=True)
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
    assert is_stale({"online": True, "ts": 0}, STALE_AFTER + 1)
    assert not is_stale({"online": True, "ts": 0}, STALE_AFTER)
    assert not is_stale({"online": False, "ts": 0}, 10**9)
    assert full_name("a/b") == "a/b" and full_name("b") == f"{USER}/b"


def main():
    self_check()
    days = parse_calendar(get(f"https://github.com/users/{USER}/contributions", raw=True)[0])
    if len(days) < 300:
        sys.exit(f"calendar parse failed: only {len(days)} days found")
    os.makedirs(OUT, exist_ok=True)
    files = {"activity.svg": graph(days)}
    for i, (repo, name, desc) in enumerate(PROJECTS):
        meta = get(f"https://api.github.com/repos/{full_name(repo)}")
        langs = get(f"https://api.github.com/repos/{full_name(repo)}/languages")
        pushed = dt.datetime.fromisoformat(meta["pushed_at"].replace("Z", "+00:00")).strftime("%b %Y")
        files[f"card-{name}.svg"] = card(name, desc, langs, commit_count(repo), pushed, wide=i < 2)
    for fname, svg in files.items():
        with open(os.path.join(OUT, fname), "w") as f:
            f.write(svg + "\n")
    print("wrote", ", ".join(files), f"| {sum(days.values())} contributions")


def status_main(args):
    self_check()
    if args[0] == "stale":  # prints "changed" when it rewrote the header as offline
        path = os.path.join(args[1], "state.json")
        state = json.load(open(path))
        if is_stale(state, dt.datetime.now().timestamp()):
            write_status(args[1], state["theme"], False, state["ts"])
            print("changed")
        return
    if len(args) not in (4, 5) or args[1] not in ("cooking", "online", "offline"):
        sys.exit(__doc__)
    song = tuple(args[4].split("\t", 1)) if len(args) == 5 and "\t" in args[4] else None
    write_status(args[3], read_theme(args[2]), args[1] != "offline", dt.datetime.now().timestamp(), song,
                 cooking=args[1] == "cooking")


if __name__ == "__main__":
    status_main(sys.argv[1:]) if sys.argv[1:] else main()
