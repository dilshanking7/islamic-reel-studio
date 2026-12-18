import tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class CleanupTests(unittest.TestCase):
    def test_only_generated_draft_folder_is_removed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); draft=root/"drafts"/"d1"; draft.mkdir(parents=True)
            keep=root/"uploads"; keep.mkdir(); (keep/"source.mp4").write_bytes(b"keep")
            with patch("reelstudio.cleanup.DRAFT_DIR",root/"drafts"), patch("reelstudio.cleanup.TMP_DIR",root/"tmp"):
                from reelstudio.cleanup import cleanup_after_success
                removed=cleanup_after_success("d1")
            self.assertEqual(len(removed),1)
            self.assertFalse(draft.exists())
            self.assertTrue((keep/"source.mp4").exists())
