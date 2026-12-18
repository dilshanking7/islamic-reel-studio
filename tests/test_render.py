import shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class RenderTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is required")
    def test_two_scene_crossfade_produces_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch("reelstudio.render.WIDTH",540), patch("reelstudio.render.HEIGHT",960), patch("reelstudio.render.FPS",10), patch("reelstudio.render.CRF",30), patch("reelstudio.render.TMP_DIR",root/"tmp"), patch("reelstudio.render.DRAFT_DIR",root/"drafts"):
                from reelstudio.render import render, _probe
                script={"id":"test-crossfade","day":44,"scenes":[
                    {"title":"First scene","visual":"Quiet dawn over a city","narration":"A calm beginning.","duration":3},
                    {"title":"Second scene","visual":"Geometric architecture and warm light","narration":"A thoughtful reminder.","duration":3}
                ]}
                output=render(script)
                self.assertTrue(output.is_file())
                self.assertGreater(output.stat().st_size,1000)
                self.assertGreater(_probe(output),4.5)
