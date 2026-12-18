import sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

class PublishLockTests(unittest.TestCase):
    def test_only_one_draft_can_publish_for_a_day(self):
        with tempfile.TemporaryDirectory() as d:
            import reelstudio.db as db
            with patch("reelstudio.db.DATA_DIR",Path(d)), patch("reelstudio.db.DB_PATH",Path(d)/"state.sqlite3"):
                db.init_db()
                with db.connect() as con:
                    con.execute("INSERT INTO drafts(id,day,topic,script_path,status) VALUES('a',44,'a','a.json','ready')")
                    con.execute("INSERT INTO drafts(id,day,topic,script_path,status) VALUES('b',44,'b','b.json','ready')")
                with db.connect() as con:
                    con.execute("UPDATE drafts SET status='publishing' WHERE id='a'")
                with self.assertRaises(sqlite3.IntegrityError):
                    with db.connect() as con:
                        con.execute("UPDATE drafts SET status='publishing' WHERE id='b'")
