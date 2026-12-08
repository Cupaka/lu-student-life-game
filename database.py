"""
database.py — visi spēles notikumi (events) un izvēles glabājas SQLite datubāzē.

Kāpēc SQLite? Lai notikumus var pievienot, NEMAINOT Python kodu —
vienkārši ieliec jaunu rindu tabulā (piem. ar "DB Browser for SQLite").
"""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "events.db")

# Palielini šo skaitli katru reizi, kad maini notikumus seed() funkcijā.
# Tad visiem komandas biedriem events.db pārbūvēsies automātiski pie spēles palaišanas.
SEED_VERSION = 2

# Atribūti no dizaina dokumenta
ATTRIBUTES = [
    "nauda", "dziviba", "energija", "estgriba",
    "motivacija", "labsajuta", "zinasanas", "sekmes",
]
ATTR_LABELS = {
    "nauda": "Naudas maks", "dziviba": "Dzīvība", "energija": "Enerģija",
    "estgriba": "Ēstgriba", "motivacija": "Motivācija", "labsajuta": "Labsajūta",
    "zinasanas": "Zināšanas", "sekmes": "Sekmes",
}


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row      # ļauj rakstīt row["text"] nevis row[2]
    return conn


def create_tables(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS events (
        id            TEXT PRIMARY KEY,   -- piem. 'day1_seat'
        date          TEXT NOT NULL,      -- spēles datums 'YYYY-MM-DD'
        location      TEXT NOT NULL,      -- fona bilde (skat. LOCATIONS main.py)
        title         TEXT,
        text          TEXT NOT NULL,
        type          TEXT DEFAULT 'choice',  -- choice | number | minigame | math_test | end
        next_id       TEXT,               -- kur iet tālāk (ja izvēlei nav sava next_id)
        require_flag  TEXT                -- notikums rādās TIKAI, ja šis flags ir uzlikts
    );
    CREATE TABLE IF NOT EXISTS choices (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id  TEXT NOT NULL REFERENCES events(id),
        text      TEXT NOT NULL,
        effects   TEXT DEFAULT '{}',      -- JSON: {"dziviba": -2, "labsajuta": 1}
        result    TEXT,                   -- reakcija pēc izvēles
        next_id   TEXT,
        set_flag  TEXT                    -- piem. 'kojas', 'draugs'
    );
    """)


def add_event(conn, id, date, location, title, text, type="choice",
              next_id=None, require_flag=None, choices=()):
    conn.execute(
        "INSERT OR REPLACE INTO events VALUES (?,?,?,?,?,?,?,?)",
        (id, date, location, title, text, type, next_id, require_flag),
    )
    conn.execute("DELETE FROM choices WHERE event_id = ?", (id,))
    for ch in choices:
        conn.execute(
            "INSERT INTO choices (event_id, text, effects, result, next_id, set_flag) "
            "VALUES (?,?,?,?,?,?)",
            (id, ch["text"], json.dumps(ch.get("effects", {})), ch.get("result"),
             ch.get("next_id"), ch.get("set_flag")),
        )


def seed(conn):
    """Sižets no dokumenta. Noteikums: viena izvēle dod max +2 / min -2 katram atribūtam.
    'miegs' no dokumenta = mazāk enerģijas, 'stress' = mazāk labsajūtas."""

    add_event(conn, "contract", "2026-07-10", "majas", "Līguma parakstīšana",
        "Šodien jāparaksta līgums ar Latvijas Universitāti. Rokas nedaudz trīc — "
        "tas tiešām notiek! Lepnums, bailes un mazliet panika vienlaicīgi.\n\n"
        "Pie līguma tev pajautā: vai tev būs nepieciešamas kojas?",
        next_id="day1_seat", choices=[
            {"text": "Jā, man vajag kojas",
             "effects": {"nauda": -2, "motivacija": 1}, "set_flag": "kojas",
             "result": "Tu dabū vietu kojās. Maks kļūst vieglāks, bet būs tuvu skolai."},
            {"text": "Nē, dzīvošu mājās",
             "effects": {"nauda": 1, "energija": -1},
             "result": "Nauda paliek kabatā, bet katru rītu būs garš ceļš."},
        ])

    add_event(conn, "day1_seat", "2026-09-01", "lekciju_telpa", "1. diena",
        "Tu ienāc lielajā lekciju telpā. Visur svešas sejas. Kur tu sēdēsi?",
        next_id="day1_arija", choices=[
            {"text": "Pie krutajiem / vēsajiem cilvēkiem",
             "effects": {"labsajuta": -1, "motivacija": 1},
             "result": "Vēsie cilvēki uzmet tev šķību aci."},
            {"text": "Pie neveiksminiekiem",
             "effects": {"zinasanas": 1},
             "result": "Kāds tev uzsmaida, kāds nē."},
            {"text": "Pie mākslinieciskajiem cilvēkiem",
             "effects": {"labsajuta": 1},
             "result": "Viņi tev uztaisa mazu smaidu."},
            {"text": "Pie normāla izskata cilvēkiem",
             "effects": {},
             "result": "Neviens neko nedara. Neitrāli."},
        ])

    add_event(conn, "day1_arija", "2026-09-01", "lekciju_telpa", "Ārija",
        "Ārija paziņo: \"Te ir Latvijas Universitāte, te vairs nav nekādu jociņu!\"\n\n"
        "Tu sabīsties un sāc apšaubīt savu izvēli mācīties tālāk...",
        next_id="day1_break", choices=[
            {"text": "Norīt kamolu kaklā", "effects": {"motivacija": -1, "labsajuta": -1},
             "result": "Nu labi. Gan jau izdzīvosi."},
        ])

    add_event(conn, "day1_break", "2026-09-01", "raina", "Starpbrīdis",
        "Jums iedod starpbrīdi. Ko tu darīsi?",
        next_id="day1_greet", choices=[
            {"text": "Iesi ārā uzpīpēt", "effects": {"dziviba": -2, "labsajuta": 1},
             "result": "Uz brīdi palika vieglāk. Plaušām gan ne."},
            {"text": "Iesi paelpot svaigu gaisu", "effects": {"energija": 1, "dziviba": 1},
             "result": "Svaigs gaiss tevi pamodina."},
            {"text": "Paliksi sēžot", "effects": {"energija": -1, "estgriba": 1},
             "result": "Tu sāc snaust un sagribas ēst."},
        ])

    add_event(conn, "day1_greet", "2026-09-01", "raina", "Jauns cilvēks",
        "Pie tevis pienāk kāds cilvēks un sasveicinās.",
        next_id="sep_math_test", choices=[
            {"text": "Sasveicinies atpakaļ", "effects": {"labsajuta": 1},
             "set_flag": "draugs",
             "result": "Jūs samaināties kontaktiem. Tagad būs kam paprasīt, ja kaut ko nezini!"},
            {"text": "Noignorē", "effects": {"labsajuta": -1},
             "result": "Cilvēks aiziet. Visu pirmo kursu tev nebūs neviena, kam paprasīt palīdzību."},
        ])

    # Matemātikas ievadtests — jautājumi un vērtēšana ir backend.py (MATH_QUESTIONS).
    # Pēc testa backend uzliek flagu 'math_passed' vai 'math_failed'.
    add_event(conn, "sep_math_test", "2026-09-08", "lekciju_telpa", "Matemātikas ievadtests",
        "Pirmajā matemātikas lekcijā pasniedzējs izdala testu: \"Gribu redzēt, ko jūs atceraties "
        "no skolas.\" 5 jautājumi, katrs 2 punkti. Lai nokārtotu, vajag vismaz 7.",
        type="math_test", next_id="sep_math_classes")

    # Rādās TIKAI, ja tests netika nokārtots (backend.needs_math_classes())
    add_event(conn, "sep_math_classes", "2026-09-15", "lekciju_telpa", "Papildu matemātika",
        "Testa rezultāts nebija labs. Tev piedāvā papildu matemātikas nodarbības "
        "otrdienās plkst. 18:00.",
        next_id="oct_kojas", require_flag="math_failed", choices=[
            {"text": "Iet uz nodarbībām", "effects": {"zinasanas": 2, "energija": -1},
             "result": "Garas otrdienas, bet beidzot saproti logaritmus."},
            {"text": "Izlaist — gan jau pats tikšu galā", "effects": {"labsajuta": 1, "sekmes": -1},
             "result": "Brīvs vakars. Matemātika gan pati no sevis neiemācīsies."},
        ])

    # Šis notikums rādās TIKAI, ja paņēmi kojas (require_flag='kojas')
    add_event(conn, "oct_kojas", "2026-10-03", "kojas", "Kojas, piektdienas vakars",
        "Kaimiņi blakus istabā ballējas. Rīt ir kontroldarbs.",
        next_id="oct_jelgavas", require_flag="kojas", choices=[
            {"text": "Pievienoties ballītei", "effects": {"labsajuta": 2, "energija": -2, "zinasanas": -1},
             "result": "Jautri! Bet no rīta galva ir kā ķieģelis."},
            {"text": "Ielikt austiņas un mācīties", "effects": {"zinasanas": 2, "labsajuta": -1},
             "result": "Sarežģīti, bet kaut ko tomēr iemācījies."},
        ])

    add_event(conn, "oct_jelgavas", "2026-10-15", "jelgavas", "Jelgavas iela",
        "Tev ir 1,5 h brīvs starp lekcijām Jelgavas ielā.",
        next_id="exam_queue", choices=[
            {"text": "Uz 7. stāvu spēlēt ping pong", "effects": {"labsajuta": 2, "energija": -1},
             "result": "Tu uzvari 2 no 3 spēlēm!"},
            {"text": "Mācīties bibliotēkā", "effects": {"zinasanas": 2, "motivacija": -1},
             "result": "Produktīvi, kaut garlaicīgi."},
            {"text": "Iet paēst", "effects": {"estgriba": -2, "nauda": -1, "energija": 1},
             "result": "Pilns vēders, tukšāks maks."},
        ])

    add_event(conn, "exam_queue", "2027-01-15", "t_kabinets", "Sesija — Trukšāna eksāmens",
        "Tu stāvi pie Trukšāna klases. 3 cilvēki ir priekšā tev. Ko tu dari?",
        next_id="exam_number", choices=[
            {"text": "Pārlasi vielu", "effects": {"zinasanas": 1},
             "result": "Pēdējā brīža atkārtošana. Kaut kas palika galvā."},
            {"text": "Stāvi un pārdomā dzīvi", "effects": {"labsajuta": -2, "estgriba": 1},
             "result": "Eksistenciālā krīze rindā. Klasika."},
            {"text": "Uzsāc neveiklas sarunas ar apkārtējiem", "effects": {"labsajuta": 1},
             "result": "Neveikli, bet nomierina."},
        ])

    add_event(conn, "exam_number", "2027-01-15", "t_kabinets", "Biļete",
        "Beidzot pienāk tava kārta. Tu nevari nolasīt Trukšāna seju — viņš kaut ko "
        "klikšķina datorā. Tu apsēdies, un beidzot viņš paceļ acis.\n\n"
        "\"Izvēlies skaitli no 1 līdz 26.\"\n\nTu sastingsti. Ieraksti skaitli un spied ENTER:",
        type="number", next_id="exam_minigame")

    add_event(conn, "exam_minigame", "2027-01-15", "t_kabinets", "Mutiskais eksāmens",
        "Klikšķini uz aplīšiem, pirms tie pazūd! Katrs trāpījums = pareiza atbilde.",
        type="minigame", next_id="end")

    add_event(conn, "end", "2027-01-31", "raina", "Pirmā semestra beigas",
        "Pirmais semestris ir galā!", type="end")

    conn.commit()


def get_event(conn, event_id):
    ev = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if ev is None:
        return None
    choices = conn.execute(
        "SELECT * FROM choices WHERE event_id = ? ORDER BY id", (event_id,)
    ).fetchall()
    return dict(ev), [dict(c) | {"effects": json.loads(c["effects"] or "{}")} for c in choices]


def init_db(reset=False):
    """Izveido events.db. reset=True pārraksta notikumus ar noklusētajiem no seed()."""
    is_new = not os.path.exists(DB_PATH)
    conn = connect()
    create_tables(conn)
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if is_new or reset or version < SEED_VERSION:
        seed(conn)
        conn.execute(f"PRAGMA user_version = {SEED_VERSION}")
        conn.commit()
    return conn


if __name__ == "__main__":
    # Palaid `python database.py`, lai pārbūvētu datubāzi no jauna
    c = init_db(reset=True)
    n = c.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    print(f"events.db izveidota: {n} notikumi")
