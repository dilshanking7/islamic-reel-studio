import unittest
from reelstudio.auto import _validate_generated

class AutoContentTests(unittest.TestCase):
    def test_accepts_general_ethical_reminder(self):
        script={"title":"Shukr","caption":"A small reminder","scenes":[
            {"title":"Scene","narration":"Roz ki chhoti nematon par shukr ada karein."},
            {"title":"Scene","narration":"Dusron ke saath narmi aur meharbani rakhein."},
            {"title":"Scene","narration":"Mushkil waqt mein umeed aur sabr rakhein."},
            {"title":"Scene","narration":"Har din ek achha kaam karne ki koshish karein."}
        ]}
        _validate_generated(script)

    def test_rejects_unverified_specific_religious_citation(self):
        script={"title":"Quote","caption":"","scenes":[
            {"narration":"Sahih Bukhari hadith number 1234 says this."},
            {"narration":"General reminder."},{"narration":"General reminder."},{"narration":"General reminder."}
        ]}
        with self.assertRaises(ValueError): _validate_generated(script)
