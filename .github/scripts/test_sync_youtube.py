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
        self.assertEqual(first, ["testShort01", "Paper · Stars", "short"])
        self.assertEqual(second, ["testVideo01", 'Flowers & "hearts"', "video"])
        page = self.page.read_text()
        self.assertIn('data-category="Paper craft" href="https://www.youtube.com/shorts/testShort01"', page)
        self.assertIn("Paper · Stars", page)
        self.assertIn("Flowers &amp; &quot;hearts&quot;", page)
        self.assertIn("&lt;b&gt;Line&lt;/b&gt;", page)
        self.assertIn("order.html?video=testVideo01#request", page)
        for video_id in ["testShort01", "testVideo01"]:
            name = f"assets/catalog/{video_id}.webp"
            self.assertEqual((self.root / name).read_bytes(), self.webp)
            self.assertIn(name, self.sitemap.read_text())

    def test_bounded_homepage_full_catalog(self):
        featured = self.page.read_text().split("<!-- Featured art -->")[1].split("</div>")[0]
        uploads = sync.parse_feed(feed(*(entry(f"testClip{i:03}", i, "Art", short=i <= 10)
                                         for i in range(1, 16))))
        with patch.object(sync, "download", return_value=self.webp):
            sync.sync(self.root, uploads)
        page = self.page.read_text()
        recent = page.split("<!-- Recent Shorts -->")[1].split("<!-- Featured art -->")[0]
        self.assertEqual(recent.count('class="print"'), 8)
        self.assertEqual(page.count('class="tutorial"'), 3)
        self.assertIn(featured, page)
        self.assertIn("testClip010", recent)
        self.assertNotIn("testClip002", recent)
        self.assertNotIn("testClip012", self.sitemap.read_text())
        self.assertEqual(self.catalog.read_text().count("testClip"), 15)
        rows = [json.loads(line.rstrip(",")) for line in self.catalog.read_text().splitlines()[2:17]]
        self.assertEqual([key for key, _, kind in rows if kind == "short"],
                         [f"testClip{i:03}" for i in range(10, 0, -1)])

    def test_catalog_formats_and_thumbnails(self):
        seen = set()
        for line in self.catalog.read_text().splitlines()[2:-1]:
            key, title, kind = json.loads(line.rstrip(","))
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertTrue(sync.ID.fullmatch(key))
            self.assertTrue(title.strip())
            self.assertIn(kind, ("short", "video"))
            self.assertTrue(Path(f"assets/catalog/{key}.webp").is_file())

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
