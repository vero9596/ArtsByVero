"""Publish the three public totals from the channel's YouTube About panel."""

from datetime import datetime, timezone
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys

from sync_youtube import CHANNEL, download

ABOUT = f"https://www.youtube.com/channel/{CHANNEL}/about?hl=en&gl=US"
PUBLIC_STATS = "https://artsbyvero.online/channel-stats.json"
TIMESTAMP = "%Y-%m-%dT%H:%M:%SZ"
SUBSCRIBERS = r"[0-9]{1,3}(?:\.[0-9]{1,2})?[KMB]?"
COUNT = r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)"


def about_panel(node):
    if isinstance(node, dict):
        panel = node.get("aboutChannelViewModel")
        if isinstance(panel, dict) and panel.get("channelId") == CHANNEL:
            return panel
        node = node.values()
    elif not isinstance(node, list):
        return None
    for child in node:
        found = about_panel(child)
        if found:
            return found


def parse_counts(page):
    # Only use channel-level statistics. Individual videos have viewCountText too.
    marker = re.search(r"var ytInitialData\s*=\s*", page)
    if not marker:
        raise ValueError("Missing YouTube channel data")
    data, _ = json.JSONDecoder().raw_decode(page, marker.end())
    panel = about_panel(data)
    if not panel:
        raise ValueError("Missing Arts by Vero About panel")

    def number(field, label):
        value = panel.get(field)
        if not isinstance(value, str) or not re.fullmatch(f"{COUNT} {label}s?", value):
            raise ValueError(f"Missing or malformed {label} count")
        return int(value.split()[0].replace(",", ""))

    # Preserve exactly the precision YouTube makes public, e.g. 12.3K.
    match = re.fullmatch(f"({SUBSCRIBERS}) subscribers?", panel.get("subscriberCountText") or "")
    if not match:
        raise ValueError("Missing or malformed subscriber count")
    return {"subscribers": match[1], "views": number("viewCountText", "view"),
            "videos": number("videoCountText", "video")}


def validate(stats):
    if not isinstance(stats, dict) or stats.get("channelId") != CHANNEL:
        raise ValueError("Wrong channel")
    if not isinstance(stats.get("subscribers"), str) or not re.fullmatch(SUBSCRIBERS, stats["subscribers"]):
        raise ValueError("Invalid public subscribers")
    for key in ("views", "videos"):
        if type(stats.get(key)) is not int or not 0 <= stats[key] <= 2**53 - 1:
            raise ValueError(f"Invalid {key}")
    datetime.strptime(stats["updatedAt"], TIMESTAMP)
    return {key: stats[key] for key in ("channelId", "subscribers", "views", "videos", "updatedAt")}


def refresh(previous):
    counts = parse_counts(download(ABOUT).decode())
    if previous and all(counts[key] == previous[key] for key in counts):
        return previous
    return validate({"channelId": CHANNEL, **counts, "updatedAt": datetime.now(timezone.utc).strftime(TIMESTAMP)})


def render(root, stats):
    validate(stats)
    page = root / "index.html"
    html = page.read_text(encoding="utf-8")
    for key in ("subscribers", "views", "videos"):
        marker = f'<span id="stats-{key}">'
        value = stats[key] if key == "subscribers" else f"{stats[key]:,}"
        html, replaced = re.subn(marker + r"[^<]*</span>", f"{marker}{value}</span>", html)
        if replaced != 1:
            raise ValueError(f"Missing or duplicate {key} element")
    date = datetime.strptime(stats["updatedAt"], TIMESTAMP)
    time = f'<time id="stats-updated" datetime="{stats["updatedAt"]}">{date:%d %b %Y, %H:%M} UTC</time>'
    html, replaced = re.subn(r'<time id="stats-updated" [^>]*>[^<]*</time>', time, html)
    if replaced != 1:
        raise ValueError("Missing or duplicate stats timestamp")
    page.write_text(html, encoding="utf-8")
    (root / "channel-stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


def check():
    # Use the deployed snapshot, as stats-only changes never commit to main.
    try:
        previous = validate(json.loads(download(PUBLIC_STATS)))
    except (OSError, HTTPException, ValueError, TypeError, KeyError):
        previous = None
    try:
        stats = refresh(previous)
    except (OSError, HTTPException, ValueError, TypeError, KeyError):
        print("::warning::YouTube totals unavailable. Keeping the previous snapshot.")
        stats = previous

    if stats:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print("stats=" + json.dumps(stats, separators=(",", ":")), file=output)
            if stats != previous:
                print("publish=true", file=output)
        print(f'YouTube totals last updated {stats["updatedAt"]}.')


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    elif "--render" in sys.argv:
        render(Path.cwd(), json.loads(os.environ["CHANNEL_STATS"]))
    else:
        render(Path.cwd(), refresh(None))
