"""
savegame.py — saglabāšana un ielāde ar JSON.
"""
import json
import os

SAVE_PATH = os.path.join(os.path.dirname(__file__), "save.json")


def save_game(state: dict):
    with open(SAVE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)   # ensure_ascii=False -> ā, ē, ī paliek lasāmi


def load_game():
    if not os.path.exists(SAVE_PATH):
        return None
    with open(SAVE_PATH, encoding="utf-8") as f:
        return json.load(f)


def delete_save():
    if os.path.exists(SAVE_PATH):
        os.remove(SAVE_PATH)
