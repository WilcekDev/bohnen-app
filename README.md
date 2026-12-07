# ☕ Bohnen-App

Eine Python-Konsolen-App, mit der ich meine Kaffeebohnen, Espresso-Rezepte und Bewertungen speichere, für Hobby-Baristas mit Siebträger.

## Warum?

Ich bin leidenschaftlicher Kaffee-Nerd. Alles händisch in ein Notizbuch einzutragen war mühsam, und bestehende Apps waren mir zu unübersichtlich oder hatten wichtige Features nicht. Deshalb baue ich mir meine eigene.

## Was die App kann

- Bohnen speichern: Dosis, Gewicht (Ratio), Mühle, Mahlgrad, Datum
- **Stoppuhr** für die Bezugszeit
- Bewertung in 5 Kategorien (Duft, Säure, Süße, Körper, Abgang) mit Durchschnitt
- **Rangliste** der Bohnen nach Bewertung
- Bohnen suchen, bearbeiten und löschen
- Alles wird dauerhaft in `bohnen.json` gespeichert

## Starten

Voraussetzung: Python 3 (getestet mit 3.14), keine zusätzlichen Pakete nötig.

```
git clone https://github.com/WilcekDev/bohnen-app.git
cd bohnen-app
python main.py
```

## Aufbau

| Datei | Aufgabe |
|---|---|
| `main.py` | Startpunkt mit Hauptmenü |
| `menuepunkte.py` | verbindet die Menüpunkte mit den anderen Teilen |
| `eingabe.py` | fragt Bohnen und Bewertungen ab |
| `anzeige.py` | Übersicht, Detailansicht, Rangliste |
| `helfer.py` | Suchen, Durchschnitt, Filtern & Sortieren, sichere Zahleneingabe |
| `datei.py` | Laden und Speichern (JSON) |
| `zeit.py` | Stoppuhr und Datum |

## Geplant

- Web-App mit Flask, damit sie im Browser und am iPhone läuft
- mehrere Bezüge pro Bohne, der beste wird automatisch behalten
- Rezept des Rösters als Orientierung beim Einstellen

## Über das Projekt

Entstanden, während ich Python lerne (Ziel: Einstieg in die IT). Die Konsolen-Version habe ich selbst programmiert. KI (Claude) habe ich dabei als Tutor genutzt: für Erklärungen, Feedback und Fehlersuche.