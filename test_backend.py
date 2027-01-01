
import unittest
from backend import GameBackend
from unittest.mock import patch
import os
import tempfile


class TestBackend(unittest.TestCase):

    def setUp(self):
        with patch("backend.random.randint", return_value=5):
            self.game = GameBackend([])

    def tearDown(self):
        self.game.db.close()

    def test_start_value(self):
        self.game.new_state()
        for value in self.game.state["stats"].values():
            self.assertGreaterEqual(value, 4)
            self.assertLessEqual(value, 6)

    def test_random_start_values(self):
        values = [4, 5, 6, 4, 5, 6, 4, 5]
        with patch("backend.random.randint", side_effect=values):
            self.game.new_state()
        self.assertEqual(
            list(self.game.state["stats"].values()),
            values
        )

    def test_positive_effect(self):
        self.game.apply_effects({"zinasanas": 2})
        self.assertEqual(
            self.game.state["stats"]["zinasanas"], 7
        )

    def test_negative_effect(self):
        self.game.apply_effects({"energija": -2})
        self.assertEqual(
            self.game.state["stats"]["energija"], 3
        )

    def test_max_value(self):
        self.game.state["stats"]["zinasanas"] = 9
        changes = self.game.apply_effects({"zinasanas": 2})

        self.assertEqual(
            self.game.state["stats"]["zinasanas"], 10
        )
        self.assertEqual(changes["zinasanas"], 1)

    def test_min_value(self):
        self.game.state["stats"]["energija"] = 1
        changes = self.game.apply_effects({"energija": -2})

        self.assertEqual(
            self.game.state["stats"]["energija"], 0
        )
        self.assertEqual(changes["energija"], -1)

    def test_choice_saves_next_event(self):
        choice = {
            "effects": {"zinasanas": 2},
            "set_flag": None,
            "result": "Test",
            "next_id": "next_event",
        }

        event = {"next_id": "default_event"}

        with patch("backend.database.get_event") as mock_event:
            mock_event.return_value = ({"require_flag": None}, [])

            with patch.object(self.game, "save") as mock_save:
                self.game.choose(choice, event)

                self.assertEqual(
                    self.game.state["stats"]["zinasanas"], 7
                )
                self.assertEqual(
                    self.game.state["event_id"], "next_event"
                )
                mock_save.assert_called_once()

    def test_add_flag(self):
        choice = {
            "effects": {},
            "set_flag": "draugs",
            "result": "",
            "next_id": "next_event",
        }

        event = {"next_id": "next_event"}

        with patch.object(self.game, "goto"):
            self.game.choose(choice, event)

        self.assertIn("draugs", self.game.state["flags"])

    def test_no_duplicate_flags(self):
        self.game.state["flags"] = ["draugs"]

        choice = {
            "effects": {},
            "set_flag": "draugs",
            "result": "",
            "next_id": "next_event",
        }

        event = {"next_id": "next_event"}

        with patch.object(self.game, "goto"):
            self.game.choose(choice, event)

        self.assertEqual(
            self.game.state["flags"], ["draugs"]
        )

    def test_no_game_over(self):
        self.assertIsNone(self.game.check_game_over())

    def test_game_over_health(self):
        self.game.state["stats"]["dziviba"] = 0

        self.assertIsNotNone(self.game.check_game_over())

    def test_game_over_motivation(self):
        self.game.state["stats"]["motivacija"] = 0

        self.assertIsNotNone(self.game.check_game_over())

    def test_goto_with_required_flag(self):
        self.game.state["flags"] = ["draugs"]

        with patch("backend.database.get_event") as mock_event:
            mock_event.return_value = (
                {
                    "require_flag": "draugs",
                    "next_id": "next_event",
                },
                [],
            )

            with patch.object(self.game, "save"):
                self.game.goto("friend_event")

        self.assertEqual(
            self.game.state["event_id"], "friend_event"
        )

    def test_goto_without_required_flag(self):
        self.game.state["flags"] = []

        with patch("backend.database.get_event") as mock_event:
            mock_event.side_effect = [
                (
                    {
                        "require_flag": "draugs",
                        "next_id": "next_event",
                    },
                    [],
                ),
                (
                    {
                        "require_flag": None,
                        "next_id": None,
                    },
                    [],
                ),
            ]

            with patch.object(self.game, "save"):
                self.game.goto("friend_event")

        self.assertEqual(
            self.game.state["event_id"], "next_event"
        )

    def test_math_test_passed(self):
        with patch.object(self.game, "save"):
            result = self.game.finish_math_test(4)

        self.assertEqual(result["score"], 8)
        self.assertEqual(result["grade"], 8)
        self.assertTrue(result["passed"])
        self.assertTrue(result["completed"])

    def test_math_test_failed(self):
        with patch.object(self.game, "save"):
            result = self.game.finish_math_test(3)

        self.assertEqual(result["grade"], 6)
        self.assertFalse(result["passed"])
        self.assertTrue(result["completed"])

    def test_math_test_min_grade(self):
        with patch.object(self.game, "save"):
            result = self.game.finish_math_test(0)

        self.assertEqual(result["score"], 0)
        self.assertEqual(result["grade"], 1)
        self.assertFalse(result["passed"])

    def test_math_test_no_retake(self):
        with patch.object(self.game, "save") as mock_save:
            self.game.finish_math_test(3)
            result = self.game.finish_math_test(5)

        self.assertEqual(result["grade"], 6)
        self.assertFalse(result["passed"])
        mock_save.assert_called_once()

    def test_math_test_start(self):
        with patch.object(self.game, "save"):
            self.game.start_math_test()

        question_ids = self.game.state["math_test"]["question_ids"]

        self.assertEqual(len(question_ids), 5)
        self.assertEqual(len(set(question_ids)), 5)

    def test_math_test_resume(self):
        with patch.object(self.game, "save") as mock_save:
            self.game.start_math_test()

            first_questions = self.game.state["math_test"]["question_ids"].copy()

            self.game.start_math_test()

        self.assertEqual(
            self.game.state["math_test"]["question_ids"],
            first_questions
        )
        mock_save.assert_called_once()

    def test_get_math_question(self):
        self.game.state["math_test"]["question_ids"] = [0, 1, 2, 3, 4]

        question = self.game.get_math_question()

        self.assertEqual(
            question["question"],
            "Atrisini vienādojumu: 3x - 7 = 14"
        )
        self.assertEqual(len(question["options"]), 4)
        self.assertNotIn("correct", question)

    def test_get_math_question_before_start(self):
        self.assertIsNone(self.game.get_math_question())

    def test_get_math_question_after_finish(self):
        with patch.object(self.game, "save"):
            self.game.start_math_test()
            self.game.finish_math_test(4)

        self.assertIsNone(self.game.get_math_question())

    def test_math_correct_answer(self):
        self.game.state["math_test"]["question_ids"] = [0, 1, 2, 3, 4]

        with patch.object(self.game, "save"):
            result = self.game.answer_math_question(1)

        self.assertTrue(result)
        self.assertEqual(
            self.game.state["math_test"]["correct_answers"], 1
        )
        self.assertEqual(
            self.game.state["math_test"]["current_question"], 1
        )

    def test_math_wrong_answer(self):
        self.game.state["math_test"]["question_ids"] = [0, 1, 2, 3, 4]

        with patch.object(self.game, "save"):
            result = self.game.answer_math_question(0)

        self.assertFalse(result)
        self.assertEqual(
            self.game.state["math_test"]["correct_answers"], 0
        )
        self.assertEqual(
            self.game.state["math_test"]["current_question"], 1
        )

    def test_math_test_full_completion(self):
        self.game.state["math_test"]["question_ids"] = [0, 1, 2, 3, 4]

        with patch.object(self.game, "save"):
            for answer in [1, 2, 0, 3, 1]:
                self.game.answer_math_question(answer)

        math_test = self.game.state["math_test"]

        self.assertTrue(math_test["completed"])
        self.assertTrue(math_test["passed"])
        self.assertEqual(math_test["correct_answers"], 5)
        self.assertEqual(math_test["grade"], 10)

    def test_load_old_save(self):
        old_state = self.game.state.copy()
        del old_state["math_test"]

        with patch("backend.savegame.load_game",
                   return_value=old_state):
            self.game.load_game()

        self.assertIn("math_test", self.game.state)
        self.assertFalse(
            self.game.state["math_test"]["completed"]
        )
        self.assertEqual(
            self.game.state["math_test"]["grade"], 0
        )

    def test_math_test_load_progress(self):
        self.game.state["math_test"]["question_ids"] = [0, 1, 2, 3, 4]

        with patch.object(self.game, "save"):
            self.game.answer_math_question(1)
            self.game.answer_math_question(2)

        saved_state = self.game.state

        new_game = GameBackend([])
        self.addCleanup(new_game.db.close)

        with patch("backend.savegame.load_game",
                   return_value=saved_state):
            new_game.load_game()

        math_test = new_game.state["math_test"]

        self.assertEqual(math_test["current_question"], 2)
        self.assertEqual(math_test["correct_answers"], 2)
        self.assertFalse(math_test["completed"])

        question = new_game.get_math_question()
        self.assertEqual(
            question["question"],
            "Aprēķini: log₂(16)"
        )

    def test_math_classes_before_test(self):
        self.assertFalse(self.game.needs_math_classes())

    def test_math_classes_passed(self):
        with patch.object(self.game, "save"):
            self.game.finish_math_test(4)

        self.assertFalse(self.game.needs_math_classes())
        self.assertIn("math_passed", self.game.state["flags"])
        self.assertNotIn("math_failed", self.game.state["flags"])

    def test_math_classes_failed(self):
        with patch.object(self.game, "save"):
            self.game.finish_math_test(3)

        self.assertTrue(self.game.needs_math_classes())
        self.assertIn("math_failed", self.game.state["flags"])
        self.assertNotIn("math_passed", self.game.state["flags"])

    def test_exam_no_double_effects(self):
        with patch.object(self.game, "save") as mock_save:
            first_result = self.game.finish_exam(8, 10)
            stats = self.game.state["stats"].copy()

            second_result = self.game.finish_exam(1, 10)

        self.assertEqual(first_result, second_result)
        self.assertEqual(self.game.state["stats"], stats)
        mock_save.assert_called_once()

    def test_game_over_blocks_choice(self):
        self.game.state["stats"]["dziviba"] = 0
        event, choices = self.game.get_current_event()
        with self.assertRaises(ValueError):
            self.game.choose(choices[0], event)



    

if __name__ == "__main__":
    unittest.main()
