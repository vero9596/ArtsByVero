import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.sax.saxutils import escape

import sync_youtube as sync


def entry(video_id, day, title, short=False, description=""):
    path = "shorts/" if short else "watch?v="
    return f"""<entry>
        <yt:channelId>{sync.CHANNEL}</yt:channelId>
        <yt:videoId>{video_id}</yt:videoId>
        <link rel="alternate" href="https://www.youtube.com/{path}{video_id}"/>
        <title>{escape(title)}</title>
        <published>2026-12-{day:02}T05:00:00Z</published>
        <media:group><media:description>{escape(description)}</media:description></media:group>
    </entry>"""


def feed(*entries):
    return f"""<feed xmlns="{sync.NS['a']}" xmlns:yt="{sync.NS['yt']}" xmlns:media="{sync.NS['media']}">
        {''.join(entries)}</feed>"""


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "assets/catalog").mkdir(parents=True)
        for name in ["index.html", "sitemap.xml", "catalog.js"]:
            shutil.copyfile(name, self.root / name)
        self.catalog = self.root / "catalog.js"
        self.page = self.root / "index.html"
        self.sitemap = self.root / "sitemap.xml"
        self.webp = next(Path("assets/catalog").glob("*.webp")).read_bytes()

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_import_and_repeat(self):
        old = self.catalog.read_text()
        first_id = json.loads(old.split("const catalog = [\n")[1].splitlines()[0].rstrip(","))[0]
        video = entry("testVideo01", 2, 'Flowers & "hearts" #shorts', description="<b>Line</b>")
        short = entry("testShort01", 3, "#paper #stars #shorts", short=True)
        uploads = sync.parse_feed(feed(video, short, short, entry(first_id, 1, "Changed")))
        with patch.object(sync, "download", return_value=self.webp) as fetch:
            sync.sync(self.root, uploads)
            after = self.snapshot()
            sync.sync(self.root, uploads)
            self.assertEqual(after, self.snapshot())
            self.assertEqual(fetch.call_count, 2)
        self.assertIn("testShort01/oar2.webp", fetch.call_args_list[0].args[0])
        self.assertIn("testVideo01/maxresdefault.webp", fetch.call_args_list[1].args[0])
        self.assertIn(old.split("const catalog = [\n")[1], self.catalog.read_text())
        self.assertEqual(self.catalog.read_text().count("testShort01"), 1)
        first, second = [json.loads(line.rstrip(",")) for line in self.catalog.read_text().splitlines()[2:4]]
        self.assertEqual(first, ["testShort01", "Paper · Stars", "short", "Paper craft"])
        self.assertEqual(second, ["testVideo01", 'Flowers & "hearts"', "video", "Art"])
        page = self.page.read_text()
        self.assertNotIn("testShort01", page)
        self.assertIn("Flowers &amp; &quot;hearts&quot;", page)
        self.assertIn("&lt;b&gt;Line&lt;/b&gt;", page)
        self.assertIn("order.html?video=testVideo01#request", page)
        for video_id in ["testShort01", "testVideo01"]:
            name = f"assets/catalog/{video_id}.webp"
            self.assertEqual((self.root / name).read_bytes(), self.webp)
        self.assertIn("assets/catalog/testVideo01.webp", self.sitemap.read_text())
        self.assertNotIn("testShort01", self.sitemap.read_text())

    def test_bounded_homepage_full_catalog(self):
        def grid(page):
            return page.split('id="artworks">')[1].split("</div>")[0]

        featured = grid(self.page.read_text())
        uploads = sync.parse_feed(feed(*(entry(f"testClip{i:03}", i, "Art", short=i <= 10)
                                         for i in range(1, 16))))
        with patch.object(sync, "download", return_value=self.webp):
            sync.sync(self.root, uploads)
        page = self.page.read_text()
        self.assertEqual(grid(page), featured)
        self.assertEqual(page.count('class="tutorial"'), 3)
        self.assertNotIn("testClip010", page)
        self.assertNotIn("testClip012", self.sitemap.read_text())
        self.assertEqual(self.catalog.read_text().count("testClip"), 15)
        rows = [json.loads(line.rstrip(",")) for line in self.catalog.read_text().splitlines()[2:17]]
        self.assertEqual([row[0] for row in rows if row[2] == "short"],
                         [f"testClip{i:03}" for i in range(10, 0, -1)])

    def test_catalog_formats_and_thumbnails(self):
        seen = set()
        linked = set()
        for line in self.catalog.read_text().splitlines()[2:-1]:
            key, title, kind, category, *posts = json.loads(line.rstrip(","))
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertTrue(sync.ID.fullmatch(key))
            self.assertTrue(title.strip())
            self.assertIn(kind, ("short", "video"))
            self.assertIn(category, ("Drawing", "Painting", "Paper craft", "Art"))
            self.assertTrue(Path(f"assets/catalog/{key}.webp").is_file())
            for post_id in posts:
                self.assertTrue(sync.POST_ID.fullmatch(post_id))
                self.assertNotIn(post_id, linked)
                linked.add(post_id)

    def test_standalone_artwork_follows_featured_pieces_once(self):
        cover = {"url": "https://yt3.ggpht.com/Art=s800-c", "width": 800}
        image = {"backstageImageRenderer": {"image": {"thumbnails": [cover]}}}
        post = {
            "postId": "UgkxNewDrawing12345678",
            "authorEndpoint": {"browseEndpoint": {"browseId": sync.CHANNEL}},
            "contentText": {"runs": [{"text": "New drawing <love> & flowers\nMy new art"}]},
            "backstageAttachment": {"postMultiImageRenderer": {"images": [image, image]}},
        }
        entries = [post, post, dict(post, postId="UgkxAnotherChannel12345", authorEndpoint={}),
                   dict(post, postId="UgkxAnotherPoll12345678", backstageAttachment={}),
                   dict(post, postId="UgkxNewLinkedPost123456",
                        contentText={"runs": [{"text": "https://youtu.be/testShort01"}]}),
                   dict(post, postId="UgkxNewVideoPost1234567",
                        contentText={"runs": [{"watchEndpoint": {"videoId": "testVideo01"}}]})]
        data = {"contents": [{"backstagePostRenderer": entry} for entry in entries]}
        posts, links = sync.channel_posts(f"<script>var ytInitialData = {json.dumps(data)};</script>")
        self.assertEqual(posts, [sync.ImagePost(post["postId"], "New drawing <love> & flowers", cover["url"])])
        self.assertEqual(links, {"UgkxNewLinkedPost123456": "testShort01", "UgkxNewVideoPost1234567": "testVideo01"})
        featured = self.page.read_text().split("<!-- Image posts -->")[0]
        catalog = self.catalog.read_bytes()
        with patch.object(sync, "download", return_value=self.webp) as fetch:
            sync.sync(self.root, [], posts)
            after = self.snapshot()
            sync.sync(self.root, [], posts)
            self.assertEqual(after, self.snapshot())
            fetch.assert_called_once_with(cover["url"])
        self.assertEqual(self.catalog.read_bytes(), catalog)
        page = self.page.read_text()
        self.assertTrue(page.startswith(featured))
        self.assertEqual(page.count(f"/post/{posts[0].id}"), 1)
        self.assertIn("New drawing &lt;love&gt; &amp; flowers", page)
        name = f"assets/catalog/{posts[0].id}.webp"
        self.assertEqual((self.root / name).read_bytes(), self.webp)
        self.assertIn(name, self.sitemap.read_text())

    def test_posts_match_new_and_existing_videos_without_extra_cards(self):
        video = sync.parse_feed(feed(entry("testShort01", 1, "Art", short=True)))
        first = json.loads(self.catalog.read_text().splitlines()[2].rstrip(","))
        links = {"UgkxNewLinkedPost123456": "testShort01", "UgkxAnotherPost12345678": first[0]}
        page = self.page.read_text()
        with patch.object(sync, "download", return_value=self.webp) as fetch:
            sync.sync(self.root, video, links=links)
            after = self.snapshot()
            sync.sync(self.root, video, links=links)
            self.assertEqual(after, self.snapshot())
            self.assertEqual(fetch.call_count, 1)
        new, existing = [json.loads(line.rstrip(",")) for line in self.catalog.read_text().splitlines()[2:4]]
        self.assertEqual(new, ["testShort01", "Art", "short", "Art", "UgkxNewLinkedPost123456"])
        self.assertEqual(existing, first + ["UgkxAnotherPost12345678"])
        self.assertEqual(page, self.page.read_text())

    def test_reject_invalid_feeds(self):
        valid = feed(entry("testVideo01", 1, "Title"))
        for xml in [feed(), valid.replace(sync.CHANNEL, "another"), valid.replace("testVideo01", "../badpath")]:
            with self.assertRaises(ValueError):
                sync.parse_feed(xml)

    def test_manually_featured_short_is_not_duplicated(self):
        page = self.page.read_text().replace("<!-- Featured art -->", """<!-- Featured art -->
        <a class="print" href="https://www.youtube.com/shorts/testShort01">My title</a>""")
        self.page.write_text(page)
        uploads = sync.parse_feed(feed(entry("testShort01", 1, "Title", short=True)))
        with patch.object(sync, "download", return_value=self.webp):
            sync.sync(self.root, uploads)
        self.assertEqual(self.page.read_text(), page)
        self.assertIn("testShort01", self.catalog.read_text())

    def test_thumbnail_fallback_and_failure(self):
        uploads = sync.parse_feed(feed(entry("testShort01", 1, "Art", short=True),
                                       entry("testVideo01", 2, "Art")))
        with patch.object(sync, "download", side_effect=[OSError(), self.webp]):
            self.assertEqual(sync.thumbnail(uploads[0]), self.webp)
        before = self.snapshot()
        with patch.object(sync, "download", side_effect=[self.webp] + [b"error"] * 4):
            with self.assertRaises(RuntimeError):
                sync.sync(self.root, uploads)
        self.assertEqual(before, self.snapshot())
