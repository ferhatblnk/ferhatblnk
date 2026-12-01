"""Draws the profile's metrics card, in a dark and a light SVG.

Reads the numbers from GitHub's GraphQL API with METRICS_TOKEN (or GITHUB_TOKEN), or from a
JSON file given with --input, and writes card-dark.svg and card-light.svg into the output
directory. Standard library only.
"""

import argparse
import base64
import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request

WIDTH, HEIGHT = 840, 430

THEMES = {
    "dark": {
        "bg": "#0D1117", "border": "#30363D", "rule": "#21262D", "name": "#58A6FF", "head": "#2DD4BF",
        "label": "#C9D1D9", "value": "#F0F6FC", "muted": "#8B949E", "track": "#21262D",
        "levels": ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"],
    },
    "light": {
        "bg": "#FFFFFF", "border": "#D0D7DE", "rule": "#EAEEF2", "name": "#0969DA", "head": "#0F766E",
        "label": "#24292F", "value": "#1F2328", "muted": "#57606A", "track": "#EAEEF2",
        "levels": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
    },
}


def fail(message: str) -> None:
    print(f"::error::{message}")
    raise SystemExit(1)


def graphql(token: str, query: str, variables: dict) -> dict:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-card"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        fail(f"GitHub answered {error.code}: {error.read().decode(errors='replace')[:300]}")
    if data.get("errors"):
        fail(f"GitHub answered with errors: {[e.get('message') for e in data['errors']]}")
    return data["data"]


PROFILE = """
query($login: String!) {
  user(login: $login) {
    name login avatarUrl(size: 120) createdAt
    followers { totalCount }
    following { totalCount }
    starredRepositories { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(includeUserRepositories: true, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount totalDiskUsage
      nodes {
        stargazerCount forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def collect(login: str, token: str) -> dict:
    user = graphql(token, PROFILE, {"login": login})["user"]
    if not user:
        fail(f"No user called '{login}' was found.")

    created = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    years = range(created.year, now.year + 1)
    parts = []
    for year in years:
        start = max(created, dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
        end = min(now, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        parts.append(f'y{year}: contributionsCollection(from: "{start:%Y-%m-%dT%H:%M:%SZ}", '
                     f'to: "{end:%Y-%m-%dT%H:%M:%SZ}") {{ totalCommitContributions '
                     f'restrictedContributionsCount totalPullRequestReviewContributions }}')
    history = graphql(token, f'query($login: String!) {{ user(login: $login) {{ {" ".join(parts)} }} }}',
                      {"login": login})["user"]
    commits = sum(y["totalCommitContributions"] + y["restrictedContributionsCount"] for y in history.values())
    reviews = sum(y["totalPullRequestReviewContributions"] for y in history.values())

    languages: dict[str, dict] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            entry = languages.setdefault(edge["node"]["name"], {"size": 0, "color": edge["node"]["color"]})
            entry["size"] += edge["size"]

    days = [day for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]
            for day in week["contributionDays"]]

    with urllib.request.urlopen(urllib.request.Request(
            user["avatarUrl"], headers={"User-Agent": "profile-card"}), timeout=30) as response:
        avatar = f"data:{response.headers.get_content_type()};base64,{base64.b64encode(response.read()).decode()}"

    return {
        "name": user["name"] or user["login"],
        "years": int((now - created).days // 365.25),
        "avatar": avatar,
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "starred": user["starredRepositories"]["totalCount"],
        "contributed_to": user["repositoriesContributedTo"]["totalCount"],
        "commits": commits,
        "reviews": reviews,
        "pull_requests": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "repositories": user["repositories"]["totalCount"],
        "disk_mb": user["repositories"]["totalDiskUsage"] / 1024,
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "forks": sum(r["forkCount"] for r in user["repositories"]["nodes"]),
        "languages": sorted(({"name": k, **v} for k, v in languages.items()), key=lambda l: -l["size"]),
        "recent": [day["contributionCount"] for day in days[-28:]],
    }


def level(count: int) -> int:
    return 0 if count == 0 else 1 if count < 4 else 2 if count < 10 else 3 if count < 20 else 4


def number(value: float) -> str:
    return f"{value:,.0f}"


def render(stats: dict, theme: dict) -> str:
    e = html.escape
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" aria-label="GitHub metrics of {e(stats["name"])}">',
        "<defs><clipPath id=\"avatar\"><circle cx=\"66\" cy=\"60\" r=\"26\"/></clipPath><style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}",
        f".name{{font-size:20px;font-weight:700;fill:{theme['name']}}}",
        f".sub{{font-size:12.5px;fill:{theme['muted']}}}",
        f".head{{font-size:14px;font-weight:700;fill:{theme['head']}}}",
        f".label{{font-size:13px;fill:{theme['label']}}}",
        f".value{{font-size:13px;font-weight:700;fill:{theme['value']}}}",
        f".legend{{font-size:12.5px;fill:{theme['label']}}}",
        ".bar{transform-origin:left;animation:grow 1.4s ease-out both}@keyframes grow{from{transform:scaleX(0)}}",
        "</style></defs>",
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="14" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1.5"/>',
        f'<circle cx="66" cy="60" r="28.5" fill="none" stroke="{theme["name"]}" stroke-width="2"/>',
        f'<image href="{stats["avatar"]}" x="40" y="34" width="52" height="52" clip-path="url(#avatar)"/>',
        f'<text x="108" y="56" class="name">{e(stats["name"])}</text>',
        f'<text x="108" y="78" class="sub">Joined GitHub {stats["years"]} years ago  ·  '
        f'Followed by {number(stats["followers"])} users</text>',
    ]

    size, gap = 11, 3
    right = WIDTH - 40
    left = right - 14 * size - 13 * gap
    for i, count in enumerate(stats["recent"][-28:]):
        row, col = divmod(i, 14)
        out.append(f'<rect x="{left + col * (size + gap)}" y="{38 + row * (size + gap)}" width="{size}" height="{size}" '
                   f'rx="2.5" fill="{theme["levels"][level(count)]}"/>')
    out.append(f'<text x="{right}" y="82" text-anchor="end" class="sub">Contributed to '
               f'{number(stats["contributed_to"])} repos</text>')
    out.append(f'<line x1="32" y1="108" x2="{WIDTH - 32}" y2="108" stroke="{theme["rule"]}"/>')

    columns = [
        ("📈 Activity", [("Commits", stats["commits"]), ("Pull requests reviewed", stats["reviews"]),
                         ("Pull requests opened", stats["pull_requests"]), ("Issues opened", stats["issues"])]),
        ("👥 Community", [("Followers", stats["followers"]), ("Following", stats["following"]),
                          ("Starred repositories", stats["starred"]), ("Contributions this year", stats["contributions"])]),
        ("📦 Repositories", [("Public repositories", stats["repositories"]), ("Disk usage", f'{stats["disk_mb"]:,.1f} MB'),
                             ("Stargazers", stats["stars"]), ("Forks", stats["forks"])]),
    ]
    for c, (title, rows) in enumerate(columns):
        x = 40 + c * 262
        out.append(f'<text x="{x}" y="140" class="head">{title}</text>')
        for r, (label, value) in enumerate(rows):
            y = 168 + r * 24
            shown = value if isinstance(value, str) else number(value)
            out.append(f'<text x="{x}" y="{y}" class="label">{label}</text>')
            out.append(f'<text x="{x + 225}" y="{y}" text-anchor="end" class="value">{shown}</text>')
    out.append(f'<line x1="32" y1="276" x2="{WIDTH - 32}" y2="276" stroke="{theme["rule"]}"/>')

    out.append('<text x="40" y="308" class="head">⚡ Most used languages</text>')
    top = stats["languages"][:6]
    total = sum(l["size"] for l in stats["languages"]) or 1
    bar_x, bar_w = 40, WIDTH - 80
    out.append(f'<rect x="{bar_x}" y="322" width="{bar_w}" height="12" rx="6" fill="{theme["track"]}"/>')
    out.append(f'<clipPath id="track"><rect x="{bar_x}" y="322" width="{bar_w}" height="12" rx="6"/></clipPath>')
    out.append('<g clip-path="url(#track)" class="bar">')
    x = bar_x
    for lang in top:
        w = bar_w * lang["size"] / total
        out.append(f'<rect x="{x:.1f}" y="322" width="{w + 0.6:.1f}" height="12" fill="{lang["color"] or theme["muted"]}"/>')
        x += w
    out.append("</g>")
    for i, lang in enumerate(top):
        row, col = divmod(i, 3)
        lx, ly = 40 + col * 262, 366 + row * 28
        out.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{lang["color"] or theme["muted"]}"/>')
        out.append(f'<text x="{lx + 18}" y="{ly}" class="legend">{e(lang["name"])} '
                   f'<tspan font-weight="700">({lang["size"] / total * 100:.1f}%)</tspan></text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    parser.add_argument("--input", help="a JSON file of the numbers instead of the API")
    parser.add_argument("--out", default="dist")
    args = parser.parse_args()

    if args.input:
        with open(args.input) as file:
            stats = json.load(file)
    else:
        token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
        if not args.login or not token:
            fail("A login and a token are needed: run in GitHub Actions or pass --login with GITHUB_TOKEN set.")
        stats = collect(args.login, token)

    os.makedirs(args.out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(args.out, f"card-{name}.svg"), "w") as file:
            file.write(render(stats, theme))


if __name__ == "__main__":
    main()
