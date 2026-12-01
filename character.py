"""
character.py — Pillow (PIL) attēlu apstrāde: tēls no slāņiem + fona bildes.

Gacha Life stils: tēls = vairāki caurspīdīgi PNG slāņi viens virs otra
(ķermenis -> bikses -> krekls -> mati). Pillow tos salīmē kopā un iekrāso.

Ja assets/ mapē ir tavas bildes, tiek izmantotas tās.
Ja nav — Pillow pats uzzīmē vienkāršu placeholder tēlu.
"""
import os
from PIL import Image, ImageDraw, ImageOps
import pygame

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
CHAR_SIZE = (260, 460)

# Izvēles, ko spēlētājs var pārslēgt raksturu veidošanas ekrānā
OPTIONS = {
    "skin":  [(255, 224, 189), (241, 194, 125), (198, 134, 66), (141, 85, 36)],
    "hair":  [(40, 30, 20), (120, 70, 30), (230, 200, 120), (200, 60, 60), (90, 60, 160)],
    "shirt": [(60, 110, 200), (200, 60, 80), (40, 160, 90), (240, 240, 240), (30, 30, 30)],
    "pants": [(40, 50, 80), (30, 30, 30), (140, 120, 90), (90, 90, 95)],
    "hair_style": ["short", "long"],
}
OPTION_LABELS = {"skin": "Āda", "hair": "Mati", "shirt": "Krekls",
                 "pants": "Bikses", "hair_style": "Frizūra"}


def _tint(img, color):
    """Iekrāso pelēku PNG slāni izvēlētajā krāsā (saglabā caurspīdīgumu)."""
    gray = ImageOps.grayscale(img)
    colored = ImageOps.colorize(gray, black=(0, 0, 0), white=color).convert("RGBA")
    colored.putalpha(img.getchannel("A"))
    return colored


def _load_layer(name, color):
    """Mēģina ielādēt assets/character/<name>.png, citādi uzzīmē placeholder."""
    path = os.path.join(ASSETS, "character", f"{name}.png")
    if os.path.exists(path):
        img = Image.open(path).convert("RGBA").resize(CHAR_SIZE)
        return _tint(img, color)

    img = Image.new("RGBA", CHAR_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = CHAR_SIZE[0]
    cx = w // 2
    if name == "body":
        d.ellipse([cx - 55, 20, cx + 55, 140], fill=color)            # galva
        d.rectangle([cx - 15, 135, cx + 15, 160], fill=color)         # kakls
        d.rounded_rectangle([cx - 60, 155, cx + 60, 300], 25, fill=color)  # torss
        d.rounded_rectangle([cx - 90, 165, cx - 60, 290], 12, fill=color)  # rokas
        d.rounded_rectangle([cx + 60, 165, cx + 90, 290], 12, fill=color)
        d.rectangle([cx - 50, 290, cx - 10, 440], fill=color)         # kājas
        d.rectangle([cx + 10, 290, cx + 50, 440], fill=color)
        d.ellipse([cx - 30, 70, cx - 14, 88], fill=(30, 30, 30))      # acis
        d.ellipse([cx + 14, 70, cx + 30, 88], fill=(30, 30, 30))
        d.arc([cx - 20, 90, cx + 20, 115], 20, 160, fill=(120, 40, 40), width=3)
    elif name == "pants":
        d.rectangle([cx - 55, 280, cx + 55, 310], fill=color)
        d.rectangle([cx - 54, 300, cx - 8, 430], fill=color)
        d.rectangle([cx + 8, 300, cx + 54, 430], fill=color)
        d.rectangle([cx - 56, 430, cx - 6, 450], fill=(25, 25, 25))   # kurpes
        d.rectangle([cx + 6, 430, cx + 56, 450], fill=(25, 25, 25))
    elif name == "shirt":
        d.rounded_rectangle([cx - 64, 150, cx + 64, 300], 25, fill=color)
        d.rounded_rectangle([cx - 94, 160, cx - 58, 230], 12, fill=color)
        d.rounded_rectangle([cx + 58, 160, cx + 94, 230], 12, fill=color)
    elif name == "hair_short":
        d.chord([cx - 60, 10, cx + 60, 110], 180, 360, fill=color)
        d.rectangle([cx - 60, 55, cx - 45, 90], fill=color)
        d.rectangle([cx + 45, 55, cx + 60, 90], fill=color)
    elif name == "hair_long":
        d.chord([cx - 62, 8, cx + 62, 110], 180, 360, fill=color)
        d.rounded_rectangle([cx - 66, 55, cx - 42, 220], 10, fill=color)
        d.rounded_rectangle([cx + 42, 55, cx + 66, 220], 10, fill=color)
    return img


def build_character(look: dict) -> pygame.Surface:
    """look = {"skin": 0, "hair": 2, ...} (indeksi OPTIONS sarakstos)."""
    def c(key):
        return OPTIONS[key][look.get(key, 0) % len(OPTIONS[key])]

    style = OPTIONS["hair_style"][look.get("hair_style", 0) % 2]
    canvas = Image.new("RGBA", CHAR_SIZE, (0, 0, 0, 0))
    for layer, color in [("body", c("skin")), ("pants", c("pants")),
                         ("shirt", c("shirt")), (f"hair_{style}", c("hair"))]:
        canvas = Image.alpha_composite(canvas, _load_layer(layer, color))
    return pil_to_surface(canvas)


def load_background(location: str, size, label: str) -> pygame.Surface:
    """assets/backgrounds/<location>.png (vai .jpg). Ja nav — gradienta placeholder."""
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(ASSETS, "backgrounds", location + ext)
        if os.path.exists(path):
            img = Image.open(path).convert("RGB")
            img = ImageOps.fit(img, size)          # apgriež un pielāgo izmēru
            return pil_to_surface(img.convert("RGBA"))

    # Placeholder: gradients, krāsa atkarīga no lokācijas nosaukuma
    seed = sum(ord(ch) for ch in location)
    top = (40 + seed % 80, 50 + seed * 3 % 90, 90 + seed * 7 % 120)
    bottom = (15, 15, 30)
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(size[1]):
        t = y / size[1]
        d.line([(0, y), (size[0], y)],
               fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    # vienkāršas "grīdas" līnijas, lai fons nav tukšs
    for i in range(0, size[0], 80):
        d.line([(size[0] // 2, size[1] // 2), (i, size[1])], fill=(70, 80, 100))
    return pil_to_surface(img.convert("RGBA"))


def pil_to_surface(img: Image.Image) -> pygame.Surface:
    """Pillow Image -> pygame Surface."""
    return pygame.image.frombytes(img.tobytes(), img.size, "RGBA").convert_alpha()
