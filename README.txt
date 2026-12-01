LU pirmā kursa datorsistēmu studenta dzīve
==========================================

1) Instalē bibliotēkas (vienreiz):
       pip install pygame pillow

2) Palaid spēli (no šīs mapes):
       python main.py

Faili:
  main.py       - Pygame logs, ekrāni, pogas un ievades apstrāde (GUI)
  backend.py    - spēles stāvoklis, notikumu pārejas un spēles noteikumi
  database.py   - SQLite notikumi (events.db izveidojas automātiski)
  character.py  - Pillow: tēls no slāņiem + fona bildes
  savegame.py   - JSON saglabāšana (save.json)

Darba dalījums:
  GUI izmaiņas veic main.py un assets/ mapē.
  Spēles noteikumu un stāvokļa izmaiņas veic backend.py.
  Notikumu saturu un izvēles rediģē database.py.

Savas bildes:
  assets/backgrounds/<lokācija>.png   piem. raina.png, jelgavas.png, t_kabinets.png,
                                      majas.png, kojas.png, lekciju_telpa.png
  assets/character/body.png, shirt.png, pants.png, hair_short.png, hair_long.png
      -> PELĒKTOŅU PNG ar caurspīdīgu fonu, 260x460. Pillow tos pats iekrāsos.

Ja nomaini notikumus database.py failā:  python database.py   (pārbūvē events.db)
