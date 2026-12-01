#!/usr/bin/env python3
"""Update README.md with the latest YouTube videos from the channel RSS feed."""

from __future__ import annotations

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCCUzZfDUZRglHIZPDOvnJdQ"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- YOUTUBE:START -->"
END_MARKER = "<!-- YOUTUBE:END -->"
MAX_VIDEOS = 3

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def fetch_latest_videos() -> list[dict[str, str]]:
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "codeparce-readme-bot"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    videos: list[dict[str, str]] = []
    for entry in root.findall("atom:entry", NS):
        video_id = (entry.findtext("yt:videoId", default="", namespaces=NS) or "").strip()
        title = (entry.findtext("atom:title", default="", namespaces=NS) or "").strip()
        if not video_id or not title:
            continue
        videos.append({"id": video_id, "title": title})
        if len(videos) >= MAX_VIDEOS:
            break
    return videos


def render_videos(videos: list[dict[str, str]]) -> str:
    blocks = []
    for video in videos:
        video_id = html.escape(video["id"], quote=True)
        title = html.escape(video["title"], quote=True)
        blocks.append(
            "\n".join(
                [
                    f'<a href="https://youtu.be/{video_id}" target="_blank">',
                    f'  <img width="33%" src="https://img.youtube.com/vi/{video_id}/mqdefault.jpg" alt="{title}" />',
                    "</a>",
                ]
            )
        )
    return "\n".join(blocks)


def update_readme(content: str, replacement: str) -> str:
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError("YouTube markers not found in README.md")
    return pattern.sub(f"{START_MARKER}\n{replacement}\n{END_MARKER}", content, count=1)


def main() -> int:
    videos = fetch_latest_videos()
    if not videos:
        print("No videos found; README unchanged.", file=sys.stderr)
        return 1

    readme = README_PATH.read_text(encoding="utf-8")
    updated = update_readme(readme, render_videos(videos))
    if updated == readme:
        print("README already up to date.")
        return 0

    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated README with {len(videos)} videos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
