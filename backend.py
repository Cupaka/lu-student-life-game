"""Spēles stāvoklis un noteikumi, neatkarīgi no Pygame saskarnes."""
import datetime
import random
from typing import Any

import database
import savegame


START_MIN_VALUE = 4
START_MAX_VALUE = 6
MAX_VALUE = 10
MAX_EFFECT = 2

MATH_QUESTION_COUNT = 5
MATH_POINTS_PER_QUESTION = 2
MATH_PASS_SCORE = 7

EXAM_TOPICS = [
    ("Rādītāji (pointers)", 3), ("Rekursija", 2), ("Masīvi", 1), ("Klases un objekti", 2),
    ("Dinamiskā atmiņa", 3), ("Cikli", 1), ("Funkcijas", 1), ("Saistītie saraksti", 3),
    ("Failu apstrāde", 2), ("Šabloni (templates)", 3), ("Mantošana", 2), ("Steks un rinda", 2),
]

MATH_QUESTIONS = [
    {
        "question": "Atrisini vienādojumu: 3x - 7 = 14",
        "options": ["5", "7", "9", "3"],
        "correct": 1,
    },
    {
        "question": "Aprēķini: 2³ · 2²",
        "options": ["16", "64", "32", "8"],
        "correct": 2,
    },
    {
        "question": "Aprēķini: log₂(16)",
        "options": ["4", "8", "2", "6"],
        "correct": 0,
    },
    {
        "question": "Kāda ir sin(30°) vērtība?",
        "options": ["1", "0", "√3/2", "1/2"],
        "correct": 3,
    },
    {
        "question": "Atrisini vienādojumu: x² - 9 = 0",
        "options": ["x = 9", "x = ±3", "x = 3", "x = ±9"],
        "correct": 1,
    },
    {
        "question": "Ja f(x) = 2x² - 3, aprēķini f(3).",
        "options": ["9", "12", "15", "18"],
        "correct": 2,
    },
    {
        "question": "Aprēķini: √144 + √25",
        "options": ["17", "13", "19", "12"],
        "correct": 0,
    },
    {
        "question": "Aprēķini: log₁₀(1000)",
        "options": ["10", "100", "2", "3"],
        "correct": 3,
    },
    {
        "question": "Aprēķini: 3/4 + 1/2",
        "options": ["4/6", "5/4", "4/4", "3/8"],
        "correct": 1,
    },
    {
        "question": "Kāda ir cos(60°) vērtība?",
        "options": ["0", "1", "1/2", "√3/2"],
        "correct": 2,
    },
]


class GameBackend:
    def __init__(self, look_options):
        self.look_keys = tuple(look_options)
        self.db = database.init_db()
        self.new_state()

    def new_math_test(self):
        """Izveido matemātikas testa sākuma stāvokli."""
        return {
            "completed": False,
            "passed": False,
            "score": 0,
            "grade": 0,
            "question_ids": [],
            "current_question": 0,
            "correct_answers": 0,
        }

    def new_state(self):
        self.state: dict[str, Any] = {
            "name": "",
            "look": {key: 0 for key in self.look_keys},
            "stats": {
                attr: random.randint(START_MIN_VALUE, START_MAX_VALUE)
                for attr in database.ATTRIBUTES
            },
            "flags": [],
            "event_id": "contract",
            "location_hub_event_id": None,
            "exam": {},
            "math_test": self.new_math_test(),
        }

    def save(self):
        savegame.save_game(self.state)

    def has_save(self):
        return savegame.load_game() is not None

    def load_game(self):
        state = savegame.load_game()
        if state is None:
            raise FileNotFoundError("Nav atrasta saglabāta spēle.")
        if not isinstance(state, dict):
            raise ValueError("Saglabātās spēles datu formāts nav derīgs.")
        # Veciem saglabājumiem (pirms matemātikas testa) pieliek tukšu testa stāvokli
        state.setdefault("math_test", self.new_math_test())
        state.setdefault("location_hub_event_id", None)
        self.state = state
        return self.state

    def delete_save(self):
        savegame.delete_save()

    def _get_event(self, event_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        event_data = database.get_event(self.db, event_id)
        if event_data is None:
            raise LookupError(f"Datubāzē nav atrasts notikums: {event_id}")
        return event_data

    def get_current_event(self) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        return self._get_event(self.state["event_id"])

    def goto(self, event_id):
        """Pāriet uz notikumu, izlaižot notikumus bez vajadzīgā karoga."""
        while event_id:
            event, _ = self._get_event(event_id)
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
        if self.check_game_over():
            raise ValueError("Spēle jau ir beigusies.")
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

    def get_exam_result(self):
        exam = self.state["exam"]
        if "grade" not in exam:
            return None
        return {
            "hits": exam["hits"],
            "total": exam.get("total", 10),
            "bonus": exam.get("bonus", 0),
            "grade": exam["grade"],
            "passed": exam["passed"],
            "message": exam.get("message", "Eksāmens jau pabeigts."),
            "changes": exam.get("changes", {}).copy(),
        }

    def finish_exam(self, hits, circles_total):
        result = self.get_exam_result()
        if result is not None:
            return result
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
        self.state["exam"].update({
            "total": circles_total,
            "bonus": bonus,
            "message": message,
            "changes": changes,
        })
        self.save()
        return self.get_exam_result()

    def start_math_test(self):
        """Izvēlas matemātikas testa jautājumus."""
        math_test = self.state["math_test"]
        if math_test["completed"]:
            return
        if not math_test["question_ids"]:
            math_test["question_ids"] = random.sample(range(len(MATH_QUESTIONS)), MATH_QUESTION_COUNT)
            self.save()

    def get_math_question(self):
        """Atgriež pašreizējo matemātikas testa jautājumu."""
        math_test = self.state["math_test"]
        if math_test["completed"] or not math_test["question_ids"]:
            return None
        index = math_test["current_question"] # jautajuma pozīcija šajā tetsa
        question_id = math_test["question_ids"][index] # jautājuma pozīcija kopējā bankā
        question = MATH_QUESTIONS[question_id]

        return{
            "question": question["question"],
            "options": question["options"].copy(),
        }

    def answer_math_question(self, selected_index):
        """Pārbauda atbildi un saglabā testa progresu."""
        math_test = self.state["math_test"]
        if math_test["completed"] or not math_test["question_ids"]:
            return None
        index = math_test["current_question"] # jautajuma pozīcija šajā tetsa
        question_id = math_test["question_ids"][index] # jautājuma pozīcija kopējā bankā
        question = MATH_QUESTIONS[question_id]

        if not 0 <= selected_index < len(question["options"]):
            raise ValueError("Nederīgs atbildes indekss!")
        is_correct = selected_index == question["correct"]
        if is_correct:
            math_test["correct_answers"] += 1
        math_test["current_question"] += 1

        if math_test["current_question"] == MATH_QUESTION_COUNT:
            self.finish_math_test(math_test["correct_answers"])
        else:
            self.save()

        return is_correct


    def finish_math_test(self, correct_answers):
        """Aprēķina un saglabā matemātikas testa rezultātu."""
        if not 0 <= correct_answers <= MATH_QUESTION_COUNT:
            raise ValueError("Nederīgs pareizo atbilžu skaits!")
        if self.state["math_test"]["completed"]:
            return self.state["math_test"]

        score = correct_answers * MATH_POINTS_PER_QUESTION
        grade = max(1, score)
        passed = grade >= MATH_PASS_SCORE

        self.state["math_test"].update({
            "completed": True,
            "passed": passed,
            "score": score,
            "grade": grade,
        })

        flag = "math_passed" if passed else "math_failed"
        if flag not in self.state["flags"]:
            self.state["flags"].append(flag)
        self.save()
        return self.state["math_test"]

    def needs_math_classes(self):
        """Nosaka, vai studentam jāapmeklē papildu matemātikas nodarbības."""
        math_test = self.state["math_test"]

        return math_test["completed"] and not math_test["passed"]

    def check_game_over(self):
        stats = self.state["stats"]
        if stats["dziviba"] <= 0:
            return "Tava dzīvība nokritās līdz 0. Studentu dzīve tevi pieveica..."
        if stats["motivacija"] <= 0:
            return "Motivācija ir 0. Tu izstājies no universitātes."
        return None
