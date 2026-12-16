#!/usr/bin/env python3
"""Syncs GitHub's real contribution calendar into assets/hero.svg."""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERO_SVG = ROOT / "assets" / "hero.svg"

GRAPHQL_URL = "https://api.github.com/graphql"
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
  }
}
"""

# Avatar-matched pastel cyber palette (NONE -> FOURTH_QUARTILE)
LEVEL_STYLE = {
    "NONE": ("#1A2133", ""),
    "FIRST_QUARTILE": ("#2B4470", ""),
    "SECOND_QUARTILE": ("#3B8BEB", "px-b"),
    "THIRD_QUARTILE": ("#56CCF2", "px-a"),
    "FOURTH_QUARTILE": ("#FFBE98", "px-c"),
}


def fetch_calendar(username: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode(
        "utf-8"
    )
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "P-Aek-profile-sync",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_grid_svg(weeks: list) -> str:
    # Keep the latest 52 weeks so it aligns cleanly inside the 784px matrix box
    recent_weeks = weeks[-52:]
    start_x = 44.0
    step_x = 14.5
    start_y = 216
    step_y = 13

    lines = []
    for col_idx, week in enumerate(recent_weeks):
        x = round(start_x + col_idx * step_x, 1)
        for day_idx, day in enumerate(week.get("contributionDays", [])[:7]):
            y = start_y + day_idx * step_y
            level = day.get("contributionLevel", "NONE")
            color, base_cls = LEVEL_STYLE.get(level, ("#1A2133", ""))
            # Stagger animation classes slightly by column for a subtle cyber wave
            cls_attr = ""
            if base_cls:
                variant = ["px-a", "px-b", "px-c", "px-d"][(col_idx + day_idx) % 4]
                cls_attr = f' class="{variant}"'
            lines.append(
                f'    <rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="{color}"{cls_attr} />'
            )
    return "\n".join(lines)


def update_svg(total: int, weeks: list) -> None:
    svg = HERO_SVG.read_text(encoding="utf-8")

    meta_block = (
        "<!-- CONTRIB_META_START -->\n"
        f'    <text x="44" y="206" class="font-mono" font-size="10.5" fill="#9BA7BE">'
        f'<tspan fill="#FFBE98" font-weight="700">{total:,}</tspan> CONTRIBUTIONS · LAST 12 MONTHS</text>\n'
        "    <!-- CONTRIB_META_END -->"
    )
    grid_block = (
        "<!-- CONTRIB_GRID_START -->\n"
        f"{build_grid_svg(weeks)}\n"
        "    <!-- CONTRIB_GRID_END -->"
    )

    svg_updated, n1 = re.subn(
        r"<!-- CONTRIB_META_START -->.*?<!-- CONTRIB_META_END -->",
        meta_block,
        svg,
        flags=re.DOTALL,
    )
    svg_updated, n2 = re.subn(
        r"<!-- CONTRIB_GRID_START -->.*?<!-- CONTRIB_GRID_END -->",
        grid_block,
        svg_updated,
        flags=re.DOTALL,
    )
    if n1 != 1 or n2 != 1:
        raise RuntimeError(
            "Could not find CONTRIB_META/CONTRIB_GRID markers in assets/hero.svg"
        )

    HERO_SVG.write_text(svg_updated, encoding="utf-8")


def main() -> int:
    username = os.environ.get("GH_USERNAME", "P-Aek")
    token = os.environ.get("CONTRIB_TOKEN") or os.environ.get("GITHUB_TOKEN")

    if "--demo" in sys.argv:
        # Generate a realistic 52x7 demo calendar for local preview without a token
        pattern = {
            (2, 0): "THIRD_QUARTILE",
            (2, 1): "FIRST_QUARTILE",
            (1, 3): "SECOND_QUARTILE",
            (1, 6): "FIRST_QUARTILE",
            (8, 3): "FOURTH_QUARTILE",
            (8, 4): "SECOND_QUARTILE",
            (7, 4): "THIRD_QUARTILE",
            (9, 4): "THIRD_QUARTILE",
            (13, 5): "SECOND_QUARTILE",
            (13, 6): "SECOND_QUARTILE",
            (16, 5): "FIRST_QUARTILE",
            (18, 6): "FIRST_QUARTILE",
            (30, 3): "FIRST_QUARTILE",
            (30, 4): "THIRD_QUARTILE",
            (31, 6): "FIRST_QUARTILE",
            (32, 2): "FIRST_QUARTILE",
            (32, 5): "FIRST_QUARTILE",
            (33, 1): "FIRST_QUARTILE",
            (35, 3): "FIRST_QUARTILE",
            (35, 4): "FOURTH_QUARTILE",
            (35, 5): "FIRST_QUARTILE",
            (36, 2): "FIRST_QUARTILE",
            (44, 3): "FIRST_QUARTILE",
            (44, 4): "FIRST_QUARTILE",
            (45, 5): "FIRST_QUARTILE",
            (46, 1): "FIRST_QUARTILE",
            (46, 5): "SECOND_QUARTILE",
            (47, 1): "FIRST_QUARTILE",
            (47, 5): "THIRD_QUARTILE",
            (48, 2): "FOURTH_QUARTILE",
            (48, 3): "THIRD_QUARTILE",
            (48, 5): "SECOND_QUARTILE",
            (48, 6): "SECOND_QUARTILE",
            (49, 0): "FOURTH_QUARTILE",
            (49, 2): "THIRD_QUARTILE",
            (49, 3): "THIRD_QUARTILE",
            (49, 5): "SECOND_QUARTILE",
            (50, 0): "FIRST_QUARTILE",
            (51, 0): "FIRST_QUARTILE",
            (51, 4): "THIRD_QUARTILE",
        }
        weeks = []
        for col in range(52):
            days = []
            for row in range(7):
                lvl = pattern.get((col, row), "NONE")
                days.append(
                    {"contributionCount": 0, "contributionLevel": lvl, "date": ""}
                )
            weeks.append({"contributionDays": days})
        update_svg(310, weeks)
        print("Updated assets/hero.svg with demo 52x7 calendar.")
        return 0

    if not token:
        print(
            "Error: set CONTRIB_TOKEN or GITHUB_TOKEN environment variable.",
            file=sys.stderr,
        )
        return 1

    calendar = fetch_calendar(username, token)
    update_svg(calendar["totalContributions"], calendar["weeks"])
    print(
        f"Synced {calendar['totalContributions']} contributions for {username} into assets/hero.svg"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
