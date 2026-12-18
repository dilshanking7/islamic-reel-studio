import unittest
from unittest.mock import patch
class EngagementTests(unittest.TestCase):
    def test_reply_requires_approval(self):
        from reelstudio.engagement import reply_to_comment
        with self.assertRaises(PermissionError): reply_to_comment("comment-id","Thanks")
    def test_reply_validates_length(self):
        from reelstudio.engagement import reply_to_comment
        with self.assertRaises(ValueError): reply_to_comment("comment-id"," ",approved=True)
