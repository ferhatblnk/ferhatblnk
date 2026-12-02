"""Draws the profile's toolbox card, in a dark and a light SVG.

Each row is an area of work: what it is for, in one line, and the tools used for it as coloured tags. The content
lives in AREAS below; edit it there. Writes stack-dark.svg and stack-light.svg into the output directory. Standard
library only.
"""

import argparse
import html
import os

WIDTH = 840
LEFT, RIGHT = 40, 40
NARROW, WIDE = set("fijlrtI.,:;'()![] "), set("mwMW@")


def text_width(text: str) -> float:
    """Roughly how wide a tag's text is at 12.5px, so each tag fits its name."""
    width = 0.0
    for c in text:
        if c in NARROW:
            width += 3.9
        elif c in WIDE:
            width += 10.4
        elif c.isupper() or c in "#&+":
            width += 8.4
        elif c.isdigit():
            width += 7.0
        else:
            width += 6.9
    return width

AREAS = [
    ("⚙️", "Backend & architecture", "Services that stay correct as load, tenants and teams grow.",
     [("C#", "#9B4F96"), (".NET", "#512BD4"), ("ASP.NET Core", "#512BD4"), ("EF Core", "#68217A"),
      ("SignalR", "#3A76F0"), ("Clean Architecture", "#8B949E"), ("DDD", "#8B949E"), ("Multi-tenant SaaS", "#8B949E")]),
    ("🔄", "Integrations & background work", "Third-party APIs synced reliably: history, refreshes, retries.",
     [("REST", "#6BA539"), ("GraphQL", "#E10098"), ("Webhooks", "#F78166"), ("OAuth 2.0", "#EB5424"),
      ("Background jobs", "#8B949E"), ("Rate limiting", "#8B949E"), ("Idempotent sync", "#8B949E"),
      ("SyncLane", "#2DD4BF")]),
    ("🛒", "Commerce & business integrations",
     "Built and run in production: orders, inventory, labels, tracking, CRM and calls.",
     [("Amazon SP-API", "#FF9900"), ("Walmart", "#0071CE"), ("Shopify", "#95BF47"), ("TikTok Shop", "#FE2C55"),
      ("ShipStation", "#84C341"), ("EasyPost", "#3D5AFE"), ("ShipsGo", "#1E88E5"), ("HubSpot", "#FF7A59"),
      ("Quo", "#7C3AED")]),
    ("🗄️", "Data", "Schemas, queries and the indexes behind them.",
     [("PostgreSQL", "#4169E1"), ("SQL Server", "#CC2927"), ("MySQL", "#4479A1"), ("Redis", "#FF4438"),
      ("PgBouncer", "#336791"), ("Query tuning", "#8B949E"), ("Migrations", "#8B949E")]),
    ("🧪", "Quality & delivery",
     "Unit, integration, architecture, snapshot and property-based tests against real databases, shipped by pipelines.",
     [("xUnit v3", "#5E1F87"), ("NSubstitute", "#2E8B57"), ("AwesomeAssertions", "#E8A33D"),
      ("Testcontainers", "#2E9AFE"), ("Verify (snapshots)", "#8B949E"), ("FsCheck (property-based)", "#8B949E"),
      ("NetArchTest (architecture)", "#8B949E"), ("Bogus", "#8B949E"), ("Coverlet", "#8B949E"),
      ("GitHub Actions", "#2088FF"), ("GitLab CI", "#FC6D26"), ("Docker", "#2496ED"), ("NuGet", "#004880")]),
    ("📊", "Observability", "Knowing what a system does before a user reports it.",
     [("OpenTelemetry", "#F5A800"), ("Grafana Loki", "#F46800"), ("Health checks", "#8B949E"),
      ("Metrics & traces", "#8B949E"), ("Jira automation", "#0052CC"), ("In-house monitoring platform", "#58A6FF")]),
    ("🖥️", "Frontend & mobile", "The clients that use those APIs.",
     [("TypeScript", "#3178C6"), ("Angular", "#DD0031"), ("React", "#61DAFB"), ("Flutter", "#02569B"),
      ("Dart", "#0175C2"), ("Tailwind CSS", "#06B6D4")]),
    ("🤖", "AI tooling", "Making libraries easy for AI assistants to use correctly.",
     [("MCP servers", "#8B5CF6"), ("Claude Code plugins", "#D97757"), ("llms.txt", "#8B949E"),
      ("Python", "#3776AB"), ("Machine learning (studying)", "#8B949E")]),
]

THEMES = {
    "dark": {"bg": "#0D1117", "border": "#30363D", "rule": "#21262D", "title": "#58A6FF", "head": "#2DD4BF",
             "text": "#8B949E", "tag": "#161B22", "tag_border": "#30363D", "tag_text": "#C9D1D9"},
    "light": {"bg": "#FFFFFF", "border": "#D0D7DE", "rule": "#EAEEF2", "title": "#0969DA", "head": "#0F766E",
              "text": "#57606A", "tag": "#F6F8FA", "tag_border": "#D0D7DE", "tag_text": "#24292F"},
}


def layout(tags: list[tuple[str, str]]) -> list[list[tuple[str, str, float]]]:
    rows, row, x = [], [], LEFT
    for name, colour in tags:
        width = 34 + text_width(name)
        if row and x + width > WIDTH - RIGHT:
            rows.append(row)
            row, x = [], LEFT
        row.append((name, colour, width))
        x += width + 8
    rows.append(row)
    return rows


def render(theme: dict[str, str]) -> str:
    e = html.escape
    body, y = [], 72
    for index, (icon, title, purpose, tags) in enumerate(AREAS):
        if index:
            body.append(f'<line x1="32" y1="{y - 18}" x2="{WIDTH - 32}" y2="{y - 18}" stroke="{theme["rule"]}"/>')
        body.append(f'<text x="{LEFT}" y="{y}" class="head">{icon} {e(title)}</text>')
        body.append(f'<text x="{LEFT}" y="{y + 20}" class="purpose">{e(purpose)}</text>')
        y += 34
        for row in layout(tags):
            x = LEFT
            for name, colour, width in row:
                body.append(f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="24" rx="12" fill="{theme["tag"]}" '
                            f'stroke="{theme["tag_border"]}"/>')
                body.append(f'<circle cx="{x + 14:.1f}" cy="{y + 12}" r="4.5" fill="{colour}"/>')
                body.append(f'<text x="{x + 24:.1f}" y="{y + 16.5}" class="tag">{e(name)}</text>')
                x += width + 8
            y += 32
        y += 30
    height = y - 6
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
        f'role="img" aria-label="Engineering toolbox: the areas I work in and the tools I use for each">',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}",
        f".title{{font-size:15px;font-weight:700;letter-spacing:1px;fill:{theme['title']}}}",
        f".sub{{font-size:12.5px;fill:{theme['text']}}}",
        f".head{{font-size:14px;font-weight:700;fill:{theme['head']}}}",
        f".purpose{{font-size:12.5px;fill:{theme['text']}}}",
        f".tag{{font-size:12.5px;fill:{theme['tag_text']}}}",
        "</style>",
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="14" fill="{theme["bg"]}" '
        f'stroke="{theme["border"]}" stroke-width="1.5"/>',
        f'<text x="{LEFT}" y="34" class="sub">What I build with, and what each part is for.</text>',
    ]
    return "\n".join(head + body + ["</svg>"]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="dist")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(args.out, f"stack-{name}.svg"), "w") as file:
            file.write(render(theme))


if __name__ == "__main__":
    main()
