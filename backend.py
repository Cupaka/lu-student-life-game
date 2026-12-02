"""Spēles stāvoklis un noteikumi, neatkarīgi no Pygame saskarnes."""
import datetime
import random

import database
import savegame


START_VALUE = 5
MAX_VALUE = 10
MAX_EFFECT = 2

EXAM_TOPICS = [
    ("Rādītāji (pointers)", 3), ("Rekursija", 2), ("Masīvi", 1), ("Klases un objekti", 2),
    ("Dinamiskā atmiņa", 3), ("Cikli", 1), ("Funkcijas", 1), ("Saistītie saraksti", 3),
    ("Failu apstrāde", 2), ("Šabloni (templates)", 3), ("Mantošana", 2), ("Steks un rinda", 2),
]


class GameBackend:
    def __init__(self, look_options):
        self.look_keys = tuple(look_options)
        self.db = database.init_db()
        self.new_state()

    def new_state(self):
        self.state = {
            "name": "",
            "look": {key: 0 for key in self.look_keys},
            "stats": {attr: START_VALUE for attr in database.ATTRIBUTES},
            "flags": [],
            "event_id": "contract",
            "exam": {},
        }

    def save(self):
        savegame.save_game(self.state)

    def has_save(self):
        return savegame.load_game() is not None

    def load_game(self):
        self.state = savegame.load_game()
        return self.state

    def delete_save(self):
        savegame.delete_save()

    def get_current_event(self):
        return database.get_event(self.db, self.state["event_id"])

    def goto(self, event_id):
        """Pāriet uz notikumu, izlaižot notikumus bez vajadzīgā karoga."""
        while event_id:
            event, _ = database.get_event(self.db, event_id)
            if event["require_flag"] and event["require_flag"] not in self.state["flags"]:
                event_id = event["next_id"]
                continue
            break
        self.state["event_id"] = event_id
        self.save()

    def apply_effects(self, effects):
        """Maina atribūtus un atgriež faktiskās izmaiņas."""
        changes = {}
        for attr, value in effects.items():
            value = max(-MAX_EFFECT, min(MAX_EFFECT, value))
            old_value = self.state["stats"][attr]
            new_value = max(0, min(MAX_VALUE, old_value + value))
            self.state["stats"][attr] = new_value
            changes[attr] = new_value - old_value
        return changes

    def choose(self, choice, event):
        changes = self.apply_effects(choice["effects"])
        if choice["set_flag"] and choice["set_flag"] not in self.state["flags"]:
            self.state["flags"].append(choice["set_flag"])
        next_id = choice["next_id"] or event["next_id"]
        self.goto(next_id)
        return {
            "text": choice["result"] or "",
            "changes": changes,
            "next_id": next_id,
        }

    def choose_exam_number(self, number):
        rng = random.Random(number * 7919 + datetime.date.today().toordinal())
        topic, difficulty = rng.choice(EXAM_TOPICS)
        self.state["exam"] = {"number": number, "topic": topic, "difficulty": difficulty}
        self.save()
        return topic, difficulty

    def get_circle_life(self):
        difficulty = self.state["exam"].get("difficulty", 2)
        knowledge = self.state["stats"]["zinasanas"]
        return 1.6 + knowledge * 0.12 - difficulty * 0.25

    def finish_exam(self, hits, circles_total):
        bonus = 1 if "draugs" in self.state["flags"] else 0
        grade = max(1, min(10, hits + bonus))
        passed = grade >= 4
        self.state["exam"].update({"hits": hits, "grade": grade, "passed": passed})

        if grade >= 8:
            effects = {"sekmes": 2, "labsajuta": 2, "motivacija": 1}
            message = "Trukšāns pamāj ar galvu. Izcili!"
        elif passed:
            effects = {"sekmes": 1, "labsajuta": 1}
            message = "\"Nu... ieskaitīts.\" Tu izelpo."
        else:
            effects = {"sekmes": -2, "labsajuta": -2, "motivacija": -1}
            message = "\"Uz tikšanos pārlikšanā.\""

        changes = self.apply_effects(effects)
        self.save()
        return {
            "hits": hits,
            "total": circles_total,
            "bonus": bonus,
            "grade": grade,
            "passed": passed,
            "message": message,
            "changes": changes,
        }

    def check_game_over(self):
        stats = self.state["stats"]
        if stats["dziviba"] <= 0:
            return "Tava dzīvība nokritās līdz 0. Studentu dzīve tevi pieveica..."
        if stats["motivacija"] <= 0:
            return "Motivācija ir 0. Tu izstājies no universitātes."
        return None
