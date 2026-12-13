# ☕ Bohnen-App

Eine Web-App für Hobby-Baristas mit Siebträger: Kaffeebohnen, Röster-Rezepte und Bewertungen speichern, und auf einen Blick sehen, welche Bohne am besten schmeckt. Gebaut fürs iPhone, direkt neben der Maschine.

**Live:** [wilcekdev.eu.pythonanywhere.com](https://wilcekdev.eu.pythonanywhere.com)
(Ohne Konto siehst du meine Bohnen zum Anschauen. Konten gibt es nur auf Einladung; jeder Nutzer hat seine eigenen, privaten Bohnen.)

## Warum?

Ich bin leidenschaftlicher Kaffee-Nerd. Alles händisch in ein Notizbuch einzutragen war mühsam, und bestehende Apps waren mir zu unübersichtlich oder hatten wichtige Features nicht. Deshalb baue ich mir meine eigene.

## Was die App kann

- **Rangliste** aller Bohnen nach ihrem besten Bezug, mit Wertungs-Ring
- **Dial-in-Berater (KI):** schlägt den nächsten Shot vor (Mahlgrad, Dosis, Ausbeute, Temperatur) und begründet ihn. Er kennt mein Setup, alle Bezüge der Bohne samt Notizen und die besten Einstellungen ähnlicher Bohnen. Seine Regeln stammen aus meinem echten Dial-in-Vorgehen; geprüft habe ich ihn an Shots, deren Ergebnis ich kannte
- **Packungsfoto → KI:** Packung fotografieren, Claude liest sie und recherchiert fehlende Infos im Web (Röster-Seite, Shops). Das Formular wird nur vorausgefüllt, gespeichert wird erst nach Prüfung, mit Hinweis, was recherchiert wurde, und Quellen-Links
- **Bezüge erfassen** mit Live-Stoppuhr im Browser, Bewertung in 5 Kategorien und Geschmacksnoten
- **Soll/Ist-Vergleich** jedes Bezugs mit dem Röster-Rezept (Dosis, Gewicht, Ratio, Zeit, Temperatur) und den Cupping Notes
- **Vorrat**, der sich bei jedem Bezug automatisch verringert, mit Nachfüllen und Korrigieren
- **Mein Setup:** Maschine, Mühle und eigene Erkenntnisse, die der Berater bei jedem Vorschlag mitbekommt
- **Benutzerkonten** auf Einladung: Passwörter nur als Hash, jeder sieht nur seine eigenen Daten
- **Automatisches Backup:** jede Nacht holt GitHub Actions alle Daten (ohne Passwort-Hashes) über eine geschützte Route in ein privates Repo
- **Datenschutz:** eigene Datenschutzseite, kein Tracking, Schrift vom eigenen Server statt von Google Fonts
- Gestaltet fürs Handy, mit Tab-Leiste und eigenem Icon auf dem iPhone-Home-Bildschirm

## Geplant

- Automatische Tests mit `pytest`
- „Fehlende Infos ergänzen“ für bereits angelegte Bohnen (Recherche ohne Foto)
- Import meiner alten Notizbuch-Shots

Der ursprüngliche Bauplan steht in [`PLAN.md`](PLAN.md).

## Technik

- **Python 3.13** mit **Flask** (Routen, Formulare, Datei-Upload, Sessions)
- **SQLite-Datenbank** mit Fremdschlüsseln (`ON DELETE CASCADE`), Transaktionen und ausschließlich parametrisierten Abfragen (`?`) gegen SQL-Injection; eine Datenzugriffsschicht (`datei.py`) kapselt alle Abfragen
- **Passwort-Hashing** mit `werkzeug.security`, signierte Session-Cookies
- **Claude API** über das offizielle `anthropic`-Paket: Bildverständnis + Websuche (Packungsfoto), System-Prompt + JSON-Schema (Structured Outputs) beim Berater. Jede KI-Antwort wird vor der Übernahme geprüft wie eine fremde Eingabe
- **Pillow** zum Verkleinern und Drehen der Handyfotos
- **Jinja2-Vorlagen** mit gemeinsamem Grundgerüst (`base.html`), etwas JavaScript (Stoppuhr, Foto-Upload, Berater-Fenster)
- Eigenes **CSS**, mobil zuerst, ohne Framework
- Geheimnisse (Schlüssel, API-Key, Backup-Token) in einer `.env`, die nie in Git landet
- **GitHub Actions** für das nächtliche Backup
- Gehostet auf **PythonAnywhere**

## Lokal starten

```
git clone https://github.com/WilcekDev/bohnen-app.git
cd bohnen-app
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Dann die Datei `.env.example` nach `.env` kopieren und die Werte eintragen. `OEFFENTLICHER_NUTZER` ist der Nutzer, dessen Bohnen Besucher ohne Login sehen. Für Packungsfoto und Berater braucht es einen eigenen API-Key von [console.anthropic.com](https://console.anthropic.com), ohne ihn läuft der Rest der App trotzdem. Einen zufälligen Schlüssel oder Token bekommst du mit:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Datenbank und erstes Konto anlegen:

```
python nutzer_anlegen.py
```

(Wer noch Daten aus der alten JSON-Version hat, nimmt stattdessen einmalig `python umzug.py`.)

Starten:

```
python app.py
```

und im Browser `http://127.0.0.1:5000` öffnen.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `app.py` | Routen: Rangliste, Bohnen, Bezüge, Vorrat, Setup, Packungsfoto, Berater, Login, Datenschutz, Backup |
| `datenbank.py` | Datenbank-Bauplan (Schema) und Verbindung |
| `datei.py` | Datenzugriff: Bohnen eines Nutzers laden und speichern |
| `nutzer.py` | Konten anlegen, Anmeldung prüfen |
| `einstellungen.py` | „Mein Setup“ pro Nutzer |
| `berater.py` | Dial-in-Berater: Kontext bauen, Regeln, Claude fragen, Antwort prüfen |
| `packung.py` | Packungsfoto: Bild vorbereiten, Claude lesen + recherchieren lassen, Antwort prüfen |
| `formular.py` | prüft Formulareingaben und wandelt sie in Daten um (und zurück) |
| `vergleich.py` | Soll/Ist-Vergleich mit dem Röster-Rezept |
| `helfer.py` | Suchen, Durchschnitt, bester Bezug, Rangliste |
| `zeit.py` | heutiges Datum |
| `nutzer_anlegen.py` | Kommandozeilen-Werkzeug: neues Konto anlegen |
| `umzug.py` | einmaliger Umzug der alten JSON-Daten in die Datenbank |
| `templates/` | HTML-Vorlagen |
| `static/` | Design (CSS), Schrift, Icons, Web-App-Manifest |

## Über das Projekt

Entstanden, während ich Python lerne (Ziel: Einstieg in die IT). Die erste Version war eine Konsolen-App, die ich selbst programmiert habe. Sie steckt noch in der Git-Historie.

Die Web-Version entsteht mit KI-Unterstützung (Claude). Mein Ablauf: Ich plane, was ein Feature können soll und wie die Daten aussehen, die KI schreibt einen Entwurf, und ich lese jede Datei, teste sie selbst und kann sie erklären, bevor sie committet wird.