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
POSTS = f"https://www.youtube.com/channel/{CHANNEL}/posts?hl=en&gl=US"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}
ID = re.compile(r"[A-Za-z0-9_-]{11}")
POST_ID = re.compile(r"[A-Za-z0-9_-]{20,64}")


@dataclass(frozen=True)
class Upload:
    id: str
    published: datetime
    short: bool
    title: str
    description: str


@dataclass(frozen=True)
class ImagePost:
    id: str
    title: str
    image: str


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


def renderers(node, name):
    if isinstance(node, dict):
        if name in node:
            yield node[name]
            return
        node = node.values()
    elif not isinstance(node, list):
        return
    for child in node:
        yield from renderers(child, name)


def channel_posts(html):
    """Collect standalone covers and match photo albums to their videos."""
    marker = re.search(r"var ytInitialData\s*=\s*", html)
    if not marker:
        raise ValueError("Missing YouTube Posts data")
    data, _ = json.JSONDecoder().raw_decode(html, marker.end())
    posts = {}
    links = {}
    for post in renderers(data["contents"], "backstagePostRenderer"):
        if post.get("authorEndpoint", {}).get("browseEndpoint", {}).get("browseId") != CHANNEL:
            continue
        post_id = post["postId"]
        if not POST_ID.fullmatch(post_id):
            continue
        content = post.get("contentText", {})
        text = "".join(run.get("text", "") for run in content.get("runs", []))
        attachment = post.get("backstageAttachment")
        video_id = next(renderers([content, attachment], "videoId"), None)
        if not video_id:
            match = re.search(r"(?:youtu\.be/|youtube\.com/(?:shorts/|watch\?v=))([\w-]{11})", text)
            video_id = match[1] if match else None
        if video_id and ID.fullmatch(video_id):
            links[post_id] = video_id
            continue
        # One cover per post. The original post contains the rest of the photos.
        cover = next(renderers(attachment, "backstageImageRenderer"), None)
        if not cover:
            continue
        images = cover["image"]["thumbnails"]
        sources = [item for item in images if re.fullmatch(
            r"https://yt3\.(?:ggpht|googleusercontent)\.com/[A-Za-z0-9_,=.-]+", item["url"])]
        if not sources:
            print(f"::warning::Unexpected artwork source for post {post_id}.")
            continue
        image = min(sources, key=lambda item: abs(item["width"] - 800))
        title = plain_text(text.strip().partition("\n")[0]) or "Art by Vero"
        posts[post_id] = ImagePost(post_id, title[:80], image["url"])
    return list(posts.values()), links


def post_card(post, src):
    title = escape(post.title)
    return f'''        <a class="print" data-category="{category(post.title)}" href="https://www.youtube.com/post/{post.id}" target="_blank" rel="noopener">
          <span class="art-preview"><img src="{src}" loading="lazy" alt="{title}"></span>
          <span>{title}</span>
        </a>
'''


def post_image(post):
    data = download(post.image)
    if data.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        extension = "webp"
    else:
        raise ValueError("Invalid YouTube post image")
    return f"assets/catalog/{post.id}.{extension}", data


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


def sync(root, uploads, posts=(), links=None):
    catalog_path = root / "catalog.js"
    catalog = catalog_path.read_text(encoding="utf-8")
    header, body = catalog.split("const catalog = [\n")
    rows = json.loads("[" + body.rstrip().removesuffix("];").rstrip().removesuffix(",") + "]")
    known = {row[0]: row for row in rows}
    new = [video for video in uploads if video.id not in known]
    additions = [[v.id, caption(v), "short" if v.short else "video", category(v.title)] for v in new]
    rows = additions + rows
    known.update((row[0], row) for row in additions)
    page_path = root / "index.html"
    page = page_path.read_text(encoding="utf-8")
    linked = {post_id for row in rows for post_id in row[4:]}
    new_links = 0
    for post_id, video_id in (links or {}).items():
        if video_id in known and post_id not in linked and f"/post/{post_id}" not in page:
            known[video_id].append(post_id)
            linked.add(post_id)
            new_links += 1
    new_posts = [post for post in posts if post.id not in linked and f"/post/{post.id}" not in page]
    if not new and not new_posts and not new_links:
        print(f"Gallery up to date ({len(known)} video projects).")
        return

    # Videos come from the catalog at runtime. Never prepend to the handpicked prints.
    thumbnails = {f"assets/catalog/{v.id}.webp": thumbnail(v) for v in new}
    cards = []
    for post in new_posts:
        try:
            src, data = post_image(post)
        except (OSError, HTTPException, ValueError):
            print(f"::warning::Could not download artwork for post {post.id}. Will retry.")
            continue
        thumbnails[src] = data
        cards.append(post_card(post, src))
    page = replace_block(page, "        <!-- Image posts -->\n", "        <!-- End image posts -->",
                         lambda old: "".join(cards) + old)
    videos = [tutorial_card(v) for v in new if not v.short and f"/watch?v={v.id}" not in page]
    page = replace_block(page, "          <!-- Tutorials -->\n", "          <!-- End tutorials -->",
                         lambda old: prepend_cards(old, videos, "          </article>\n", 3))

    sitemap_path = root / "sitemap.xml"
    images = re.findall(r'<img [^>]*src="(assets/(?:art|tutorials|catalog)/[\w-]+\.(?:webp|jpg|png))"', page)
    image_tags = "".join(f"    <image:image><image:loc>https://artsbyvero.online/{src}</image:loc></image:image>\n"
                         for src in images)
    sitemap = replace_block(sitemap_path.read_text(encoding="utf-8"),
                            "    <!-- Gallery and tutorials -->\n", "    <!-- End gallery and tutorials -->",
                            lambda old: image_tags)
    ET.fromstring(sitemap)

    # Finish all network requests before writing any files.
    for src, data in thumbnails.items():
        (root / src).write_bytes(data)
    page_path.write_text(page, encoding="utf-8")
    sitemap_path.write_text(sitemap, encoding="utf-8")
    if new or new_links:
        body = "".join("  " + json.dumps(row, ensure_ascii=False, separators=(",", ":")) + ",\n"
                       for row in rows)
        catalog_path.write_text(header + "const catalog = [\n" + body + "];\n", encoding="utf-8")
    print(f"Gallery additions: {len(new)} videos, {new_links} linked posts and {len(cards)} image posts.")


if __name__ == "__main__":
    uploads = latest_uploads()
    try:
        posts, links = channel_posts(download(POSTS).decode())
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
        print("::warning::Posts tab unavailable. Continuing with the video feed.")
        posts, links = [], {}
    sync(Path.cwd(), uploads, posts, links)
