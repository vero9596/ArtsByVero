from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import channel_stats as channel


def about(**overrides):
    panel = {"channelId": channel.CHANNEL, "subscriberCountText": "12.3K subscribers",
             "viewCountText": "764,256 views", "videoCountText": "343 videos", **overrides}
    data = {"contents": [{"viewCountText": "42 views"}, {"metadata": {"aboutChannelViewModel": panel}}]}
    return f'<script>var ytInitialData = {json.dumps(data)};</script>'.encode()


class ChannelStatsTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.previous = {"channelId": channel.CHANNEL, "subscribers": "12.3K",
                         "views": 764256, "videos": 343, "updatedAt": "2026-12-24T00:00:00Z"}

    def check(self, page):
        output = self.root / "output"
        output.write_text("")
        with (
            patch.dict(os.environ, GITHUB_OUTPUT=str(output)),
            patch.object(channel, "download", side_effect=[json.dumps(self.previous), page]),
            redirect_stdout(StringIO()),  # Don't emit Actions warnings for simulated outages.
        ):
            channel.check()
        return dict(line.split("=", 1) for line in output.read_text().splitlines())

    def test_does_not_deploy_unchanged_counts(self):
        result = self.check(about())
        self.assertNotIn("publish", result)
        self.assertEqual(json.loads(result["stats"]), self.previous)

    def test_updates_even_without_a_new_video(self):
        result = self.check(about(subscriberCountText="12.4K subscribers", viewCountText="1,023,456 views"))
        self.assertEqual(result["publish"], "true")
        new = json.loads(result["stats"])
        self.assertNotEqual(new["updatedAt"], self.previous["updatedAt"])
        self.assertEqual(new["views"], 1023456)
        self.assertEqual(new["videos"], self.previous["videos"])
        shutil.copyfile("index.html", self.root / "index.html")
        channel.render(self.root, new)
        page = (self.root / "index.html").read_text()
        self.assertIn('id="stats-views">1,023,456</span>', page)
        self.assertIn('id="stats-subscribers">12.4K</span>', page)
        self.assertIn(new["updatedAt"], page)
        self.assertEqual(json.loads((self.root / "channel-stats.json").read_text()), new)

    def test_unavailable_or_incomplete_totals_preserve_snapshot(self):
        for page in [OSError(), b"unavailable", about(channelId="other"), about(subscriberCountText=""),
                     about(viewCountText="900K views"), about(videoCountText="3,4 videos")]:
            result = self.check(page)
            self.assertNotIn("publish", result)
            self.assertEqual(json.loads(result["stats"]), self.previous)

    def test_reject_bad_snapshot_before_render(self):
        for invalid in ({"subscribers": "<script>"}, {"views": -1}, {"videos": True},
                        {"updatedAt": "unknown"}, {"channelId": "another channel"}):
            with self.assertRaises(ValueError):
                channel.render(self.root, {**self.previous, **invalid})
