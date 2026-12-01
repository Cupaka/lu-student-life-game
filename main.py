"""
LU pirmā kursa datorsistēmu studenta dzīve
Spēle starp BitLife (izvēles + atribūti) un Gacha Life (tēla izskats).

Palaišana:   python main.py
Bibliotēkas: pygame, pillow, json, sqlite3, datetime, random, math, os
"""
import os
import math
import random
import datetime
import pygame

import database
import character
import savegame

# ------------------------------------------------------------------ iestatījumi
WIDTH, HEIGHT = 1280, 720
FPS = 60
START_VALUE = 5          # katrs atribūts sākumā 5 no 10
MAX_VALUE = 10
MAX_EFFECT = 2           # dokumenta noteikums: max +2 / min -2 par vienu izvēli

LOCATIONS = {            # location id (no DB) -> nosaukums ekrānā
    "majas": "Mājas",
    "kojas": "Kojas",
    "raina": "Raiņa bulvāris",
    "jelgavas": "Jelgavas iela",
    "lekciju_telpa": "Lielā lekciju telpa",
    "t_kabinets": "T. kabinets",
    "seminaru_telpa": "Semināru telpa",
}
MONTHS = ["janvāris", "februāris", "marts", "aprīlis", "maijs", "jūnijs", "jūlijs",
          "augusts", "septembris", "oktobris", "novembris", "decembris"]
EXAM_TOPICS = [  # (tēma, grūtība 1-3) — biļete tiek izvilkta ar random
    ("Rādītāji (pointers)", 3), ("Rekursija", 2), ("Masīvi", 1), ("Klases un objekti", 2),
    ("Dinamiskā atmiņa", 3), ("Cikli", 1), ("Funkcijas", 1), ("Saistītie saraksti", 3),
    ("Failu apstrāde", 2), ("Šabloni (templates)", 3), ("Mantošana", 2), ("Steks un rinda", 2),
]

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
PANEL = (20, 22, 35, 215)
ACCENT = (110, 140, 255)
GREEN, RED = (90, 200, 120), (230, 90, 90)


# ------------------------------------------------------------------ palīgfunkcijas
def font(size, bold=False):
    return pygame.font.SysFont("arial,dejavusans,segoeui,helvetica", size, bold=bold)


def wrap_text(text, fnt, max_width):
    """Sadala tekstu rindās, lai tas ietilpst max_width pikseļos."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            test = (line + " " + word).strip()
            if fnt.size(test)[0] <= max_width:
                line = test
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def draw_panel(surf, rect, color=PANEL, radius=16):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, color, s.get_rect(), border_radius=radius)
    surf.blit(s, rect.topleft)


def pretty_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}. {MONTHS[d.month - 1]}, {d.year}"


class Button:
    def __init__(self, rect, text, value=None, fnt_size=22):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.value = value
        self.fnt = font(fnt_size)

    def draw(self, surf):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        color = ACCENT if hover else (55, 60, 90)
        pygame.draw.rect(surf, color, self.rect, border_radius=12)
        pygame.draw.rect(surf, WHITE, self.rect, 2, border_radius=12)
        label = self.fnt.render(self.text, True, WHITE)
        surf.blit(label, label.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


# ------------------------------------------------------------------ spēle
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("LU pirmā kursa datorsistēmu studenta dzīve")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.db = database.init_db()
        self.f_big, self.f_mid, self.f_small = font(40, True), font(26), font(20)
        self.bg_cache = {}
        self.new_state()
        self.scene = "menu"
        self.char_surface = character.build_character(self.state["look"])

    # ---------- stāvoklis (tas, ko saglabā JSON failā)
    def new_state(self):
        self.state = {
            "name": "",
            "look": {k: 0 for k in character.OPTIONS},
            "stats": {a: START_VALUE for a in database.ATTRIBUTES},
            "flags": [],
            "event_id": "contract",
            "exam": {},
        }

    def save(self):
        savegame.save_game(self.state)

    # ---------- notikumi
    def goto(self, event_id):
        """Pāriet uz notikumu; izlaiž tos, kam vajag flagu, kura tev nav."""
        while event_id:
            ev, _ = database.get_event(self.db, event_id)
            if ev["require_flag"] and ev["require_flag"] not in self.state["flags"]:
                event_id = ev["next_id"]
                continue
            break
        self.state["event_id"] = event_id
        self.load_current_event()
        self.save()

    def load_current_event(self):
        self.event, self.choices = database.get_event(self.db, self.state["event_id"])
        self.scene = {"choice": "event", "number": "number",
                      "minigame": "minigame", "end": "end"}[self.event["type"]]
        self.buttons = []
        if self.scene == "event":
            y = HEIGHT - 70 - 60 * len(self.choices)
            for ch in self.choices:
                self.buttons.append(Button((340, y, 900, 50), ch["text"], ch))
                y += 60
        elif self.scene == "number":
            self.number_text = ""
            self.number_error = ""
        elif self.scene == "minigame":
            self.start_minigame()
        elif self.scene == "end":
            self.buttons = [Button((WIDTH // 2 - 150, HEIGHT - 100, 300, 55), "Sākt no jauna", "restart")]

    def apply_effects(self, effects):
        changes = {}
        for attr, val in effects.items():
            val = max(-MAX_EFFECT, min(MAX_EFFECT, val))     # ierobežo -2..+2
            old = self.state["stats"][attr]
            self.state["stats"][attr] = max(0, min(MAX_VALUE, old + val))
            changes[attr] = val
        return changes

    def choose(self, choice):
        changes = self.apply_effects(choice["effects"])
        if choice["set_flag"] and choice["set_flag"] not in self.state["flags"]:
            self.state["flags"].append(choice["set_flag"])
        self.result_text = choice["result"] or ""
        self.result_changes = changes
        self.next_after_result = choice["next_id"] or self.event["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Tālāk  →", "next")]
        self.save()

    def check_game_over(self):
        s = self.state["stats"]
        if s["dziviba"] <= 0:
            return "Tava dzīvība nokritās līdz 0. Studentu dzīve tevi pieveica..."
        if s["motivacija"] <= 0:
            return "Motivācija ir 0. Tu izstājies no universitātes."
        return None

    # ---------- eksāmena biļete (skaitlis 1-26)
    def submit_number(self):
        if not self.number_text.isdigit() or not 1 <= int(self.number_text) <= 26:
            self.number_error = "Trukšāns skatās uz tevi. \"No 1 līdz 26.\""
            return
        n = int(self.number_text)
        rng = random.Random(n * 7919 + datetime.date.today().toordinal())
        topic, difficulty = rng.choice(EXAM_TOPICS)
        self.state["exam"] = {"number": n, "topic": topic, "difficulty": difficulty}
        self.result_text = (f"Tu saki \"{n}\". Trukšāns kaut ko ieklikšķina...\n\n"
                            f"Tava tēma: {topic}  (grūtība {'★' * difficulty})")
        self.result_changes = {}
        self.next_after_result = self.event["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Sākt atbildēt", "next")]
        self.save()

    # ---------- minigame: klikšķini uz aplīšiem
    def start_minigame(self):
        diff = self.state["exam"].get("difficulty", 2)
        know = self.state["stats"]["zinasanas"]
        # vairāk zināšanu -> aplīši dzīvo ilgāk; grūtāka tēma -> īsāk
        self.circle_life = 1.6 + know * 0.12 - diff * 0.25
        self.circles_total = 10
        self.circles_done = 0
        self.hits = 0
        self.circle = None
        self.spawn_circle()

    def spawn_circle(self):
        self.circle = {
            "x": random.randint(380, WIDTH - 80),
            "y": random.randint(230, HEIGHT - 80),
            "r": 45,
            "born": pygame.time.get_ticks() / 1000,
        }

    def update_minigame(self):
        age = pygame.time.get_ticks() / 1000 - self.circle["born"]
        if age > self.circle_life:          # nepaspēji -> garām
            self.next_circle()

    def click_minigame(self, pos):
        age = pygame.time.get_ticks() / 1000 - self.circle["born"]
        r = self.circle["r"] * (1 - age / self.circle_life)
        dist = math.hypot(pos[0] - self.circle["x"], pos[1] - self.circle["y"])
        if dist <= max(r, 12):
            self.hits += 1
            self.next_circle()

    def next_circle(self):
        self.circles_done += 1
        if self.circles_done >= self.circles_total:
            self.finish_exam()
        else:
            self.spawn_circle()

    def finish_exam(self):
        bonus = 1 if "draugs" in self.state["flags"] else 0     # draugs palīdzēja mācīties
        grade = max(1, min(10, self.hits + bonus))
        passed = grade >= 4
        self.state["exam"].update({"hits": self.hits, "grade": grade, "passed": passed})
        if grade >= 8:
            eff, txt = {"sekmes": 2, "labsajuta": 2, "motivacija": 1}, "Trukšāns pamāj ar galvu. Izcili!"
        elif passed:
            eff, txt = {"sekmes": 1, "labsajuta": 1}, "\"Nu... ieskaitīts.\" Tu izelpo."
        else:
            eff, txt = {"sekmes": -2, "labsajuta": -2, "motivacija": -1}, "\"Uz tikšanos pārlikšanā.\""
        bonus_txt = "\n(+1 punkts, jo draugs tev palīdzēja sagatavoties)" if bonus else ""
        self.result_text = f"Pareizas atbildes: {self.hits}/{self.circles_total}{bonus_txt}\nAtzīme: {grade}\n\n{txt}"
        self.result_changes = self.apply_effects(eff)
        self.next_after_result = self.event["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Tālāk  →", "next")]
        self.save()

    # ---------- raksturu veidošana (Gacha daļa)
    def open_creator(self):
        self.scene = "create"
        self.buttons = []
        y = 170
        for key in character.OPTIONS:
            self.buttons.append(Button((620, y, 50, 45), "<", (key, -1)))
            self.buttons.append(Button((900, y, 50, 45), ">", (key, 1)))
            y += 65
        self.buttons.append(Button((620, HEIGHT - 110, 330, 60), "Sākt spēli", "start"))

    # ---------- galvenais cikls
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    self.handle(event)
            if self.scene == "minigame":
                self.update_minigame()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
        if self.scene not in ("menu", "create", "gameover"):
            self.save()
        pygame.quit()

    def handle(self, e):
        if self.scene == "menu":
            for b in self.menu_buttons():
                if b.clicked(e):
                    if b.value == "new":
                        savegame.delete_save()
                        self.new_state()
                        self.open_creator()
                    elif b.value == "continue":
                        self.state = savegame.load_game()
                        self.char_surface = character.build_character(self.state["look"])
                        self.load_current_event()
            return

        if self.scene == "create":
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_BACKSPACE:
                    self.state["name"] = self.state["name"][:-1]
                elif e.unicode.isprintable() and len(self.state["name"]) < 16:
                    self.state["name"] += e.unicode
            for b in self.buttons:
                if b.clicked(e):
                    if b.value == "start":
                        self.state["name"] = self.state["name"].strip() or "Students"
                        self.goto("contract")
                    else:
                        key, step = b.value
                        self.state["look"][key] = (self.state["look"][key] + step) % len(character.OPTIONS[key])
                        self.char_surface = character.build_character(self.state["look"])
            return

        if self.scene == "number" and e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.submit_number()
            elif e.key == pygame.K_BACKSPACE:
                self.number_text = self.number_text[:-1]
            elif e.unicode.isdigit() and len(self.number_text) < 2:
                self.number_text += e.unicode
            return

        if self.scene == "minigame" and e.type == pygame.MOUSEBUTTONDOWN:
            self.click_minigame(e.pos)
            return

        for b in self.buttons:
            if b.clicked(e):
                if self.scene == "event":
                    self.choose(b.value)
                elif self.scene == "result":
                    over = self.check_game_over()
                    if over:
                        self.scene = "gameover"
                        self.gameover_text = over
                        self.buttons = [Button((WIDTH // 2 - 150, HEIGHT - 100, 300, 55), "Sākt no jauna", "restart")]
                        savegame.delete_save()
                    else:
                        self.goto(self.next_after_result)
                elif b.value == "restart":
                    savegame.delete_save()
                    self.new_state()
                    self.open_creator()
                break

    # ---------- zīmēšana
    def menu_buttons(self):
        btns = [Button((WIDTH // 2 - 160, 360, 320, 60), "Jauna spēle", "new", 26)]
        if savegame.load_game():
            btns.append(Button((WIDTH // 2 - 160, 440, 320, 60), "Turpināt", "continue", 26))
        return btns

    def background(self, location):
        if location not in self.bg_cache:
            self.bg_cache[location] = character.load_background(
                location, (WIDTH, HEIGHT), LOCATIONS.get(location, location))
        return self.bg_cache[location]

    def draw_stats(self):
        rect = pygame.Rect(WIDTH - 300, 20, 280, 40 + 30 * len(database.ATTRIBUTES))
        draw_panel(self.screen, rect)
        self.screen.blit(self.f_small.render(self.state["name"], True, WHITE), (rect.x + 15, rect.y + 10))
        y = rect.y + 42
        for a in database.ATTRIBUTES:
            v = self.state["stats"][a]
            self.screen.blit(font(16).render(database.ATTR_LABELS[a], True, WHITE), (rect.x + 15, y))
            bar = pygame.Rect(rect.x + 130, y + 3, 130, 14)
            pygame.draw.rect(self.screen, (60, 60, 70), bar, border_radius=7)
            fill = bar.copy()
            fill.width = int(bar.width * v / MAX_VALUE)
            col = GREEN if v >= 6 else (230, 190, 70) if v >= 3 else RED
            pygame.draw.rect(self.screen, col, fill, border_radius=7)
            y += 30

    def draw_text_box(self, title, text, height=None):
        box = pygame.Rect(320, 60, WIDTH - 640, height or 300)
        draw_panel(self.screen, box)
        self.screen.blit(self.f_big.render(title, True, WHITE), (box.x + 20, box.y + 15))
        y = box.y + 75
        for line in wrap_text(text, self.f_mid, box.width - 40):
            self.screen.blit(self.f_mid.render(line, True, WHITE), (box.x + 20, y))
            y += 32

    def draw_character(self, x=40):
        bob = math.sin(pygame.time.get_ticks() / 400) * 4      # viegla "elpošana"
        self.screen.blit(self.char_surface, (x, HEIGHT - character.CHAR_SIZE[1] - 30 + bob))

    def draw(self):
        if self.scene == "menu":
            self.screen.blit(self.background("raina"), (0, 0))
            t = self.f_big.render("LU pirmā kursa datorsistēmu studenta dzīve", True, WHITE)
            self.screen.blit(t, t.get_rect(center=(WIDTH // 2, 250)))
            for b in self.menu_buttons():
                b.draw(self.screen)
            return

        if self.scene == "create":
            self.screen.blit(self.background("majas"), (0, 0))
            draw_panel(self.screen, pygame.Rect(580, 40, 420, HEIGHT - 80))
            self.screen.blit(self.f_big.render("Izveido savu tēlu", True, WHITE), (610, 60))
            name = self.state["name"] + ("|" if pygame.time.get_ticks() // 500 % 2 else "")
            self.screen.blit(self.f_small.render(f"Vārds: {name}", True, WHITE), (610, 125))
            y = 170
            for key in character.OPTIONS:
                lbl = f"{character.OPTION_LABELS[key]}  {self.state['look'][key] + 1}/{len(character.OPTIONS[key])}"
                s = self.f_small.render(lbl, True, WHITE)
                self.screen.blit(s, s.get_rect(center=(785, y + 22)))
                y += 65
            for b in self.buttons:
                b.draw(self.screen)
            self.screen.blit(pygame.transform.scale_by(self.char_surface, 1.3), (180, 60))
            return

        self.screen.blit(self.background(self.event["location"]), (0, 0))
        self.draw_character()
        self.draw_stats()
        date = f"{pretty_date(self.event['date'])}  •  {LOCATIONS.get(self.event['location'], '')}"
        self.screen.blit(self.f_small.render(date, True, WHITE), (20, 20))

        if self.scene == "event":
            self.draw_text_box(self.event["title"], self.event["text"])
        elif self.scene == "result":
            text = self.result_text
            if self.result_changes:
                parts = [f"{database.ATTR_LABELS[a]} {v:+d}" for a, v in self.result_changes.items() if v]
                text += "\n\n" + "   ".join(parts)
            self.draw_text_box(self.event["title"], text, 360)
        elif self.scene == "number":
            self.draw_text_box(self.event["title"], self.event["text"], 400)
            box = pygame.Rect(WIDTH // 2 - 80, 490, 160, 70)
            pygame.draw.rect(self.screen, WHITE, box, border_radius=12)
            s = self.f_big.render(self.number_text, True, BLACK)
            self.screen.blit(s, s.get_rect(center=box.center))
            if self.number_error:
                s = self.f_small.render(self.number_error, True, (255, 180, 180))
                self.screen.blit(s, s.get_rect(center=(WIDTH // 2, 590)))
        elif self.scene == "minigame":
            topic = self.state["exam"].get("topic", "")
            self.draw_text_box(f"Tēma: {topic}",
                               f"Klikšķini uz aplīšiem!   {self.circles_done}/{self.circles_total}   "
                               f"Trāpīti: {self.hits}", 110)
            c = self.circle
            age = pygame.time.get_ticks() / 1000 - c["born"]
            k = max(0.0, 1 - age / self.circle_life)
            r = int(c["r"] * k)
            pulse = int(6 * math.sin(age * 12))
            pygame.draw.circle(self.screen, WHITE, (c["x"], c["y"]), c["r"] + 8 + pulse, 2)
            pygame.draw.circle(self.screen, (int(255 * (1 - k)), int(200 * k), 90), (c["x"], c["y"]), max(r, 4))
        elif self.scene in ("end", "gameover"):
            if self.scene == "end":
                ex = self.state["exam"]
                summary = (f"{self.state['name']}, tu izdzīvoji pirmo semestri!\n\n"
                           f"Eksāmena atzīme: {ex.get('grade', '-')}  "
                           f"({'nokārtots' if ex.get('passed') else 'nenokārtots'})\n"
                           f"Dzīvo: {'kojās' if 'kojas' in self.state['flags'] else 'mājās'}\n"
                           f"Draugs kursā: {'ir' if 'draugs' in self.state['flags'] else 'nav'}")
                self.draw_text_box(self.event["title"], summary, 360)
            else:
                self.draw_text_box("Spēle beigusies", self.gameover_text, 200)
            for b in self.buttons:
                b.draw(self.screen)
            return

        for b in self.buttons:
            b.draw(self.screen)


if __name__ == "__main__":
    Game().run()
