import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class ScriptTests(unittest.TestCase):
    def test_rejects_empty_scenes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json"; p.write_text(json.dumps({"scenes":[]}))
            with patch("reelstudio.script.next_day",return_value=44):
                from reelstudio.script import load_script
                with self.assertRaises(ValueError): load_script(p)
