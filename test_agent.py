import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import intelligence as intel
import media
from agent import export


class AgentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(patch.object(intel, "DATA", self.root))
        self.enterContext(patch.dict(os.environ, YT_ACCESS_TOKEN="test", RUNWAYML_API_SECRET="test"))
        self.plan = dict(title="Example", headline="Test", scenes=[
            dict(line="Example line", shot="Clock on wall")]*4)

    def test_cli(self):
        import agent
        with patch.object(agent, "DATA", self.root), patch("sys.argv", ["agent", "demo"]):
            agent.main()
        self.assertTrue(list(self.root.glob("*/thumbnail.jpg")))

    def test_adapters(self):
        intel.save(self.root/"plan.json", self.plan)
        with patch.object(media, "duration", return_value=30), patch.object(
                media, "local") as local, patch.object(media, "music") as score, patch.object(
                media, "ff", side_effect=RuntimeError("stop before composition")):
            with self.assertRaisesRegex(RuntimeError, "stop before composition"):
                media.render(self.root, portrait="avatar.png", score=True)
            self.assertEqual([call.args[0] for call in local.call_args_list],
                             ["HUMAN_VOICE", "CARTOON_AVATAR"])
            score.assert_called_once_with("Example", 30, self.root/"music.wav")

    def test_pass_and_export(self):
        with patch.object(intel, "ai", side_effect=[{}, self.plan, {"notes":"PASS"}]):
            intel.plan("test", self.root)
        export(self.root)
        self.assertFalse(intel.read(self.root/"scripts.json")[0]["used"])
        with Image.open(self.root/"thumbnail.jpg") as im:
            self.assertEqual(im.size, (1280, 720))

    def test_hold(self):
        with patch.object(intel, "ai", side_effect=[{}, self.plan, {"notes":"REVIEW"}]):
            with self.assertRaises(ValueError):
                intel.plan("test", self.root)
        self.assertFalse((self.root/"plan.json").exists())

    def test_single_source_blocked(self):
        with patch.dict(os.environ, OPENAI_API_KEY="test"), patch.object(
                intel, "request", return_value={"output": []}):
            with self.assertRaises(ValueError):
                intel.ai("test", True)

    def test_competitor_delta(self):
        def hits(resource, **kw):
            if resource == "search":
                return [{"id":{"videoId":"id"}}]
            return [dict(id="id", snippet=dict(channelId="abc", title="Title",
                    publishedAt="2026-01-01T00:00:00Z", channelTitle="test"),
                    statistics={"viewCount": "300"})]
        with patch.object(intel, "youtube", side_effect=hits):
            self.assertTrue(intel.scan("US", ["abc"], "")[0]["competitor"])
            self.assertEqual(intel.scan("US", ["abc"], "")[0]["delta"], 0)

    def test_feedback(self):
        with patch.object(intel, "request", side_effect=[
                {"rows":[["abc", 500, 75]]}, {"rows":[[.1, .8], [.2, .45]]}]), patch.object(
                intel, "youtube", return_value=[{"id":"abc","snippet":{"title":"Test"}}]):
            self.assertEqual(intel.analytics()[0]["drop_at_fraction"], .2)
        self.assertEqual(intel.retention([])["largest_drop"], None)

    def test_task_resume(self):
        with patch.object(media, "request", side_effect=[
                {"id":"job"}, {"status":"FAILED"}, {"status":"FAILED"}]) as api:
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    media.cinematic("shot", self.root/"shot.mp4")
            self.assertEqual(api.call_count, 3)

    def test_local_render(self):
        intel.save(self.root/"plan.json", self.plan)
        voice = self.root/"test.wav"
        footage = self.root/"test.mp4"
        media.ff("-f", "lavfi", "-i", "sine=frequency=330:duration=1", voice)
        media.ff("-f", "lavfi", "-i", "color=c=blue:s=180x320:d=0.5", footage)
        media.render(self.root, voice=voice, footage=footage, bed=voice)
        self.assertAlmostEqual(media.duration(self.root/"preview.mp4"), 1, delta=.1)
