# ☕ Bohnen-App

Eine Web-App für Hobby-Baristas mit Siebträger: Kaffeebohnen, Röster-Rezepte und Bewertungen speichern, und auf einen Blick sehen, welche Bohne am besten schmeckt. Gebaut fürs iPhone, direkt neben der Maschine.

**Live:** [wilcekdev.eu.pythonanywhere.com](https://wilcekdev.eu.pythonanywhere.com)
(Anschauen kann jeder. Hinzufügen, Bearbeiten und Löschen nur mit Anmeldung.)

## Warum?

Ich bin leidenschaftlicher Kaffee-Nerd. Alles händisch in ein Notizbuch einzutragen war mühsam, und bestehende Apps waren mir zu unübersichtlich oder hatten wichtige Features nicht. Deshalb baue ich mir meine eigene.

## Was die App kann

- **Rangliste** aller Bohnen nach ihrem besten Bezug, mit Wertungs-Ring
- **Detail-Seite** pro Bohne: Röster, Herkunft, Sorte, Cupping Notes, Vorrat und alle Bezüge
- **Bohnen hinzufügen und bearbeiten** über ein Formular mit Eingabeprüfung (z. B. doppelte Namen, Zahlenbereiche, Anteile müssen 100 % ergeben, Komma oder Punkt bei Zahlen)
- **Bohnen löschen** mit Sicherheitsabfrage
- **Login**: Ändern nur nach Anmeldung, geprüft auf dem Server
- Gestaltet fürs Handy, mit Tab-Leiste wie in einer App, als Icon auf dem iPhone-Home-Bildschirm nutzbar

## Geplant

1. **Bezüge erfassen** mit Stoppuhr im Browser, eigener Bewertung und Geschmacksnoten, dazu ein Vorrat, der sich bei jedem Bezug automatisch verringert
2. **Packungsfoto → KI** liest Röster, Herkunft und Sorte aus
3. **Dial-in-Berater** mit KI, der alle Bezüge einer Bohne kennt und beim Einstellen hilft
4. **Mehrere Nutzer** mit eigenem Konto und eigenen Bohnen (Registrierung, Datenbank)

Der komplette Bauplan mit Datenmodell steht in [`PLAN.md`](PLAN.md).

## Technik

- **Python 3.13** mit **Flask** (Routen, Formulare mit GET/POST, Sessions für den Login)
- **Jinja2-Vorlagen** mit gemeinsamem Grundgerüst (`base.html`)
- Eigenes **CSS**, mobil zuerst, ohne Framework
- Daten als **JSON**, Pfade mit `pathlib` unabhängig vom Startordner
- Geheimnisse (Schlüssel, Passwort) in einer `.env`, die nie in Git landet
- Gehostet auf **PythonAnywhere**

## Lokal starten

```
git clone https://github.com/WilcekDev/bohnen-app.git
cd bohnen-app
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Dann die Datei `.env.example` nach `.env` kopieren und die Werte eintragen. Einen zufälligen Schlüssel bekommst du mit:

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
| `app.py` | Routen: Rangliste, Detail, Hinzufügen, Bearbeiten, Löschen, Login |
| `formular.py` | prüft Formulareingaben und wandelt sie in Daten um (und zurück) |
| `helfer.py` | Suchen, Durchschnitt, bester Bezug, Rangliste |
| `datei.py` | Laden und Speichern der Bohnen (JSON) |
| `templates/` | HTML-Vorlagen |
| `static/style.css` | Design |
| `migration.py` | hat die alten Daten einmalig ins neue Format umgewandelt |

## Über das Projekt

Entstanden, während ich Python lerne (Ziel: Einstieg in die IT). Die erste Version war eine Konsolen-App, die ich selbst programmiert habe. Sie steckt noch in der Git-Historie.

Die Web-Version entsteht mit KI-Unterstützung (Claude). Mein Ablauf: Ich plane, was ein Feature können soll und wie die Daten aussehen, die KI schreibt einen Entwurf, und ich lese jede Datei, teste sie selbst und kann sie erklären, bevor sie committet wird.