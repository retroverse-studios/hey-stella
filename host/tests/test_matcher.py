import unittest

from heystella.recognise import PhraseMatcher

PHRASES = ["left", "right", "stop", "fire", "hold fire", "tap left", "tap right"]


class MatcherTest(unittest.TestCase):
    def test_acts_on_a_partial_without_waiting_for_the_pause(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["left"], final=False), ["left"])
        self.assertEqual(m.feed(["left"], final=False), [])
        self.assertEqual(m.feed(["left"], final=True), [])

    def test_waits_when_a_longer_phrase_could_follow(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["tap"], final=False), [])
        self.assertEqual(m.feed(["tap", "left"], final=False), ["tap left"])

    def test_short_phrase_that_starts_a_longer_one(self):
        m = PhraseMatcher(["left", "left turn"])
        self.assertEqual(m.feed(["left"], final=False), [])
        self.assertEqual(m.feed(["left"], final=True), ["left"])
        self.assertEqual(m.feed(["left"], final=False), [])
        self.assertEqual(m.feed(["left", "turn"], final=False), ["left turn"])

    def test_several_phrases_in_one_breath(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["left"], final=False), ["left"])
        self.assertEqual(m.feed(["left", "fire"], final=False), ["fire"])
        self.assertEqual(m.feed(["left", "fire", "stop"], final=True), ["stop"])

    def test_unknown_words_are_skipped(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["[unk]", "fire", "[unk]"], final=False), ["fire"])
        self.assertEqual(m.feed(["[unk]", "fire", "[unk]", "stop"], final=True), ["stop"])

    def test_unfinished_phrase_is_dropped_at_the_pause(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["hold"], final=False), [])
        self.assertEqual(m.feed(["hold"], final=True), [])
        self.assertEqual(m.feed(["fire"], final=False), ["fire"])

    def test_next_utterance_starts_fresh(self):
        m = PhraseMatcher(PHRASES)
        m.feed(["left", "stop"], final=True)
        self.assertEqual(m.feed(["right"], final=False), ["right"])

    def test_recogniser_changing_its_mind_does_not_crash(self):
        m = PhraseMatcher(PHRASES)
        self.assertEqual(m.feed(["left", "fire"], final=False), ["left", "fire"])
        self.assertEqual(m.feed(["right"], final=False), [])
        self.assertEqual(m.feed(["right", "stop"], final=True), ["stop"])


if __name__ == "__main__":
    unittest.main()
