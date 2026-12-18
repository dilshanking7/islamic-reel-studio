import tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patcher=patch("reelstudio.config.DATA_DIR",Path(self.tmp.name))
        self.patcher.start()
        import reelstudio.db as db
        db.DB_PATH=Path(self.tmp.name)/"test.sqlite3"
        self.db=db
    def tearDown(self):
        self.patcher.stop(); self.tmp.cleanup()
    def test_starts_at_44_and_advances_only_on_record(self):
        from reelstudio.sequence import next_day,record_publication
        self.assertEqual(next_day(),44)
        record_publication("d44",44,"test","remote")
        self.assertEqual(next_day(),45)
    def test_duplicate_day_is_rejected(self):
        from reelstudio.sequence import record_publication
        record_publication("d44",44,"test","remote")
        with self.assertRaises(ValueError): record_publication("d44-again",44,"test")
    def test_out_of_order_day_is_rejected(self):
        from reelstudio.sequence import record_publication
        with self.assertRaises(ValueError): record_publication("d45",45,"test")
