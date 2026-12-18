import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        import reelstudio.db as db
        import reelstudio.sequence as sequence
        self.db=db
        self.state_path=root/"sequence.json"
        self.state_path.write_text(json.dumps({"schema":1,"next_day":44,"pending":None,"last_publication":None}),encoding="utf-8")
        self.data_patch=patch("reelstudio.config.DATA_DIR",root)
        self.data_patch.start()
        self.db.DB_PATH=root/"test.sqlite3"
        self.db.STATE_PATH=self.state_path
        self.sequence=sequence
        self.old_state_path=sequence.STATE_PATH
        sequence.STATE_PATH=self.state_path

    def tearDown(self):
        self.sequence.STATE_PATH=self.old_state_path
        self.data_patch.stop()
        self.tmp.cleanup()

    def test_starts_at_44_and_advances_only_on_record(self):
        self.assertEqual(self.sequence.next_day(),44)
        self.sequence.record_publication("d44",44,"test","remote")
        self.assertEqual(self.sequence.next_day(),45)

    def test_duplicate_day_is_rejected(self):
        self.sequence.record_publication("d44",44,"test","remote")
        with self.assertRaises(ValueError):
            self.sequence.record_publication("d44-again",44,"test")

    def test_out_of_order_day_is_rejected(self):
        with self.assertRaises(ValueError):
            self.sequence.record_publication("d45",45,"test")

    def test_pending_reservation_blocks_new_generation(self):
        self.sequence.reserve_publication("d44",44,"https://example.invalid/video.mp4","folder/d44")
        self.assertNotIn("video_url",self.sequence.load_state()["pending"])
        with self.assertRaises(RuntimeError):
            self.sequence.next_day()

    def test_verified_publish_clears_reservation_and_advances(self):
        self.sequence.reserve_publication("d44",44,"https://example.invalid/video.mp4","folder/d44")
        self.sequence.record_publication("d44",44,"instagram","media-44","https://instagram.example/reel/44")
        self.assertEqual(self.sequence.next_day(),45)
        self.assertIsNone(self.sequence.load_state()["pending"])
