# update.py
# Reads creators.txt, fetches each creator's latest YouTube videos,
# and saves them all into videos.json for the page to display.
# Uses only built-in Python tools, so nothing needs installing.

import json
import urllib.request
import xml.etree.ElementTree as ET

VIDEOS_PER_CREATOR = 15   # how many recent videos to keep from each creator
MAX_VIDEOS_TOTAL = 1500    # cap on the total number shown on the page

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def read_creators(path="creators.txt"):
    creators = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue  # skip blank lines and notes
            if "," not in line:
                print(f"Skipping (no comma): {line}")
                continue
            name, channel_id = line.rsplit(",", 1)
            creators.append((name.strip(), channel_id.strip()))
    return creators


def parse_feed(xml_bytes, creator_name):
    root = ET.fromstring(xml_bytes)
    videos = []
    for entry in root.findall("atom:entry", NS)[:VIDEOS_PER_CREATOR]:
        video_id = entry.findtext("yt:videoId", default="", namespaces=NS)
        if not video_id:
            continue
        thumb = entry.find("media:group/media:thumbnail", NS)
        videos.append({
            "id": video_id,
            "title": entry.findtext("atom:title", default="", namespaces=NS),
            "creator": creator_name,
            "published": entry.findtext("atom:published", default="", namespaces=NS),
            "thumbnail": thumb.get("url") if thumb is not None
                         else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        })
    return videos


def fetch_feed(channel_id):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def main():
    all_videos = []
    for name, channel_id in read_creators():
        try:
            videos = parse_feed(fetch_feed(channel_id), name)
            all_videos.extend(videos)
            print(f"OK   {name}: {len(videos)} videos")
        except Exception as error:
            # One broken channel shouldn't stop the rest
            print(f"FAIL {name} ({channel_id}): {error}")

    all_videos.sort(key=lambda v: v["published"], reverse=True)  # newest first
    all_videos = all_videos[:MAX_VIDEOS_TOTAL]

    with open("videos.json", "w", encoding="utf-8") as f:
        json.dump(all_videos, f, ensure_ascii=False, indent=1)
    print(f"Saved {len(all_videos)} videos to videos.json")


if __name__ == "__main__":
    main()
