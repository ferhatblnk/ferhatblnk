"""Draws the profile's NuGet packages card, in a dark and a light SVG.

Each row is a package: its name, the latest version and total downloads read from the NuGet search API, and one line
on what it is. The packages live in PACKAGES below; edit them there. If NuGet cannot be reached, the row still shows,
without numbers. Writes nuget-dark.svg and nuget-light.svg into the output directory. Standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import urllib.parse
import urllib.request

WIDTH = 840
LEFT, RIGHT = 40, 40
SEARCH = "https://azuresearch-usnc.nuget.org/query?"

PACKAGES = [
    ("Testcontainers.Vault", "The official Vault module of Testcontainers for .NET. I wrote it (#1801)."),
    ("SyncLane", "The engine: sync jobs against external APIs from one PostgreSQL table."),
    ("SyncLane.Http", "Declarative HTTP recipes: no request code for paged JSON APIs."),
    ("SyncLane.AspNetCore", "The monitor over HTTP, in the host's OpenAPI document."),
    ("SyncLane.Cli", "synclane: a recipe from a curl, tested in two pages, served to AI assistants over MCP."),
    ("Drydock.Testcontainers.Vault", "The community module Testcontainers.Vault grew from. Deprecated, still the option for OpenBao."),
]

THEMES = {
    "dark": {"bg": "#0D1117", "border": "#30363D", "rule": "#21262D", "name": "#58A6FF", "text": "#8B949E",
             "tag": "#161B22", "tag_border": "#30363D", "version": "#C9D1D9", "downloads": "#3FB950"},
    "light": {"bg": "#FFFFFF", "border": "#D0D7DE", "rule": "#EAEEF2", "name": "#0969DA", "text": "#57606A",
              "tag": "#F6F8FA", "tag_border": "#D0D7DE", "version": "#24292F", "downloads": "#1A7F37"},
}


def lookup(package: str) -> tuple[str, int] | None:
    query = urllib.parse.urlencode({"q": f"packageid:{package}", "prerelease": "false", "semVerLevel": "2.0.0"})
    request = urllib.request.Request(SEARCH + query, headers={"User-Agent": "profile-nuget-card"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)["data"]
    except (OSError, ValueError, KeyError):
        return None
    match = next((item for item in data if item["id"].lower() == package.lower()), None)
    return (match["version"], match["totalDownloads"]) if match else None


def downloads(count: int) -> str:
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}k"
    return str(count)


def render(rows: list[tuple[str, str, tuple[str, int] | None]], theme: dict[str, str]) -> str:
    e = html.escape
    body, y = [], 74
    for index, (package, purpose, stats) in enumerate(rows):
        if index:
            body.append(f'<line x1="32" y1="{y - 24}" x2="{WIDTH - 32}" y2="{y - 24}" stroke="{theme["rule"]}"/>')
        body.append(f'<text x="{LEFT}" y="{y}" class="name">{e(package)}</text>')
        if stats:
            version, count = stats
            label = f"v{version}"
            width = 18 + 7.2 * len(label)
            x = WIDTH - RIGHT - width
            body.append(f'<text x="{x - 14:.1f}" y="{y}" text-anchor="end" class="downloads">'
                        f'↓ {downloads(count)}</text>')
            body.append(f'<rect x="{x:.1f}" y="{y - 16}" width="{width:.1f}" height="22" rx="11" '
                        f'fill="{theme["tag"]}" stroke="{theme["tag_border"]}"/>')
            body.append(f'<text x="{x + width / 2:.1f}" y="{y - 1}" text-anchor="middle" class="version">'
                        f'{e(label)}</text>')
        body.append(f'<text x="{LEFT}" y="{y + 21}" class="purpose">{e(purpose)}</text>')
        y += 66
    height = y - 26
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
        f'role="img" aria-label="NuGet packages I publish or wrote, with their latest version and downloads">',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}",
        f".sub{{font-size:12.5px;fill:{theme['text']}}}",
        f".name{{font-size:14px;font-weight:700;fill:{theme['name']}}}",
        f".purpose{{font-size:12.5px;fill:{theme['text']}}}",
        f".version{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11.5px;fill:{theme['version']}}}",
        f".downloads{{font-size:12.5px;font-weight:700;fill:{theme['downloads']}}}",
        "</style>",
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="14" fill="{theme["bg"]}" '
        f'stroke="{theme["border"]}" stroke-width="1.5"/>',
        f'<text x="{LEFT}" y="34" class="sub">Packages I publish, and the official module I wrote. Updated daily from NuGet.</text>',
    ]
    return "\n".join(head + body + ["</svg>"]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="dist")
    args = parser.parse_args()
    rows = [(package, purpose, lookup(package)) for package, purpose in PACKAGES]
    os.makedirs(args.out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(args.out, f"nuget-{name}.svg"), "w") as file:
            file.write(render(rows, theme))


if __name__ == "__main__":
    main()
