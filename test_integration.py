"""Pārbauda, ka matemātikas tests ir savienots ar notikumiem datubāzē.

Palaišana:  python -m unittest test_integration
"""
import unittest
from unittest.mock import patch

import database
from backend import GameBackend, MATH_QUESTIONS


class TestMathIntegration(unittest.TestCase):

    def setUp(self):
        self.game = GameBackend([])
        patcher = patch.object(self.game, "save")   # neraksta save.json testu laikā
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.game.db.close)

    def play_math_test(self, answer_correctly):
        """Pāriet uz testa notikumu un atbild uz visiem jautājumiem."""
        self.game.goto("sep_math_test")
        self.game.start_math_test()
        while not self.game.state["math_test"]["completed"]:
            test = self.game.state["math_test"]
            question = MATH_QUESTIONS[test["question_ids"][test["current_question"]]]
            answer = question["correct"] if answer_correctly else (question["correct"] + 1) % 4
            self.game.answer_math_question(answer)

    def test_math_event_exists(self):
        event, _ = database.get_event(self.game.db, "sep_math_test")
        self.assertEqual(event["type"], "math_test")

    def test_story_leads_to_math_test(self):
        event, _ = database.get_event(self.game.db, "day1_greet")
        self.assertEqual(event["next_id"], "sep_math_test")

    def test_failed_test_shows_extra_classes(self):
        self.play_math_test(answer_correctly=False)
        self.assertTrue(self.game.needs_math_classes())
        self.game.goto("sep_math_classes")
        self.assertEqual(self.game.state["event_id"], "sep_math_classes")

    def test_passed_test_skips_extra_classes(self):
        self.play_math_test(answer_correctly=True)
        self.assertFalse(self.game.needs_math_classes())
        self.game.goto("sep_math_classes")
        # papildu nodarbības un kojas (nav flaga) tiek izlaistas
        self.assertEqual(self.game.state["event_id"], "oct_jelgavas")


if __name__ == "__main__":
    unittest.main()
