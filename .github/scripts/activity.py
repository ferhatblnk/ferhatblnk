"""Draws the last 30 days of contributions as an area chart, in a dark and a light SVG.

Reads the contribution calendar from GitHub's GraphQL API with GITHUB_TOKEN, or from a JSON
file of {"YYYY-MM-DD": count} given with --input, and writes activity-dark.svg and
activity-light.svg into the output directory. Standard library only.
"""

import argparse
import datetime as dt
import json
import os
import urllib.error
import urllib.request

DAYS = 30
WIDTH, HEIGHT = 840, 280
LEFT, RIGHT, TOP, BOTTOM = 60, 30, 76, 236

THEMES = {
    "dark": {
        "bg": "#0D1117", "border": "#30363D", "title": "#58A6FF", "text": "#8B949E",
        "grid": "#21262D", "line": "#58A6FF", "fill": "#58A6FF", "dot": "#C9D1D9", "peak": "#F78166",
    },
    "light": {
        "bg": "#FFFFFF", "border": "#D0D7DE", "title": "#0969DA", "text": "#57606A",
        "grid": "#EAEEF2", "line": "#0969DA", "fill": "#0969DA", "dot": "#24292F", "peak": "#CF222E",
    },
}

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def fail(message: str) -> None:
    print(f"::error::{message}")
    raise SystemExit(1)


def fetch(login: str, token: str, now: dt.datetime) -> dict[str, int]:
    start = now.date() - dt.timedelta(days=DAYS - 1)
    body = json.dumps({
        "query": QUERY,
        "variables": {"login": login, "from": f"{start}T00:00:00Z", "to": now.strftime("%Y-%m-%dT%H:%M:%SZ")},
    }).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-activity"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        fail(f"GitHub answered {error.code}: {error.read().decode(errors='replace')[:300]}")
    if data.get("errors"):
        fail(f"GitHub answered with errors: {[e.get('message') for e in data['errors']]}")
    if not data.get("data", {}).get("user"):
        fail(f"No user called '{login}' was found.")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {day["date"]: day["contributionCount"] for week in weeks for day in week["contributionDays"]}


def nice_max(value: int) -> int:
    for step in (4, 8, 12, 20, 40, 60, 80, 100, 200, 400, 800):
        if value <= step:
            return step
    return ((value + 399) // 400) * 400


def render(days: list[tuple[dt.date, int]], theme: dict[str, str]) -> str:
    counts = [count for _, count in days]
    total, peak = sum(counts), max(counts)
    active = sum(1 for count in counts if count)
    top = nice_max(max(peak, 1))
    plot_w, plot_h = WIDTH - LEFT - RIGHT, BOTTOM - TOP
    step = plot_w / (len(days) - 1)

    def x(i: int) -> float:
        return LEFT + i * step

    def y(count: int) -> float:
        return BOTTOM - count / top * plot_h

    points = [(x(i), y(count)) for i, count in enumerate(counts)]
    line = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
    area = f"{LEFT},{BOTTOM} {line} {x(len(days) - 1):.1f},{BOTTOM}"
    peak_index = counts.index(peak)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Contributions over the last {DAYS} days: '
        f'{total} in all, {peak} on the busiest day">',
        "<defs>",
        f'<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{theme["fill"]}" stop-opacity="0.45"/>'
        f'<stop offset="100%" stop-color="{theme["fill"]}" stop-opacity="0.02"/></linearGradient>',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}",
        f".title{{font-size:15px;font-weight:700;letter-spacing:1px;fill:{theme['title']}}}",
        f".sub{{font-size:12px;fill:{theme['text']}}}",
        f".axis{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:10.5px;fill:{theme['text']}}}",
        f".line{{fill:none;stroke:{theme['line']};stroke-width:2.2;stroke-linejoin:round;stroke-linecap:round;"
        "stroke-dasharray:2000;stroke-dashoffset:2000;animation:draw 2.2s ease-out forwards}",
        ".area{opacity:0;animation:show 1.2s ease-out 0.8s forwards}",
        "@keyframes draw{to{stroke-dashoffset:0}}@keyframes show{to{opacity:1}}",
        "</style>",
        "</defs>",
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="14" '
        f'fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1.5"/>',
        f'<text x="{LEFT}" y="34" class="title">ACTIVITY · LAST {DAYS} DAYS</text>',
        f'<text x="{LEFT}" y="54" class="sub">{total} contributions   ·   {total / len(days):.1f} a day   ·   '
        f'busiest day {peak}   ·   active on {active} of {len(days)} days</text>',
    ]
    for k in range(5):
        value = top * k // 4
        gy = y(value)
        parts.append(f'<line x1="{LEFT}" y1="{gy:.1f}" x2="{WIDTH - RIGHT}" y2="{gy:.1f}" stroke="{theme["grid"]}"/>')
        parts.append(f'<text x="{LEFT - 10}" y="{gy + 4:.1f}" text-anchor="end" class="axis">{value}</text>')
    for i, (day, _) in enumerate(days):
        if i % 5 == 0 or i == len(days) - 1:
            parts.append(f'<text x="{x(i):.1f}" y="{BOTTOM + 20}" text-anchor="middle" class="axis">'
                         f'{day.strftime("%b")} {day.day}</text>')
    parts.append(f'<polygon class="area" points="{area}" fill="url(#fill)"/>')
    parts.append(f'<polyline class="line" points="{line}"/>')
    for i, (px, py) in enumerate(points):
        if counts[i]:
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.6" fill="{theme["dot"]}"/>')
    px, py = points[peak_index]
    if peak:
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="none" stroke="{theme["peak"]}" stroke-width="2"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    parser.add_argument("--input", help="a JSON file of {date: count} instead of the API")
    parser.add_argument("--out", default="dist")
    args = parser.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    today = now.date()
    if not args.input and not args.login:
        fail("No login: pass --login or run in GitHub Actions.")
    if args.input:
        with open(args.input) as file:
            calendar = json.load(file)
    else:
        calendar = fetch(args.login, os.environ.get("GITHUB_TOKEN", ""), now)

    days = [(d, calendar.get(d.isoformat(), 0))
            for d in (today - dt.timedelta(days=DAYS - 1 - i) for i in range(DAYS))]
    os.makedirs(args.out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(args.out, f"activity-{name}.svg"), "w") as file:
            file.write(render(days, theme))


if __name__ == "__main__":
    main()
