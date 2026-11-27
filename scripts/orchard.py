"""Render the arcade orchard from this month's GitHub commit contributions."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

STAGES = [(0, "Seed"), (1, "Sprout"), (5, "Sapling"), (15, "Blossom"), (30, "Lemons")]
PALETTE = {
    "t": "#926147", "d": "#25705b", "g": "#48ad73",
    "l": "#94d578", "f": "#ffda43", "b": "#fff2ec",
}
SPRITES = [
    ["gg", "tt"],
    ["....lg", "gg.ll.", ".ggt..", "...t.."],
    [".....lg..", "...lgg...", ".llgg....", "..dgt.llg", "....tgg..", "....t....", "....t...."],
]
CROWN = [
    ".....llggg.....", "...llggggggg...", "..lggggllgggd..", ".lgggggllggggd.",
    "lgglgllgggggggd", "lggggggggllgggd", ".dgggggggggggd.", "..ddggddgggdd..",
    "....t..t..t....", ".....t.t.t.....", "......ttt......", ".......t.......", ".......t.......",
]
FRUIT = [(4, 2), (9, 3), (2, 5), (11, 5), (6, 6)]


def month_commits(owner, token, now):
    query = """query($owner: String!, $start: DateTime!, $end: DateTime!) {
      user(login: $owner) {
        contributionsCollection(from: $start, to: $end) { totalCommitContributions }
      }
    }"""
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    payload = {"query": query, "variables": {"owner": owner, "start": start.isoformat(), "end": now.isoformat()}}
    request = Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub could not return the contribution count.")
    count = result["data"]["user"]["contributionsCollection"]["totalCommitContributions"]
    if type(count) is not int or count < 0:
        raise ValueError("Expected a non-negative commit count from GitHub.")
    return count


def render(count, now):
    stage = 0 if count is None else max(i for i, (minimum, _) in enumerate(STAGES) if minimum <= count)
    rows = SPRITES[stage] if stage < 3 else CROWN
    pixels = []
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel == ".":
                continue
            if stage >= 3 and (x, y) in FRUIT:
                pixel = "b" if stage == 3 else "f"
            pixels.append(f'<rect x="{6*x}" y="{6*y}" width="6" height="6" fill="{PALETTE[pixel]}"/>')
    x_offset = 100 - 3 * max(map(len, rows))
    y_offset = 109 - 6 * len(rows)
    stage_name = STAGES[stage][1] if count is not None else "Ready to plant"
    season = now.strftime("%B %Y").upper() if count is not None else "AWAITING FIRST SYNC"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 140" width="680" height="140" role="img">
  <title>Commit orchard — {stage_name}. {season}.</title>
  <rect x="2" y="2" width="676" height="136" rx="2" fill="#fffdf0" stroke="#19191d" stroke-width="4"/>
  <path d="M4 4h188v132H4z" fill="#19191d"/>
  <g transform="translate({x_offset} {y_offset})">{''.join(pixels)}</g>
  <path d="M43 109h112v4H43z" fill="#a6ddbc"/>
  <g fill="#19191d" font-family="monospace">
    <text x="216" y="35" font-size="16">COMMIT ORCHARD</text>
    <text x="216" y="82" font-family="sans-serif" font-weight="bold" font-size="42">{stage_name}</text>
    <text x="216" y="116" font-size="15">{season}</text>
  </g>
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--owner", help="Profile repository owner to look up on GitHub")
    mode.add_argument("--count", type=int, help="Render a sample using a supplied count")
    mode.add_argument("--placeholder", action="store_true", help="Render the initial unsynced card")
    parser.add_argument("--output", type=Path, default=Path("assets/orchard.svg"))
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    if args.count is not None and args.count < 0:
        parser.error("Count must be non-negative.")
    count = month_commits(args.owner, os.environ["GH_TOKEN"], now) if args.owner else args.count
    args.output.write_text(render(count, now), encoding="utf-8")


if __name__ == "__main__":
    main()
