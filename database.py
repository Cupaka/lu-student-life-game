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
SEED_VERSION = 5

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
        type          TEXT DEFAULT 'choice',  -- choice | number | minigame | math_test | locations | location_story | end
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

    add_event(conn, "oct_jelgavas", "2026-10-15", "jelgavas", "Brīvais laiks",
        "Izvēlies, kur doties.",
        type="locations", next_id="exam_queue")

    add_event(conn, "location_jelgavas_7", "2026-10-15", "jelgavas",
        "Pingpongs septītajā stāvā",
        "Septītajā stāvā pie galda jau spēlē divi studenti. Bumbiņa aizripo līdz tev, "
        "un viens no viņiem pasmaida: \"Pievienosies?\"",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Piedāvā uzspēlēt līdz trim punktiem",
             "effects": {"labsajuta": 1, "energija": -1},
             "result": "Spēle ievelkas ilgāk, nekā plānots. Zaudē pēdējo punktu, "
                       "bet visi par to pasmejas.",
             "set_flag": "location_jelgavas_7_completed"},
            {"text": "Pajautā, vai vari pievienoties nākamajai spēlei",
             "effects": {"motivacija": 1, "labsajuta": 1},
             "result": "Tevi labprāt pieņem komandā, un pēc pāris izspēlēm "
                       "jau jūties kā savējais.",
             "set_flag": "location_jelgavas_7_completed"},
        ])

    add_event(conn, "location_ednica", "2026-10-15", "jelgavas", "Pusdienas ēdnīcā",
        "Pie kases pamani, ka dienas piedāvājums ir dārgāks, nekā gaidīji. "
        "Tomēr rinda aiz tevis kļūst arvien garāka.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Paņem pilnas pusdienas",
             "effects": {"nauda": -1, "estgriba": -2, "energija": 1},
             "result": "Silts ēdiens dod spēku nākamajai lekcijai, lai gan maks kļūst vieglāks.",
             "set_flag": "location_ednica_completed"},
            {"text": "Izvēlies lētāku uzkodu un saglabā daļu naudas",
             "effects": {"nauda": -1, "estgriba": -1},
             "result": "Ātri paēd, un vēl paliek nauda rītdienai.",
             "set_flag": "location_ednica_completed"},
        ])

    add_event(conn, "location_tualete", "2026-10-15", "jelgavas",
        "Aizmirstā studenta apliecība",
        "Pie izlietnes pamani studenta apliecību. Tās īpašnieks jau ir izgājis "
        "un gaitenī vairs nav redzams.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Aiznes apliecību tuvākajai administrācijai",
             "effects": {"labsajuta": 1, "motivacija": 1},
             "result": "Administrācijas darbiniece pateicas un apsola sazināties ar īpašnieku.",
             "set_flag": "location_tualete_completed"},
            {"text": "Noliec to redzamā vietā pie izlietnes",
             "effects": {"energija": 1},
             "result": "Tu steidzies uz lekciju, cerot, ka īpašnieks to pamanīs.",
             "set_flag": "location_tualete_completed"},
        ])

    add_event(conn, "location_ara", "2026-10-15", "raina",
        "Vējš pie fakultātes",
        "Pie izejas vēja brāzma izpūš no kursabiedra rokām pierakstus. Lapas slīd "
        "pa ietvi dažādos virzienos.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Palīdzi salasīt visas lapas",
             "effects": {"labsajuta": 1, "energija": -1},
             "result": "Jūs kopā salasāt pierakstus, un kursabiedrs iedod tev savas piezīmes.",
             "set_flag": "location_ara_completed"},
            {"text": "Padod tuvāko lapu un dodies tālāk",
             "effects": {"energija": 1, "motivacija": 1},
             "result": "Tu vismaz paspēji uz nākamo lekciju bez kavēšanās.",
             "set_flag": "location_ara_completed"},
        ])

    add_event(conn, "location_biblioteka", "2026-10-15", "lekciju_telpa",
        "Nelaime bibliotēkā",
        "Tu skaties grāmatas un, velkot vienu no plaukta, netīšām aizķer lapu. "
        "Stūrītis pārplīst. Bibliotekāre ir tepat netālu.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Atzīsties bibliotekārei un piedāvā atlīdzināt bojājumu",
             "effects": {"nauda": -1, "labsajuta": 1},
             "result": "Bibliotekāre novērtē godīgumu un paskaidro, kā grāmatu salabot.",
             "set_flag": "location_biblioteka_completed"},
            {"text": "Klusi noliec grāmatu atpakaļ plauktā",
             "effects": {"labsajuta": -1, "sekmes": -1},
             "result": "Neviens nepamana, bet visu atlikušo dienu par to domā.",
             "set_flag": "location_biblioteka_completed"},
        ])

    add_event(conn, "location_macibu_labosana", "2026-10-15", "lekciju_telpa",
        "Papildu mācību nodarbība",
        "Pasniedzējs pamana tavu nesekmīgo atzīmi un piedāvā kopā iziet cauri "
        "vienam uzdevumam. Ar ko sāksi?",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Lūdz parādīt uzdevumu pa soļiem",
             "effects": {"zinasanas": 1, "energija": -1},
             "result": "Pēc viena piemēra tēma kļūst saprotamāka. Vari atgriezties "
                       "uz vēl vienu mācību nodarbību jebkurā pārtraukumā.",
             "set_flag": "location_macibu_labosana_completed"},
            {"text": "Mēģini uzdevumu atrisināt pats un pēc tam pārbaudi",
             "effects": {"zinasanas": 1, "motivacija": 1},
             "result": "Dažas lietas izdodas pašam, un pasniedzējs palīdz saprast kļūdu.",
             "set_flag": "location_macibu_labosana_completed"},
        ])

    add_event(conn, "location_jelgavas_7_2", "2026-10-15", "jelgavas",
        "Pazudusi auditorija",
        "Pie lifta pirmkursnieks pēta sarakstu un izskatās apjucis. Viņam tūlīt "
        "sākas seminārs, bet vajadzīgo auditoriju viņš nevar atrast.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Pavadi viņu līdz vajadzīgajai auditorijai",
             "effects": {"labsajuta": 1, "energija": -1},
             "result": "Jūs paspējat tieši laikā. Viņš pateicas, un tev paliek "
                       "patīkama sajūta par izdarīto.",
             "set_flag": "location_jelgavas_7_2_completed"},
            {"text": "Parādi, kur meklēt telpu sarakstā, un dodies tālāk",
             "effects": {"motivacija": 1, "energija": 1},
             "result": "Viņš saprot, kurp doties, bet tu paspēj uz savu nodarbību "
                       "ar brīdi rezervē.",
             "set_flag": "location_jelgavas_7_2_completed"},
        ])

    add_event(conn, "location_ednica_2", "2026-10-15", "jelgavas",
        "Vieta pie galda",
        "Ēdnīcā gandrīz visi galdiņi ir aizņemti. Pie viena sēž studente ar "
        "atvērtu konspektu un viņa pamāj uz brīvo vietu.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Apsēdies un pārrunājat kopīgo lekciju",
             "effects": {"labsajuta": 1, "zinasanas": 1},
             "result": "Pusdienas paiet sarunās, un viens no viņas piemēriem "
                       "palīdz tev labāk saprast vielu.",
             "set_flag": "location_ednica_2_completed"},
            {"text": "Paēd mierīgi un atpūties pirms nākamās lekcijas",
             "effects": {"energija": 1, "labsajuta": 1},
             "result": "Tu izbaudi mierīgu pārtraukumu un uz nākamo lekciju "
                       "dodies ar skaidrāku galvu.",
             "set_flag": "location_ednica_2_completed"},
        ])

    add_event(conn, "location_tualete_2", "2026-10-15", "jelgavas",
        "Ūdens uz grīdas",
        "Pie izlietnes pamani, ka krāns nav līdz galam aizgriezts un ūdens jau "
        "sakrājies uz grīdas. Kāds var paslīdēt, ja to nepamana.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Aizgriez krānu un pasauc apkopēju",
             "effects": {"labsajuta": 1, "energija": -1},
             "result": "Krāns ir ciet, un apkopējs atnes zīmi, lai grīda ātrāk "
                       "nožūtu.",
             "set_flag": "location_tualete_2_completed"},
            {"text": "Pabrīdini nākamo cilvēku un steidzies uz lekciju",
             "effects": {"motivacija": 1},
             "result": "Tu parūpējies, lai neviens nepārsteigtos, un paspēj "
                       "atgriezties pie saviem darbiem.",
             "set_flag": "location_tualete_2_completed"},
        ])

    add_event(conn, "location_ara_2", "2026-10-15", "raina",
        "Lietus pārtraukumā",
        "Kamēr esi ārā pie skolas, sāk līt. Kursabiedrs stāv pie ieejas bez "
        "lietussarga, bet tev vēl jāiet līdz blakus ēkai.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Dalies ar lietussargu un ejiet kopā",
             "effects": {"labsajuta": 1, "energija": -1},
             "result": "Līdz ēkai nonākat gandrīz sausi, un ceļš paiet sarunā.",
             "set_flag": "location_ara_2_completed"},
            {"text": "Pagaidi zem nojumes, līdz lietus kļūst lēnāks",
             "effects": {"energija": 1, "motivacija": -1},
             "result": "Tu paliec sauss, bet nākamā lekcija sākas ātrāk, nekā "
                       "gribētos.",
             "set_flag": "location_ara_2_completed"},
        ])

    add_event(conn, "location_biblioteka_2", "2026-10-15", "lekciju_telpa",
        "Klusais palīgs",
        "Bibliotēkā pie galda kāds students klusām mēģina saprast lekcijas "
        "pierakstus. Viņš pamana, ka tev priekšā ir tā pati tēma, un pajautā "
        "par vienu neskaidru piemēru.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Paskaidro piemēru, ko pats tikko saprati",
             "effects": {"zinasanas": 1, "labsajuta": 1},
             "result": "Mēģinot izskaidrot, tu pats vēl labāk nostiprini tēmu.",
             "set_flag": "location_biblioteka_2_completed"},
            {"text": "Atsaki pieklājīgi un turpini mācīties",
             "effects": {"zinasanas": 1, "energija": -1},
             "result": "Tu pabeidz savus pierakstus, lai gan bibliotēkas klusums "
                       "liek koncentrēties vēl rūpīgāk.",
             "set_flag": "location_biblioteka_2_completed"},
        ])

    add_event(conn, "location_macibu_labosana_2", "2026-10-15", "lekciju_telpa",
        "Uzdevums pie tāfeles",
        "Papildu nodarbībā pasniedzējs uzraksta uz tāfeles jaunu uzdevumu. "
        "Šoreiz viņš nesteidzas dot priekšā atbildi un aicina tevi pamēģināt.",
        type="location_story", next_id="oct_jelgavas", choices=[
            {"text": "Sāc risināt pats un palūdz mājienu, ja iestrēgsti",
             "effects": {"zinasanas": 1, "motivacija": 1},
             "result": "Tu tiec līdz atbildei ar nelielu palīdzību un jūties "
                       "drošāk par savām zināšanām.",
             "set_flag": "location_macibu_labosana_2_completed"},
            {"text": "Palūdz pasniedzējam vēlreiz izskaidrot pirmo soli",
             "effects": {"zinasanas": 1, "energija": -1},
             "result": "Sākums kļūst saprotamāks. Vari atgriezties uz vēl vienu "
                       "mācību nodarbību, ja atzīme joprojām ir nesekmīga.",
             "set_flag": "location_macibu_labosana_2_completed"},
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
