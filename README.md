# ☕ Bohnen-App

Eine Web-App für Hobby-Baristas mit Siebträger: Kaffeebohnen, Röster-Rezepte und Bewertungen speichern, und auf einen Blick sehen, welche Bohne am besten schmeckt. Gebaut fürs iPhone, direkt neben der Maschine.

**Live:** [wilcekdev.eu.pythonanywhere.com](https://wilcekdev.eu.pythonanywhere.com)
(Anschauen kann jeder. Hinzufügen, Bearbeiten und Löschen nur mit Anmeldung.)

## Warum?

Ich bin leidenschaftlicher Kaffee-Nerd. Alles händisch in ein Notizbuch einzutragen war mühsam, und bestehende Apps waren mir zu unübersichtlich oder hatten wichtige Features nicht. Deshalb baue ich mir meine eigene.

## Was die App kann

- **Rangliste** aller Bohnen nach ihrem besten Bezug, mit Wertungs-Ring
- **Packungsfoto → KI:** Packung fotografieren, Claude liest sie und recherchiert fehlende Infos im Web (Röster-Seite, Shops). Das Formular wird nur vorausgefüllt, gespeichert wird erst nach meiner Prüfung, mit Hinweis, was recherchiert wurde, und Quellen-Links
- **Bezüge erfassen** mit Live-Stoppuhr im Browser, Bewertung in 5 Kategorien und Geschmacksnoten
- **Soll/Ist-Vergleich** jedes Bezugs mit dem Röster-Rezept (Dosis, Gewicht, Ratio, Zeit, Temperatur) und den Cupping Notes
- **Vorrat**, der sich bei jedem Bezug automatisch verringert, mit Nachfüllen und Korrigieren
- **Bohnen und Bezüge** hinzufügen, bearbeiten und löschen, mit Eingabeprüfung und Bestätigungsmeldungen
- **Login:** Ansehen darf jeder, Ändern nur nach Anmeldung, geprüft auf dem Server
- **Automatisches Backup:** jede Nacht holt GitHub Actions die Daten über eine geschützte Route in ein privates Repo
- Gestaltet fürs Handy, mit Tab-Leiste und eigenem Icon auf dem iPhone-Home-Bildschirm

## Geplant

1. **Dial-in-Berater** mit KI, der alle Bezüge einer Bohne kennt und beim Einstellen hilft
2. **Mehrere Nutzer** mit eigenem Konto und eigenen Bohnen (Registrierung, Datenbank)

Der komplette Bauplan mit Datenmodell steht in [`PLAN.md`](PLAN.md).

## Technik

- **Python 3.13** mit **Flask** (Routen, Formulare, Datei-Upload, Sessions für den Login)
- **Claude API** (Bildverständnis + Websuche) über das offizielle `anthropic`-Paket; die KI-Antwort wird vor der Übernahme geprüft wie jede andere Eingabe
- **Pillow** zum Verkleinern und Drehen der Handyfotos
- **Jinja2-Vorlagen** mit gemeinsamem Grundgerüst (`base.html`), etwas JavaScript (Stoppuhr, Foto-Upload)
- Eigenes **CSS**, mobil zuerst, ohne Framework
- Daten als **JSON**, Pfade mit `pathlib` unabhängig vom Startordner
- Geheimnisse (Schlüssel, Passwort, API-Key, Backup-Token) in einer `.env`, die nie in Git landet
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

Dann die Datei `.env.example` nach `.env` kopieren und die Werte eintragen. Für das Packungsfoto braucht es einen eigenen API-Key von [console.anthropic.com](https://console.anthropic.com), ohne ihn läuft der Rest der App trotzdem. Einen zufälligen Schlüssel oder Token bekommst du mit:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Starten:

```
python app.py
```

und im Browser `http://127.0.0.1:5000` öffnen.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `app.py` | Routen: Rangliste, Bohnen, Bezüge, Vorrat, Packungsfoto, Login, Backup |
| `packung.py` | Foto vorbereiten, Claude fragen (lesen + recherchieren), Antwort prüfen |
| `formular.py` | prüft Formulareingaben und wandelt sie in Daten um (und zurück) |
| `vergleich.py` | Soll/Ist-Vergleich mit dem Röster-Rezept |
| `helfer.py` | Suchen, Durchschnitt, bester Bezug, Rangliste |
| `datei.py` | Laden und Speichern der Bohnen (JSON) |
| `zeit.py` | heutiges Datum |
| `templates/` | HTML-Vorlagen |
| `static/` | Design (CSS), Icons, Web-App-Manifest |
| `migration.py` | hat die alten Daten einmalig ins neue Format umgewandelt |

## Über das Projekt

Entstanden, während ich Python lerne (Ziel: Einstieg in die IT). Die erste Version war eine Konsolen-App, die ich selbst programmiert habe. Sie steckt noch in der Git-Historie.

Die Web-Version entsteht mit KI-Unterstützung (Claude). Mein Ablauf: Ich plane, was ein Feature können soll und wie die Daten aussehen, die KI schreibt einen Entwurf, und ich lese jede Datei, teste sie selbst und kann sie erklären, bevor sie committet wird.