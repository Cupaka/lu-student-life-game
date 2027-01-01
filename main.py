"""
LU pirmā kursa datorsistēmu studenta dzīve
Spēle starp BitLife (izvēles + atribūti) un Gacha Life (tēla izskats).

Palaišana:   python main.py
Bibliotēkas: pygame, pillow, json, sqlite3, datetime, random, math, os
"""
import math
import os
import random
import datetime
import pygame

import database
import character
from backend import GameBackend, MAX_VALUE, MATH_QUESTION_COUNT

# Mape, kurā atrodas main.py — lai bildes atrodas arī tad, ja spēli palaiž no citas mapes
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# -------------------------- IESTATĪJUMI --------------------------
WIDTH, HEIGHT = 1280, 720

LEFT_PANEL = pygame.Rect(20, 20, 320, 680)
RIGHT_PANEL = pygame.Rect(360, 20, 900, 680)

FPS = 60
LOCATIONS = {           
    "majas": "Mājas",
    "kojas": "Kopmītnes",
    "raina": "Raiņa bulvāris",
    "jelgavas": "Jelgavas iela",
    "lekciju_telpa": "Lielā lekciju telpa",
    "t_kabinets": "Trukšāna kabinets",
    "seminaru_telpa": "Semināru telpa",
}

MONTHS = ["janvāris", "februāris", "marts", "aprīlis", "maijs", "jūnijs", "jūlijs",
          "augusts", "septembris", "oktobris", "novembris", "decembris"]

# spēles krāsas
COLORS = {
    # Galvenie foni
    "background": (39, 47, 39),
    "panel": (198, 197, 174, 250),
    "left_panel": (232, 225, 209, 255),
    "left_panel_card": (242, 235, 221, 255),
    "panel_light": (218, 215, 193, 250),

    # Kartītes un dialogi
    "dialog": (235, 229, 212, 250),
    "card": (235, 229, 212, 255),

    # Pogas
    "button": (91, 103, 72),
    "button_hover": (183, 132, 66),
    "button_border": (68, 77, 54),

    # Akcenti
    "accent": (183, 132, 66),
    "accent_light": (193, 146, 79),

    # Teksti
    "text": (48, 45, 37),
    "text_muted": (88, 83, 68),
    "left_text": (48, 45, 37),
    "left_text_muted": (103, 94, 75),
    "button_text": (246, 240, 228),

    # Statistika
    "bar_background": (133, 130, 110),
    "success": (112, 142, 91),
    "warning": (196, 151, 70),
    "danger": (173, 91, 75),
    "status_money": (112, 142, 91),
    "status_life": (173, 91, 75),
    "status_energy": (196, 151, 70),
    "status_wellbeing": (105, 139, 109),
    "status_knowledge": (105, 129, 133),
    "status_luck": (138, 145, 91),
    "status_motivation": (190, 119, 65),

    # Apmales
    "border": (111, 112, 91),
}

STAT_COLORS = {
    "nauda": "status_money",
    "dziviba": "status_life",
    "energija": "status_energy",
    "estgriba": "status_energy",
    "motivacija": "status_motivation",
    "labsajuta": "status_wellbeing",
    "zinasanas": "status_knowledge",
    "sekmes": "status_luck",
}

LOCATION_CARDS = (
    ("jelgavas_7", "Jelgavas ielas 7. stāvs", "LU-dabasmaja.jpg"),
    ("ednica", "Ēdnīca", "LU-rainabulvaris.jpg"),
    ("tualete", "Tualete", "LU-zinatnumaja.jpg"),
    ("ara", "Ārā pie skolas", "begin_screen.jpg"),
    ("biblioteka", "Bibliotēka", "dokumenta_parakstisana.jpg"),
    ("macibu_labosana", "Mācību labošana", "LU-zinatnumaja.jpg"),
)

LOCATION_STORIES = {
    "jelgavas_7": ("location_jelgavas_7", "location_jelgavas_7_2"),
    "ednica": ("location_ednica", "location_ednica_2"),
    "tualete": ("location_tualete", "location_tualete_2"),
    "ara": ("location_ara", "location_ara_2"),
    "biblioteka": ("location_biblioteka", "location_biblioteka_2"),
    "macibu_labosana": (
        "location_macibu_labosana",
        "location_macibu_labosana_2",
    ),
}
LOCATION_CARD_POSITIONS = (
    (70, 160), (460, 160), (850, 160),
    (70, 390), (460, 390), (850, 390)
)
LOCATION_CARD_SIZE = (360, 198)
ENDLESS_LOCATION_IDS = {"macibu_labosana"}


# -------------------------- PALĪGFUNKCIJAS --------------------------

def font(size, bold=False):
    return pygame.font.SysFont("arial,dejavusans,segoeui,helvetica", size, bold=bold)

# Sadala tekstu rindās, lai tas ietilpst max_width pikseļos
def wrap_text(text, fnt, max_width):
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

# Paneļu zīmēšama, piem., tie, kas atrodas aiz spēles teksta
def draw_panel(surf, rect, color=None, radius=16):
    if color is None:
        color = COLORS["panel"]

    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, color, s.get_rect(), border_radius=radius)
    surf.blit(s, rect.topleft)

def cover_image(image, size):
    scale = max(size[0] / image.get_width(), size[1] / image.get_height())
    scaled_size = (
        round(image.get_width() * scale),
        round(image.get_height() * scale)
    )
    scaled = pygame.transform.smoothscale(image, scaled_size)
    crop = pygame.Rect(0, 0, *size)
    crop.center = scaled.get_rect().center
    return scaled.subsurface(crop).copy()

def rounded_image(image, radius=14):
    rounded = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    rounded.blit(image, (0, 0))
    mask = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(
        mask,
        (255, 255, 255, 255),
        mask.get_rect(),
        border_radius=radius
    )
    rounded.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return rounded

# Pārveido datumu no ISO formāta uz cilvēkam saprotamam
def pretty_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}. {MONTHS[d.month - 1]}, {d.year}"

# Klase, lai varētu izveidot vairākas pogas
class Button:
    def __init__(self, rect, text, value=None, fnt_size=22):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.value = value
        self.fnt = font(fnt_size)

    def draw(self, surf):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        color = COLORS["button_hover"] if hover else COLORS["button"]
        pygame.draw.rect(
            surf, color, self.rect, border_radius=12
        )
        pygame.draw.rect(
            surf, COLORS["button_border"], self.rect, 2, border_radius=12
        )
        label = self.fnt.render(self.text, True, COLORS["button_text"])
        surf.blit(label, label.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))



# -------------------------- SPĒLE --------------------------

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Latvijas universitātes studenta dzīve")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.cursor_shape = pygame.SYSTEM_CURSOR_ARROW
        menu_image_path = os.path.join(
            BASE_DIR, "assets", "locations", "begin_screen.jpg"
        )
        menu_image = pygame.image.load(menu_image_path).convert()
        menu_scale = max(
            WIDTH / menu_image.get_width(),
            HEIGHT / menu_image.get_height()
        )
        menu_size = (
            round(menu_image.get_width() * menu_scale),
            round(menu_image.get_height() * menu_scale)
        )
        self.menu_background = pygame.transform.smoothscale(
            menu_image, menu_size
        )
        self.menu_background_rect = self.menu_background.get_rect(
            center=(WIDTH // 2, HEIGHT // 2)
        )
        location_card_sources = {}
        self.location_card_images = {}
        self.location_card_hover_images = {}
        for location_id, _, filename in LOCATION_CARDS:
            if filename not in location_card_sources:
                path = os.path.join(BASE_DIR, "assets", "locations", filename)
                location_card_sources[filename] = pygame.image.load(path).convert()
            cropped = cover_image(location_card_sources[filename], (350, 142))
            self.location_card_images[location_id] = rounded_image(cropped, 14)
            hover_cropped = cover_image(
                location_card_sources[filename],
                (358, 150)
            )
            self.location_card_hover_images[location_id] = rounded_image(
                hover_cropped,
                14
            )
        self.clock = pygame.time.Clock()
        self.backend = GameBackend(character.OPTIONS)
        self.f_big, self.f_mid, self.f_small = font(40, True), font(26), font(20)
        self.bg_cache = {}
        self.scene = "menu"
        self.char_surface = character.build_character(self.state["look"])
        
        # Lokāciju bildes (assets/locations). Atslēga = notikuma "location" no database.py
        location_files = {
            "majas": "dokumenta_parakstisana.jpg",
            "raina": "LU-rainabulvaris.jpg",
            "jelgavas": "LU-dabasmaja.jpg",
            "lekciju_telpa": "LU-zinatnumaja.jpg",
        }
        self.location_images = {}
        for location, filename in location_files.items():
            path = os.path.join(BASE_DIR, "assets", "locations", filename)
            if os.path.exists(path):
                self.location_images[location] = pygame.image.load(path).convert()

        # Matemātikas testa atgriezeniskā saite ("Pareizi!" / "Nepareizi")
        self.math_feedback = ""

    @property
    def state(self):
        return self.backend.state

    # ------ Notikumi un ekrānu sagatavošana -------
    
    def new_state(self):
        self.backend.new_state()

    # Pārslēdz spēli uz nākamo notikumu
    def goto(self, event_id):
        self.backend.goto(event_id)
        self.load_current_event()

    # Notikumu ielāde
    def load_current_event(self):
        self.event, self.choices = self.backend.get_current_event()
        over = self.backend.check_game_over()
        if over:
            self.show_game_over(over)
            return
        
        self.scene = {
            "choice": "event",
            "number": "number",
            "minigame": "minigame",
            "math_test": "math_test",
            "locations": "locations",
            "location_story": "location_story",
            "end": "end",
        }[self.event["type"]]
        self.buttons = []

        if self.scene == "locations":
            if not self.event["next_id"]:
                raise ValueError(
                    "Brīvā laika notikumam nav norādīts nākamais sižeta notikums."
                )
            self.state["location_hub_event_id"] = self.event["id"]
            self.buttons = [
                Button(
                    (WIDTH // 2 - 120, HEIGHT - 96, 240, 52),
                    "Pabeigt",
                    "finish_locations"
                )
            ]
        elif self.scene == "location_story":
            hub_event_id = self.state.get("location_hub_event_id")
            if not hub_event_id:
                raise ValueError(
                    "Lokācijas stāstam nav norādīts atgriešanās notikums."
                )
            if not self.choices:
                raise ValueError("Lokācijas stāstam nav pievienotu izvēļu.")
            self.event["next_id"] = hub_event_id
            for choice in self.choices:
                choice["next_id"] = hub_event_id

        if self.scene in ("event", "location_story"):
            button_height = 42
            button_gap = 8

            total_height = (
                len(self.choices) * button_height
                + (len(self.choices) - 1) * button_gap
            )

            start_y = RIGHT_PANEL.bottom - 15 - total_height

            for ch in self.choices:
                self.buttons.append(
                    Button(
                        (
                            RIGHT_PANEL.x + 20,
                            start_y,
                            RIGHT_PANEL.width - 40,
                            button_height
                        ),
                        ch["text"],
                        ch
                    )
                )

                start_y += button_height + button_gap
        # Ja notikums ir skaitļa ievades ekrāns
        elif self.scene == "number":
            self.number_text = ""
            self.number_error = ""
            
        # Ja notikums ir minigame
        elif self.scene == "minigame":
            result = self.backend.get_exam_result()
            if result is not None:
                self.show_exam_result(result)
            else:
                self.start_minigame()
            
        # Ja notikums ir matemātikas tests
        elif self.scene == "math_test":
            self.start_math_test()

        # Ja spēle beigusies, parādas poga, lai sāktu no jauna
        elif self.scene == "end":
            self.buttons = [Button((WIDTH // 2 - 150, HEIGHT - 100, 300, 55), "Sākt no jauna", "restart")]

    # Spēlētāja izvēles apstrāde
    def choose(self, choice):
        result = self.backend.choose(choice, self.event)
        self.result_text = result["text"]
        self.result_changes = result["changes"]
        self.next_after_result = result["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Tālāk  →", "next")]

    def has_failing_grade(self):
        math_test = self.state.get("math_test", {})
        exam_grade = self.state.get("exam", {}).get("grade")
        failed_math = math_test.get("completed") and not math_test.get("passed")
        return failed_math or (
            isinstance(exam_grade, int) and exam_grade < 4
        )

    def available_location_story(self, location_id):
        stories = LOCATION_STORIES[location_id]
        is_endless = location_id in ENDLESS_LOCATION_IDS
        if is_endless and not self.has_failing_grade():
            return None

        completed_flags = self.state["flags"]
        for story_id in stories:
            if f"{story_id}_completed" not in completed_flags:
                return story_id
        if is_endless:
            return stories[0]
        return None

    # eksāmena biļete (skaitlis 1-26)
    def submit_number(self):
        if not self.number_text.isdigit() or not 1 <= int(self.number_text) <= 26:
            self.number_error = "Trukšāns skatās uz tevi. \"No 1 līdz 26.\""
            return
        n = int(self.number_text)
        topic, difficulty = self.backend.choose_exam_number(n)
        self.result_text = (f"Tu saki \"{n}\". Trukšāns kaut ko ieklikšķina...\n\n"
                            f"Tava tēma: {topic}  (grūtība {'★' * difficulty})")
        self.result_changes = {}
        self.next_after_result = self.event["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Sākt atbildēt", "next")]

    # minigame: klikšķini uz aplīšiem
    def start_minigame(self):
        self.circle_life = self.backend.get_circle_life()
        self.circles_total = 10
        self.circles_done = 0
        self.hits = 0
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
        result = self.backend.finish_exam(self.hits, self.circles_total)
        self.show_exam_result(result)

    def show_exam_result(self, result):
        bonus_txt = "\n(+1 punkts, jo draugs tev palīdzēja sagatavoties)" if result["bonus"] else ""

        self.result_text = (
            f"Pareizas atbildes: {result['hits']}/{result['total']}{bonus_txt}\n"
            f"Atzīme: {result['grade']}\n\n{result['message']}"
        )

        self.result_changes = result["changes"]
        self.next_after_result = self.event["next_id"]
        self.scene = "result"
        self.buttons = [
            Button((WIDTH - 320, HEIGHT - 90, 260, 55),
                "Tālāk  →", "next")
        ]

    # -------------------- Matemātikas tests -----------------------
    # Jautājumi, pareizās atbildes un vērtēšana ir backend.py — šeit tikai ekrāns un pogas.

    def start_math_test(self):
        self.backend.start_math_test()      # izvēlas 5 jautājumus (vai turpina saglabāto testu)
        self.math_feedback = ""
        if self.backend.state["math_test"]["completed"]:
            self.show_math_result()         # tests jau izpildīts (piem. ielādēta saglabāta spēle)
        else:
            self.build_math_buttons()

    def build_math_buttons(self):
        """4 atbilžu pogas 2x2 režģī labā paneļa apakšā."""
        question = self.backend.get_math_question()
        if question is None:
            self.buttons = []
            return
        self.math_question = question
        self.buttons = []
        button_height, gap = 46, 10
        width = (RIGHT_PANEL.width - 40 - gap) // 2
        start_y = RIGHT_PANEL.bottom - 15 - 2 * button_height - gap
        for i, option in enumerate(question["options"]):
            x = RIGHT_PANEL.x + 20 + (i % 2) * (width + gap)
            y = start_y + (i // 2) * (button_height + gap)
            self.buttons.append(Button((x, y, width, button_height), option, i))

    def answer_math(self, index):
        is_correct = self.backend.answer_math_question(index)
        self.math_feedback = "Pareizi!" if is_correct else "Nepareizi."
        if self.backend.state["math_test"]["completed"]:
            self.show_math_result()
        else:
            self.build_math_buttons()

    def show_math_result(self):
        test = self.backend.state["math_test"]
        if test["passed"]:
            message = "Pasniedzējs pamāj: \"Labi, pamati ir.\""
        else:
            message = ("Ne pārāk labi... Tev būs jāapmeklē papildu matemātikas nodarbības.")
        self.result_text = (f"Pareizas atbildes: {test['correct_answers']}/{MATH_QUESTION_COUNT}\n"
                            f"Punkti: {test['score']}  —  Atzīme: {test['grade']}\n\n{message}")
        self.result_changes = {}
        self.next_after_result = self.event["next_id"]
        self.scene = "result"
        self.buttons = [Button((WIDTH - 320, HEIGHT - 90, 260, 55), "Tālāk  →", "next")]

    def draw_math_test(self):
        """Jautājuma logs virs atbilžu pogām (līdzīgi kā draw_event_dialog)."""
        button_top = min(b.rect.top for b in self.buttons)
        box = pygame.Rect(RIGHT_PANEL.x + 40, button_top - 175, RIGHT_PANEL.width - 80, 160)
        draw_panel(self.screen, box, COLORS["dialog"])

        number = self.backend.state["math_test"]["current_question"] + 1
        title = self.f_mid.render(f"{self.event['title']}  —  {number}/{MATH_QUESTION_COUNT}",
                                  True, COLORS["text"])
        self.screen.blit(title, (box.x + 20, box.y + 15))

        if self.math_feedback:
            color = COLORS["success"] if self.math_feedback == "Pareizi!" else COLORS["danger"]
            fb = self.f_small.render(f"Iepriekšējā atbilde: {self.math_feedback}", True, color)
            self.screen.blit(fb, (box.right - fb.get_width() - 20, box.y + 20))

        y = box.y + 65
        for line in wrap_text(self.math_question["question"], font(28, True), box.width - 40):
            self.screen.blit(font(28, True).render(line, True, COLORS["accent_light"]), (box.x + 20, y))
            y += 36

    # -------------------- Tēla izveidošana -----------------------
    def open_creator(self):
        self.scene = "create"
        self.buttons = []
        y = 242
        for key in character.OPTIONS:
            self.buttons.append(Button((1065, y, 44, 42), "<", (key, -1)))
            self.buttons.append(Button((1140, y, 44, 42), ">", (key, 1)))
            y += 60
        self.buttons.append(Button((690, 584, 360, 58), "Sākt spēli", "start"))

    # Galvenais cikls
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
            self.backend.save()
        pygame.quit()

    # Lietotāja darbību apstrāde
    def handle(self, e):
        if self.scene == "menu":
            for b in self.menu_buttons():
                if b.clicked(e):
                    if b.value == "new":
                        self.backend.delete_save()
                        self.new_state()
                        self.open_creator()
                    elif b.value == "continue":
                        self.backend.load_game()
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
                        if not isinstance(b.value, tuple) or len(b.value) != 2:
                            raise ValueError("Tēla izveides pogai ir nederīga vērtība.")
                        key, step = b.value
                        self.state["look"][key] = (self.state["look"][key] + step) % len(character.OPTIONS[key])
                        self.char_surface = character.build_character(self.state["look"])
            return

        if self.scene == "locations":
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for (location_id, _, _), (x, y) in zip(
                    LOCATION_CARDS,
                    LOCATION_CARD_POSITIONS
                ):
                    card = pygame.Rect(x, y, *LOCATION_CARD_SIZE)
                    if card.collidepoint(e.pos):
                        story_id = self.available_location_story(location_id)
                        if story_id:
                            self.state["location_hub_event_id"] = self.event["id"]
                            self.goto(story_id)
                        return

            for button in self.buttons:
                if button.clicked(e) and button.value == "finish_locations":
                    next_event_id = self.event["next_id"]
                    self.state["location_hub_event_id"] = None
                    self.goto(next_event_id)
                    return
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
                elif self.scene == "location_story":
                    self.choose(b.value)
                elif self.scene == "math_test":
                    self.answer_math(b.value)
                elif self.scene == "result":
                    over = self.backend.check_game_over()

                    if over:
                        self.show_game_over(over)
                    else:
                        self.goto(self.next_after_result)
                elif b.value == "restart":
                    self.backend.delete_save()
                    self.new_state()
                    self.open_creator()
                break

    # ---------- zīmēšana
    
    def draw_game_layout(self):
        draw_panel(
            self.screen,
            LEFT_PANEL,
            color=COLORS["left_panel"]
        )

        draw_panel(
            self.screen,
            RIGHT_PANEL,
            color=COLORS["panel"]
        )
        
    def draw_left_header(self):
        # Kartītes novietojums
        rect = pygame.Rect(
            LEFT_PANEL.x + 15,
            LEFT_PANEL.y + 15,
            LEFT_PANEL.width - 30,
            95
        )

        # Kartītes fons
        draw_panel(
            self.screen,
            rect,
            color=COLORS["left_panel_card"],
            radius=14
        )

        # Virsraksts
        label = font(14, True).render(
            "TAVA DIENA",
            True,
            COLORS["left_text_muted"]
        )

        self.screen.blit(label, (rect.x + 15, rect.y + 10))

        # Datums
        date = pretty_date(self.event["date"])

        date_text = font(19, True).render(
            date,
            True,
            COLORS["left_text"]
        )

        self.screen.blit(
            date_text,
            (rect.x + 15, rect.y + 32)
        )

        # Atrašanās vieta
        location = LOCATIONS.get(
            self.event["location"],
            self.event["location"]
        )

        location_text = font(16).render(
            location,
            True,
            COLORS["left_text_muted"]
        )

        self.screen.blit(
            location_text,
            (rect.x + 15, rect.y + 62)
        )
    
    def menu_buttons(self):
        btns = [Button((WIDTH // 2 - 180, 378, 360, 62), "Jauna spēle", "new", 26)]
        if self.backend.has_save():
            btns.append(Button((WIDTH // 2 - 180, 456, 360, 62), "Turpināt", "continue", 26))
        return btns

    def background(self, location):
        if not isinstance(location, str):
            raise ValueError("Notikumam nav norādīta derīga atrašanās vieta.")
        if location not in self.bg_cache:
            self.bg_cache[location] = character.load_background(
                location, (WIDTH, HEIGHT), LOCATIONS.get(location, location))
        return self.bg_cache[location]

    def draw_stats(self):
        rect = pygame.Rect(
            LEFT_PANEL.x + 20,
            LEFT_PANEL.y + 390,
            LEFT_PANEL.width - 40,
            40 + 30 * len(database.ATTRIBUTES)
        )
        draw_panel(self.screen, rect, COLORS["left_panel_card"])
        self.screen.blit(self.f_small.render(self.state["name"], True, COLORS["left_text"]), (rect.x + 15, rect.y + 10))
        y = rect.y + 42
        for a in database.ATTRIBUTES:
            v = self.state["stats"][a]
            self.screen.blit(font(16).render(database.ATTR_LABELS[a], True, COLORS["left_text"]), (rect.x + 15, y))
            bar = pygame.Rect(rect.x + 130, y + 3, 130, 14)
            pygame.draw.rect(self.screen, COLORS["bar_background"], bar, border_radius=7)
            fill = bar.copy()
            fill.width = int(bar.width * v / MAX_VALUE)
            col = COLORS[STAT_COLORS[a]]
            pygame.draw.rect(self.screen, col, fill, border_radius=7)
            y += 30

    def draw_text_box(self, title, text, height=None):
        box = pygame.Rect(
            RIGHT_PANEL.x + 20,
            RIGHT_PANEL.y + 70,
            RIGHT_PANEL.width - 40,
            height or 300
        )

        draw_panel(self.screen, box)

        self.screen.blit(
            self.f_big.render(title, True, COLORS["text"]),
            (box.x + 20, box.y + 15)
        )

        y = box.y + 75

        for line in wrap_text(text, self.f_mid, box.width - 40):
            self.screen.blit(
                self.f_mid.render(line, True, COLORS["text"]),
                (box.x + 20, y)
            )
            y += 32
                    
    
    def draw_event_dialog(self):
        button_top = min(
            button.rect.top for button in self.buttons
        ) if self.buttons else RIGHT_PANEL.bottom - 15

        text_lines = wrap_text(
            self.event["text"],
            self.f_small,
            RIGHT_PANEL.width - 120
        )
        box_height = 70 + 25 * len(text_lines)
        box_bottom = button_top - 45
        box = pygame.Rect(
            RIGHT_PANEL.x + 40,
            0,
            RIGHT_PANEL.width - 80,
            box_height
        )
        box.bottom = box_bottom

        draw_panel(self.screen, box, COLORS["dialog"])

        title = self.f_mid.render(self.event["title"], True, COLORS["text"])
        self.screen.blit(title, (box.x + 20, box.y + 15))

        y = box.y + 55

        for line in text_lines:
            self.screen.blit(
                self.f_small.render(line, True, COLORS["text"]),
                (box.x + 20, y)
            )
            y += 25
    
    
    def draw_result_screen(self):
        # Saglabājam pašreizējo spēles ekrānu
        background = self.screen.copy()

        # Izveidojam maigu blur efektu
        small = pygame.transform.smoothscale(
            background,
            (WIDTH // 8, HEIGHT // 8)
        )

        blurred = pygame.transform.smoothscale(
            small,
            (WIDTH, HEIGHT)
        )

        self.screen.blit(blurred, (0, 0))

        # Pievienojam vieglu aptumšojumu
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((26, 31, 24, 90))
        self.screen.blit(overlay, (0, 0))

        # Mazāks panelis, novietots ekrāna centrā
        box = pygame.Rect(0, 0, 720, 440)
        box.center = (
            RIGHT_PANEL.centerx,
            RIGHT_PANEL.centery
        )

        # Galvenais panelis
        draw_panel(
            self.screen,
            box,
            color=COLORS["dialog"],
            radius=24
        )

        # Notikuma nosaukums
        title_font = font(27, True)
        title_lines = wrap_text(
            self.event["title"],
            title_font,
            box.width - 140
        )

        title_y = box.y + 35

        for line in title_lines[:2]:
            title = title_font.render(
                line,
                True,
                COLORS["text"]
            )
            self.screen.blit(
                title,
                (box.x + 32, title_y)
            )
            title_y += 34

        # Informācijas ikona augšējā labajā stūrī
        info_center = (box.right - 45, box.y + 48)

        pygame.draw.circle(
            self.screen,
            (218, 215, 193),
            info_center,
            17
        )

        info_font = font(20, True)
        info_text = info_font.render(
            "i",
            True,
            COLORS["accent"]
        )

        self.screen.blit(
            info_text,
            (
                info_center[0] - info_text.get_width() // 2,
                info_center[1] - info_text.get_height() // 2 - 1
            )
        )

        # Atdalošā līnija
        line_y = max(box.y + 125, title_y + 8)

        pygame.draw.line(
            self.screen,
            (190, 183, 157),
            (box.x + 32, line_y),
            (box.right - 32, line_y),
            2
        )

        # Notikuma apraksts
        text_font = font(20)
        text_y = line_y + 25

        lines = wrap_text(
            self.result_text,
            text_font,
            box.width - 64
        )

        for line in lines[:5]:
            if line == "":
                text_y += 12
                continue

            rendered = text_font.render(
                line,
                True,
                COLORS["text"]
            )

            self.screen.blit(
                rendered,
                (box.x + 32, text_y)
            )

            text_y += 29

        # Statistikas izmaiņas
        changes = [
            (database.ATTR_LABELS[a], v)
            for a, v in self.result_changes.items()
            if v
        ]

        if changes:
            section_y = box.bottom - 115

            section_label = font(13, True).render(
                "TAVI RĀDĪTĀJI",
                True,
                COLORS["text_muted"]
            )

            self.screen.blit(
                section_label,
                (box.x + 32, section_y)
            )

            card_gap = 12
            columns = min(3, len(changes))
            card_width = (
                box.width - 64 - card_gap * (columns - 1)
            ) // columns
            card_height = 58

            for i, (name, value) in enumerate(changes):
                col = i % columns
                row = i // columns

                card_x = box.x + 32 + col * (card_width + card_gap)
                card_y = section_y + 25 + row * (card_height + 8)

                card = pygame.Rect(
                    card_x,
                    card_y,
                    card_width,
                    card_height
                )

                if value > 0:
                    card_color = (211, 224, 190, 255)
                    card_border = (145, 153, 119)
                    value_color = (65, 99, 49)
                else:
                    card_color = (239, 203, 188, 255)
                    card_border = (181, 130, 109)
                    value_color = (143, 68, 51)

                draw_panel(
                    self.screen,
                    card,
                    color=card_color,
                    radius=12
                )
                pygame.draw.rect(
                    self.screen,
                    card_border,
                    card,
                    1,
                    border_radius=12
                )

                name_text = font(15, True).render(
                    name,
                    True,
                    COLORS["text"]
                )

                self.screen.blit(
                    name_text,
                    (card.x + 12, card.y + 8)
                )

                change_text = font(20, True).render(
                    f"{value:+d}",
                    True,
                    value_color
                )

                self.screen.blit(
                    change_text,
                    (card.x + 12, card.y + 30)
                )

        else:
            info = font(16).render(
                "Šī izvēle nemainīja tavus statistikas rādītājus.",
                True,
                COLORS["text_muted"]
            )

            self.screen.blit(
                info,
                (box.x + 32, box.bottom - 55)
            )
            
        # Centrējam "Tālāk" pogu zem rezultāta paneļa
        self.buttons[0].rect.center = (
            box.centerx,
            box.bottom + 45
        )

    
    def draw_location_image(self):
        button_top = min(
            button.rect.top for button in self.buttons
        ) if self.buttons else RIGHT_PANEL.bottom - 15

        rect = pygame.Rect(
            RIGHT_PANEL.x + 20,
            RIGHT_PANEL.y + 20,
            RIGHT_PANEL.width - 40,
            button_top - RIGHT_PANEL.y - 30
        )

        location = self.event["location"]
        image = self.location_images.get(location)

        if image:
            image = pygame.transform.smoothscale(
                image,
                (rect.width, rect.height)
            )
            self.screen.blit(rounded_image(image, 14), rect.topleft)

        else:
            pygame.draw.rect(
                self.screen,
                COLORS["panel_light"],
                rect,
                border_radius=14
            )

        pygame.draw.rect(
            self.screen,
            COLORS["text"],
            rect,
            2,
            border_radius=14
        )

    def draw_location_screen(self):
        self.screen.blit(self.menu_background, self.menu_background_rect)
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 25, 22, 125))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Rect(45, 35, WIDTH - 90, HEIGHT - 70)
        draw_panel(self.screen, panel, color=(31, 42, 34, 235), radius=28)
        pygame.draw.rect(
            self.screen,
            COLORS["accent"],
            panel,
            2,
            border_radius=28
        )

        title = font(34, True).render(
            "Brīvais laiks",
            True,
            (246, 240, 228)
        )
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 79)))
        subtitle = self.f_small.render(
            "Izvēlies, kur pavadīt brīvo laiku",
            True,
            (218, 215, 193)
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 120)))

        card_width, card_height = LOCATION_CARD_SIZE
        for (location_id, label, _), (x, y) in zip(
            LOCATION_CARDS,
            LOCATION_CARD_POSITIONS
        ):
            available = self.available_location_story(location_id) is not None
            card = pygame.Rect(x, y, card_width, card_height)
            hovered = available and card.collidepoint(pygame.mouse.get_pos())
            draw_panel(
                self.screen,
                card,
                color=(
                    COLORS["left_panel_card"]
                    if available else (185, 183, 170, 255)
                ),
                radius=16
            )
            image = (
                self.location_card_hover_images[location_id]
                if hovered else self.location_card_images[location_id]
            )
            self.screen.blit(
                image,
                (x + 1, y + 1) if hovered else (x + 5, y + 5)
            )
            if not available:
                disabled_overlay = pygame.Surface((350, 142), pygame.SRCALPHA)
                disabled_overlay.fill((70, 75, 67, 150))
                self.screen.blit(disabled_overlay, (x + 5, y + 5))
            pygame.draw.rect(
                self.screen,
                (
                    COLORS["accent_light"]
                    if hovered else
                    COLORS["accent"]
                    if available else (123, 124, 111)
                ),
                card,
                3 if hovered else 2,
                border_radius=16
            )
            label_area = pygame.Rect(x + 8, y + 151, card_width - 16, 40)
            if hovered:
                draw_panel(
                    self.screen,
                    label_area,
                    color=(255, 242, 215, 255),
                    radius=8
                )
            rendered_label = font(20 if hovered else 19, True).render(
                label,
                True,
                (
                    COLORS["button_border"]
                    if hovered else
                    COLORS["left_text"]
                    if available else (106, 104, 94)
                )
            )
            self.screen.blit(
                rendered_label,
                rendered_label.get_rect(center=label_area.center)
            )

        for button in self.buttons:
            button.draw(self.screen)


    def set_cursor(self, cursor):
        if self.cursor_shape != cursor:
            pygame.mouse.set_cursor(cursor)
            self.cursor_shape = cursor

    def update_cursor(self, buttons):
        mouse_pos = pygame.mouse.get_pos()
        cursor = pygame.SYSTEM_CURSOR_ARROW

        if any(button.rect.collidepoint(mouse_pos) for button in buttons):
            cursor = pygame.SYSTEM_CURSOR_HAND
        elif self.scene == "locations":
            for (location_id, _, _), (x, y) in zip(
                LOCATION_CARDS,
                LOCATION_CARD_POSITIONS
            ):
                card = pygame.Rect(x, y, *LOCATION_CARD_SIZE)
                if (
                    self.available_location_story(location_id) is not None
                    and card.collidepoint(mouse_pos)
                ):
                    cursor = pygame.SYSTEM_CURSOR_HAND
                    break

        self.set_cursor(cursor)


    def draw_character(self):
        # Maksimālais tēla izmērs
        max_width = LEFT_PANEL.width - 40
        max_height = 255

        # Pašreizējais attēla izmērs
        original_width, original_height = self.char_surface.get_size()

        # Aprēķina, cik daudz attēlu nepieciešams samazināt
        scale = min(
            max_width / original_width,
            max_height / original_height,
            1
        )

        new_size = (
            int(original_width * scale),
            int(original_height * scale)
        )

        # Samazina attēlu tikai tad, kad character mainās
        if not hasattr(self, "_scaled_char_source") or self._scaled_char_source is not self.char_surface:
            self._scaled_char_surface = pygame.transform.smoothscale(
                self.char_surface, new_size
            )
            self._scaled_char_source = self.char_surface

        # Centrē tēlu kreisajā panelī
        char = self._scaled_char_surface

        bob = math.sin(pygame.time.get_ticks() / 400) * 4

        x = LEFT_PANEL.centerx - char.get_width() // 2
        y = LEFT_PANEL.y + 125

        self.screen.blit(char, (x, y))

    def draw(self):
        buttons = self.menu_buttons() if self.scene == "menu" else self.buttons
        self.update_cursor(buttons)

        if self.scene == "menu":
            self.screen.blit(self.menu_background, self.menu_background_rect)
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((20, 25, 22, 95))
            self.screen.blit(overlay, (0, 0))

            panel = pygame.Rect(110, 105, WIDTH - 220, 520)
            draw_panel(
                self.screen,
                panel,
                color=(31, 42, 34, 205),
                radius=28
            )
            pygame.draw.rect(
                self.screen,
                COLORS["accent"],
                panel,
                2,
                border_radius=28
            )

            title = font(46, True).render(
                "Latvijas universitātes studenta dzīve",
                True,
                (246, 240, 228)
            )
            self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 220)))

            subtitle = font(30, True).render(
                "1. kurss",
                True,
                COLORS["accent_light"]
            )
            self.screen.blit(
                subtitle,
                subtitle.get_rect(center=(WIDTH // 2, 286))
            )
            pygame.draw.line(
                self.screen,
                COLORS["accent"],
                (WIDTH // 2 - 70, 324),
                (WIDTH // 2 + 70, 324),
                3
            )

            for b in buttons:
                b.draw(self.screen)
            return

        if self.scene == "create":
            self.screen.blit(self.menu_background, self.menu_background_rect)
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((20, 25, 22, 125))
            self.screen.blit(overlay, (0, 0))

            preview_panel = pygame.Rect(70, 50, 420, 620)
            options_panel = pygame.Rect(515, 50, 710, 620)
            draw_panel(
                self.screen,
                preview_panel,
                color=(232, 225, 209, 245),
                radius=26
            )
            draw_panel(
                self.screen,
                options_panel,
                color=(31, 42, 34, 235),
                radius=26
            )
            for panel in (preview_panel, options_panel):
                pygame.draw.rect(
                    self.screen,
                    COLORS["accent"],
                    panel,
                    2,
                    border_radius=26
                )

            preview_label = font(15, True).render(
                "TAVS TĒLS",
                True,
                COLORS["text_muted"]
            )
            self.screen.blit(
                preview_label,
                preview_label.get_rect(center=(preview_panel.centerx, 88))
            )
            pygame.draw.circle(
                self.screen,
                COLORS["panel_light"],
                (preview_panel.centerx, 378),
                178
            )
            pygame.draw.circle(
                self.screen,
                COLORS["accent"],
                (preview_panel.centerx, 378),
                178,
                2
            )
            char_scale = min(
                1.15,
                520 / self.char_surface.get_height(),
                340 / self.char_surface.get_width()
            )
            char_size = (
                int(self.char_surface.get_width() * char_scale),
                int(self.char_surface.get_height() * char_scale)
            )
            preview_character = pygame.transform.smoothscale(
                self.char_surface,
                char_size
            )
            self.screen.blit(
                preview_character,
                preview_character.get_rect(
                    center=(preview_panel.centerx, 378)
                )
            )

            self.screen.blit(
                font(36, True).render(
                    "Izveido savu tēlu",
                    True,
                    (246, 240, 228)
                ),
                (560, 75)
            )

            name_label = font(14, True).render(
                "TAVS VĀRDS",
                True,
                COLORS["accent_light"]
            )
            self.screen.blit(name_label, (570, 158))
            name_box = pygame.Rect(550, 178, 640, 52)
            draw_panel(
                self.screen,
                name_box,
                color=COLORS["left_panel_card"],
                radius=12
            )
            name = self.state["name"] + ("|" if pygame.time.get_ticks() // 500 % 2 else "")
            self.screen.blit(
                font(22).render(name, True, COLORS["left_text"]),
                (name_box.x + 20, name_box.y + 12)
            )

            y = 242
            for key in character.OPTIONS:
                row = pygame.Rect(550, y - 5, 640, 52)
                draw_panel(
                    self.screen,
                    row,
                    color=COLORS["left_panel_card"],
                    radius=12
                )
                label = (
                    f"{character.OPTION_LABELS[key]}  "
                    f"{self.state['look'][key] + 1}/{len(character.OPTIONS[key])}"
                )
                self.screen.blit(
                    font(19, True).render(label, True, COLORS["left_text"]),
                    (row.x + 20, row.y + 13)
                )
                y += 60

            self.screen.blit(
                font(14).render(
                    "Izmanto bultiņas, lai mainītu katru izvēli",
                    True,
                    (218, 215, 193)
                ),
                (562, 548)
            )
            for b in self.buttons:
                b.draw(self.screen)
            return

        if self.scene == "locations":
            self.draw_location_screen()
            return

        self.screen.fill(COLORS["background"])

        self.draw_game_layout()

        self.draw_left_header()
        self.draw_character()
        self.draw_stats()

        if self.scene in ("event", "location_story"):
            self.draw_location_image()
            self.draw_event_dialog()
        elif self.scene == "math_test":
            self.draw_location_image()
            self.draw_math_test()
        elif self.scene == "result":
            self.draw_result_screen()
        elif self.scene == "number":
            self.draw_text_box(self.event["title"], self.event["text"], 400)
            box = pygame.Rect(WIDTH // 2 - 80, 490, 160, 70)
            pygame.draw.rect(self.screen, COLORS["card"], box, border_radius=12)
            pygame.draw.rect(self.screen, COLORS["border"], box, 2, border_radius=12)

            s = self.f_big.render(self.number_text, True, COLORS["text"])
            self.screen.blit(s, s.get_rect(center=box.center))
            if self.number_error:
                s = self.f_small.render(
                self.number_error,
                True,
                COLORS["danger"]
            )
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
            pygame.draw.circle(
                self.screen,
                COLORS["accent_light"],
                (c["x"], c["y"]),
                c["r"] + 8 + pulse,
                2
            )

            pygame.draw.circle(
                self.screen,
                COLORS["accent"],
                (c["x"], c["y"]),
                max(r, 4)
            )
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

    def show_game_over(self, message):
        self.scene = "gameover"
        self.gameover_text = message

        self.buttons = [
            Button(
                (WIDTH // 2 - 150, HEIGHT - 100, 300, 55),
                "Sākt no jauna",
                "restart"
            )
        ]

        self.backend.delete_save()

if __name__ == "__main__":
    Game().run()
