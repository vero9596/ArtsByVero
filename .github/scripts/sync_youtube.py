"""Import new Arts by Vero uploads into the static site. Run from the repo root."""

from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from http.client import HTTPException
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

CHANNEL = "UCBxh86kQfC00sU_fNF3b-jQ"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}
ID = re.compile(r"[A-Za-z0-9_-]{11}")


@dataclass(frozen=True)
class Upload:
    id: str
    published: datetime
    short: bool
    title: str
    description: str


def download(url):
    request = Request(url, headers={"User-Agent": "ArtsByVero/1.0 (+https://artsbyvero.online/)"})
    with urlopen(request, timeout=20) as response:
        data = response.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError("YouTube response exceeded 4 MB")
    return data


def parse_feed(xml):
    entries = ET.fromstring(xml).findall("a:entry", NS)
    if not entries:
        raise ValueError("No uploads in YouTube feed")
    uploads = {}
    for entry in entries:
        video_id = entry.findtext("yt:videoId", "", NS)
        if entry.findtext("yt:channelId", "", NS) != CHANNEL or not ID.fullmatch(video_id):
            raise ValueError("Unexpected channel or video ID")
        link = entry.find("a:link[@rel='alternate']", NS)
        # Some regular tutorials have #shorts in their titles. Use YouTube's link.
        if link is None:
            raise ValueError(f"Missing YouTube link for {video_id}")
        short = f"/shorts/{video_id}" in link.get("href", "")
        published = datetime.fromisoformat(entry.findtext("a:published", "", NS).replace("Z", "+00:00"))
        uploads[video_id] = Upload(video_id, published.astimezone(timezone.utc), short,
                                   entry.findtext("a:title", "", NS),
                                   entry.findtext("media:group/media:description", "", NS))
    return sorted(uploads.values(), key=lambda video: video.published, reverse=True)


def latest_uploads():
    for attempt in range(3):
        try:
            return parse_feed(download(FEED))
        except (OSError, HTTPException, ET.ParseError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def thumbnail(video):
    # Reuse one local WebP for the homepage and the order catalog.
    names = ["maxresdefault", "hqdefault", "mqdefault"]
    if video.short:
        names.insert(0, "oar2")
    for name in names:
        try:
            data = download(f"https://i.ytimg.com/vi_webp/{video.id}/{name}.webp")
        except (OSError, HTTPException):
            continue
        if (len(data) >= 30 and data[:4] == b"RIFF" and data[8:16] in
                (b"WEBPVP8 ", b"WEBPVP8L", b"WEBPVP8X") and
                int.from_bytes(data[4:8], "little") == len(data) - 8):
            return data
    raise RuntimeError(f"No valid YouTube thumbnail for {video.id}. Retry on the next run.")


def plain_text(text):
    return " ".join(re.sub(r"#\w+|https?://\S+", "", text).split()).strip(" |–—-")


def caption(video):
    title = plain_text(video.title)
    if not re.search(r"\w", title):
        # Many of Vero's Shorts have only hashtags.
        generic = {"artsbyvero", "arsbyvero", "art", "artist", "artwork", "creative", "shorts",
                   "short", "shortsfeed", "viralshorts", "viral", "trending"}
        tags = ["DIY" if tag.lower() == "diy" else tag.replace("_", " ").capitalize()
                for tag in re.findall(r"#(\w+)", video.title)
                if tag.lower() not in generic]
        title = " · ".join(list(dict.fromkeys(tags))[:3]) or f"Art by Vero · {video.published:%d %b %Y}"
    return title


def category(title):
    if re.search(r"paper|craft|origami|\bcards?\b|\bdiy\b", title, re.I):
        return "Paper craft"
    if re.search(r"paint|watercolou?r|acrylic|gouache", title, re.I):
        return "Painting"
    if re.search(r"draw|sketch|doodle|pencil|illustration|lettering", title, re.I):
        return "Drawing"
    return "Art"  # Visible under All without guessing a medium.


def art_card(video):
    title = escape(caption(video))
    return f'''        <a class="print" data-category="{category(video.title)}" href="https://www.youtube.com/shorts/{video.id}" target="_blank" rel="noopener">
          <span class="art-preview"><img src="assets/catalog/{video.id}.webp" width="1080" height="1920" loading="lazy" alt="{title}"></span>
          <span>{title}</span>
        </a>
'''


def tutorial_card(video):
    title = caption(video)
    description = plain_text(video.description.split("\n", 1)[0])
    if not description or description.casefold() == title.casefold() or len(description) > 130:
        description = f"Published on {video.published:%d %B %Y}"
    return f'''          <article class="tutorial">
            <a class="video" href="https://www.youtube.com/watch?v={video.id}" target="_blank" rel="noopener">
              <div class="thumbnail">
                <img width="1280" height="720" src="assets/catalog/{video.id}.webp" loading="lazy" alt="">
                <span class="watch"><svg aria-hidden="true"><use href="#play"/></svg></span>
              </div>
              <h3>{escape(title)}</h3>
              <p>{escape(description)}</p>
            </a>
            <a class="link video-order" href="order.html?video={video.id}#request"><svg aria-hidden="true"><use href="#bag"/></svg>Order from this video</a>
          </article>
'''


def replace_block(text, start, end, render):
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) >= text.index(end):
        raise ValueError(f"Missing or ambiguous markers for {start.strip()}")
    before, rest = text.split(start)
    current, after = rest.split(end)
    return before + start + render(current) + end + after


def prepend_cards(current, new, closing_tag, limit):
    if not new:
        return current
    cards = current.split(closing_tag)
    if cards.pop().strip():
        raise ValueError("Unexpected homepage markup")
    return "".join((new + [card + closing_tag for card in cards])[:limit])


def sync(root, uploads):
    catalog_path = root / "catalog.js"
    catalog = catalog_path.read_text(encoding="utf-8")
    header, body = catalog.split("const catalog = [\n")
    rows = json.loads("[" + body.rstrip().removesuffix("];").rstrip().removesuffix(",") + "]")
    known = {row[0] for row in rows}
    new = [video for video in uploads if video.id not in known]
    if not new:
        print(f"All {len(uploads)} feed entries already in the catalog ({len(known)} videos).")
        return

    # Never rewrite existing captions or remove videos that aged out of the feed.
    additions = "".join(
        "  " + json.dumps([v.id, caption(v), "short" if v.short else "video"],
                          ensure_ascii=False, separators=(",", ":")) + ",\n"
        for v in new
    )
    page_path = root / "index.html"
    page = page_path.read_text(encoding="utf-8")
    # A manually featured project may already be on the homepage.
    shorts = [art_card(v) for v in new if v.short and f"/shorts/{v.id}" not in page]
    videos = [tutorial_card(v) for v in new if not v.short and f"/watch?v={v.id}" not in page]
    page = replace_block(page, "        <!-- Recent Shorts -->\n", "        <!-- Featured art -->",
                         lambda old: prepend_cards(old, shorts, "        </a>\n", 8))
    page = replace_block(page, "          <!-- Tutorials -->\n", "          <!-- End tutorials -->",
                         lambda old: prepend_cards(old, videos, "          </article>\n", 3))

    sitemap_path = root / "sitemap.xml"
    images = re.findall(r'<img [^>]*src="(assets/(?:art|tutorials|catalog)/[\w-]+\.webp)"', page)
    image_tags = "".join(f"    <image:image><image:loc>https://artsbyvero.online/{src}</image:loc></image:image>\n"
                         for src in images)
    sitemap = replace_block(sitemap_path.read_text(encoding="utf-8"),
                            "    <!-- Gallery and tutorials -->\n", "    <!-- End gallery and tutorials -->",
                            lambda old: image_tags)
    ET.fromstring(sitemap)

    # Finish all network requests before writing any files.
    thumbnails = {v.id: thumbnail(v) for v in new}
    for video_id, data in thumbnails.items():
        (root / "assets/catalog" / f"{video_id}.webp").write_bytes(data)
    page_path.write_text(page, encoding="utf-8")
    sitemap_path.write_text(sitemap, encoding="utf-8")
    catalog_path.write_text(header + "const catalog = [\n" + additions + body, encoding="utf-8")
    print(f"Added {len(new)} uploads to the catalog and {len(shorts) + len(videos)} to the homepage.")


if __name__ == "__main__":
    sync(Path.cwd(), latest_uploads())
