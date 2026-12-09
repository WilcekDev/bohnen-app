# ☕ Bohnen-App – Bauplan für die Web-App

Stand: 08.12.2026

Aus der Konsolen-App wird eine Web-App mit Flask, die am iPhone als Icon auf dem Home-Bildschirm läuft.

## Ziel

- Bohnen, Bezüge und Bewertungen direkt neben der Maschine erfassen
- Sehen, wie ich mich beim Dial-in an den Sweet Spot herantaste
- Später: KI hilft beim Erfassen (Packungsfoto) und beim Einstellen (Dial-in-Berater)

## So wird gebaut

1. Ich plane: was das Feature können soll und welche Teile beteiligt sind
2. Die KI schreibt den Code, ein Feature nach dem anderen
3. Ich lese jede Datei und kann sie in eigenen Worten erklären
4. Ich teste selbst, auch Grenzfälle (leer, 0, falsche Eingabe)
5. Erst dann: `git commit` und `git push`

## Seiten

| Seite | Inhalt | Adresse | Phase |
|---|---|---|---|
| 🏆 Übersicht (Start) | alle Bohnen als Rangliste, rechts der Schnitt vom besten Bezug | `/` | 1 |
| ☕ Bohnen-Detail | Eigenschaften, Röster-Rezept, Liste aller Bezüge, Buttons Bearbeiten/Löschen | `/bohne/<name>` | 1 |
| ➕ Bohne hinzufügen / bearbeiten | Formular für die Eigenschaften (später per Foto ausfüllen) | `/bohne/neu`, `/bohne/<name>/bearbeiten` | 1 |
| ⏱️ Neuer Bezug | Dosis, Mahlgrad, Stoppuhr, Gewicht, Temperatur, Bewertung, Notiz auf einem Screen | `/bohne/<name>/bezug` | 2 |
| 📦 Vorrat | alle Bohnen mit `vorrat_g > 0`, Menge bearbeiten (z. B. nachfüllen) | `/vorrat` | 2 |
| 🤖 Dial-in-Berater | Chat, der alle Bezüge der Bohne kennt und Mahlgrade vergleicht | `/berater` | 4 |

## Datenmodell

```python
bohne = {
    "name": "Kenya AA",
    "roester": "...",
    "herkunft": "Kenia",
    "anbaugebiet": "Nyeri",
    "sorte": "SL28, SL34",
    "typ": "Single Origin",                  # oder "Blend"
    "anteile": {"arabica": 100},             # Summe muss 100 sein, z. B. auch:
                                             # {"robusta": 100}
                                             # {"arabica": 80, "robusta": 20}
                                             # {"arabica": 70, "liberica": 30}
    "cupping_notes": ["Johannisbeere", "Zitrus"],
    "muehle": "DF54",
    "vorrat_g": 300,                         # wird direkt gespeichert
    "roester_rezept": {                      # Soll-Werte
        "dosis": 18.0, "gewicht": 40, "dauer": 28, "temperatur": "93 °C"
    },
    "bezuege": [                             # Ist-Werte, beliebig viele
        {
            "datum": "08.12.2026",
            "dosis": 18.0,
            "mahlgrad": 12,
            "dauer": 27.4,
            "gewicht": 38,
            "temperatur": "mittel",          # Text: Stufe oder Grad
            "bewertung": {"duft": 7, "saeure": 6, "suesse": 8, "koerper": 7, "abgang": 7},
            "geschmack": ["Säure", "Zitrus"],  # was ICH rausschmecke
            "notiz": "etwas sauer, feiner mahlen"
        }
    ]
}
```

Entscheidungen dazu:

- **Mehrere Bezüge von Anfang an.** Die alten Bohnen aus `bohnen.json` werden einmal ins neue Format umgewandelt.
- **Vorrat speichern statt ausrechnen.** Ein neuer Bezug zieht die Dosis ab (`vorrat_g -= dosis`). Nachfüllen oder korrigieren heißt: neue Menge eintragen. Kein Röstdatum, weil neue Packungen zusammengeschüttet werden.
- **Röster-Rezept und Bezug haben dieselben Schlüssel**, damit Soll und Ist direkt verglichen werden können.
- **Temperatur als Text**, damit sowohl Stufen („mittel“) als auch Grad („93 °C“) passen.
- **Anteile als Dict** statt einzelner Felder, damit jede Mischung möglich ist und nichts über 100 % ergeben kann.
- **Zwei Arten von Geschmacksnoten:** `cupping_notes` an der Bohne = was der Röster verspricht; `geschmack` am Bezug = was ich tatsächlich schmecke. Der Dial-in-Berater kann beides vergleichen.

## Phasen

1. **Web-App mit den Grundfunktionen + online stellen** (Übersicht, Detail, Hinzufügen, Bearbeiten, Löschen, Rangliste) → Live-Link ins README
2. **Bezüge + Vorrat + Röster-Rezept (Soll/Ist)**, Stoppuhr im Browser
3. **📷 Packungsfoto → KI liest Röster, Herkunft, Sorte usw. aus**; Rezept per Link zur Röster-Seite, manuelle Eingabe als Fallback
4. **🤖 Dial-in-Berater** über die Claude-API (Sonnet), bekommt alle Bezüge der Bohne mit

Später/optional: SQLite statt JSON, Diagramme, CSV-Export, Tests mit `pytest` + GitHub Actions.

## Technik

- Python + Flask, HTML-Vorlagen (Jinja), CSS fürs Handy
- Speichern vorerst weiter als JSON
- Am iPhone: über „Zum Home-Bildschirm“ als App-Icon (kein App Store)

## 🔐 API-Schlüssel (ab Phase 3)

- Nie in den Code schreiben
- Zuerst `.env` in die `.gitignore`, dann die `.env` anlegen
- Vor jedem Commit `git status` prüfen: `.env` darf nie auftauchen
- `.env.example` mit Platzhalter committen
- Online: Schlüssel im Dashboard des Hosters eintragen
- Notfall: Schlüssel sofort in der Console löschen und neu erstellen
- Kleines Prepaid-Guthaben, Auto-reload aus