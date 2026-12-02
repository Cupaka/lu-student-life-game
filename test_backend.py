
import unittest
from backend import GameBackend
from unittest.mock import patch


class TestBackend(unittest.TestCase):

    def setUp(self):
        self.game = GameBackend([])

    def tearDown(self):
        self.game.db.close()

    def test_start_value(self):
        self.assertEqual(
            self.game.state["stats"]["zinasanas"], 5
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


if __name__ == "__main__":
    unittest.main()
