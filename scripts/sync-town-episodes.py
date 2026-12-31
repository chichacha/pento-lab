"""Refresh the website's episode entries from the editorial story catalogue."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / "data" / "short-story.json"
TOWN = ROOT / "data" / "town.json"


def sync():
    catalogue = json.loads(STORIES.read_text(encoding="utf-8"))
    town = json.loads(TOWN.read_text(encoding="utf-8"))
    existing = {episode["number"]: episode for episode in town.get("episodes", [])}
    episodes = []
    seen_ids = set()
    seen_numbers = set()

    for story in sorted(catalogue["episodes"], key=lambda story: story["episode"]):
        number = story["episode"]
        if not isinstance(number, int) or number < 1 or number in seen_numbers:
            raise ValueError(f"Invalid or duplicate episode number: {number}")
        seen_numbers.add(number)
        video_url = story["video_url"]
        youtube_id = None
        if video_url is not None:
            match = re.fullmatch(
                r"https://www\.youtube\.com/shorts/([A-Za-z0-9_-]{11})",
                video_url,
            )
            if not match or match[1] in seen_ids:
                raise ValueError(f"Invalid or duplicate Shorts URL in EP{number:02d}")
            youtube_id = match[1]
            seen_ids.add(youtube_id)

        # Preserve any curated thumbnail for the same video.
        previous = existing.get(number, {})
        thumbnail = (
            previous.get("thumbnail")
            if previous.get("youtubeId") == youtube_id else None
        )
        episodes.append({
            "id": f"episode-{number:02d}",
            "number": number,
            "title": story["title"],
            "youtubeId": youtube_id,
            "thumbnail": thumbnail,
            "description": story["description"],
            "durationSeconds": story["duration_seconds"],
        })

    # Opening film and all photo entries stay untouched.
    town["episodes"] = episodes
    TOWN.write_text(
        json.dumps(town, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Synced {len(episodes)} episodes to {TOWN.relative_to(ROOT)}")


if __name__ == "__main__":
    sync()
