import hmac
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from PIL import UnidentifiedImageError
from flask import (Flask, render_template, abort, request, redirect, url_for, session, flash,
                   Response)
from datei import lade_bohnen, speichere_bohnen
from datenbank import tabellen_anlegen, verbinden
from berater import vorschlag_holen, vorschlag_fuer_anzeige
from nutzer import anmeldung_pruefen, nutzer_name, nutzer_per_name
from einstellungen import lade_setup, speichere_setup, MAX_ERKENNTNISSE
from vergleich import vergleich, rezept_text, zahl_text
from helfer import rangliste, bester_schnitt, finde_bohne, bewertung_schnitt
from packung import bild_vorbereiten, packung_lesen, ki_zu_bohne, ki_hinweis
from formular import (bohne_aus_formular, bohne_zu_formular, bezug_aus_formular,
                      bezug_zu_formular, zahl_lesen, KATEGORIEN, ROESTGRADE)

load_dotenv(Path(__file__).parent / ".env")

tabellen_anlegen()   # legt fehlende Tabellen an, vorhandene bleiben unberührt

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024   # Uploads höchstens 20 MB
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY fehlt: Bitte eine .env-Datei anlegen (siehe README).")


# Zahlen in Vorlagen deutsch anzeigen: {{ wert|zahl }} → 17,5   (36.0 → 36)
app.jinja_env.filters["zahl"] = zahl_text


@app.context_processor
def auswahl_fuer_vorlagen():
    # Feste Auswahllisten, die mehrere Vorlagen brauchen
    return {"roestgrade": ROESTGRADE}


##### ===== HILFE FÜR MELDUNGEN =====


def gramm(zahl):
    # 17.5 → "17,5 g", 18.0 → "18 g" (österreichische Schreibweise mit Komma)
    return f"{zahl:g}".replace(".", ",") + " g"


##### ===== LOGIN =====


def eingeloggt():
    return session.get("nutzer_id") is not None


def oeffentliche_nutzer_id():
    # Wessen Bohnen Besucher ohne Login sehen (Name in der .env, z. B. OEFFENTLICHER_NUTZER=johannes)
    name = os.environ.get("OEFFENTLICHER_NUTZER", "")
    if not name:
        return None
    nutzer = nutzer_per_name(name)
    return nutzer["id"] if nutzer else None


def nutzer_id():
    # Wessen Daten angezeigt und geändert werden:
    # eingeloggt → die eigenen, sonst die des öffentlichen Nutzers (nur ansehen).
    if eingeloggt():
        return session["nutzer_id"]
    return oeffentliche_nutzer_id()


@app.before_request
def sitzung_pruefen():
    # Gibt es den Nutzer aus der Sitzung nicht mehr (z. B. gelöscht)? Dann abmelden.
    if eingeloggt() and nutzer_name(session["nutzer_id"]) is None:
        session.clear()


@app.context_processor
def login_status_fuer_vorlagen():
    # Damit jede Vorlage weiß, ob jemand angemeldet ist und wessen Bohnen sie zeigt
    return {"eingeloggt": eingeloggt(), "anzeige_name": nutzer_name(nutzer_id())}


@app.route("/login", methods=["GET", "POST"])
def login():
    fehler = ""
    name = ""
    if request.method == "POST":
        name = request.form.get("name", "")
        gefunden = anmeldung_pruefen(name, request.form.get("passwort", ""))
        if gefunden is not None:
            session.clear()                      # alte Sitzung verwerfen, frisch anfangen
            session["nutzer_id"] = gefunden
            flash(f"Hallo {nutzer_name(gefunden)}, du bist angemeldet.")
            return redirect(url_for("startseite"))
        # Absichtlich nicht verraten, ob der Name oder das Passwort falsch war
        fehler = "Name oder Passwort stimmt nicht."
    return render_template("login.html", fehler=fehler, name=name)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Du bist abgemeldet.")
    return redirect(url_for("startseite"))


##### ===== SEITEN =====


@app.route("/")
def startseite():
    bewertete = []
    unbewertete = []
    for bohne in rangliste(lade_bohnen(nutzer_id())):
        eintrag = {
            "name": bohne["name"],
            "herkunft": bohne.get("herkunft", ""),
            "schnitt": bester_schnitt(bohne),
        }
        if eintrag["schnitt"] is None:
            unbewertete.append(eintrag)
        else:
            bewertete.append(eintrag)
    return render_template("start.html", bewertete=bewertete, unbewertete=unbewertete)


@app.route("/bohne/neu", methods=["GET", "POST"])
def bohne_neu():
    if not eingeloggt():
        return redirect(url_for("login"))
    if request.method == "POST":
        bohnen = lade_bohnen(nutzer_id())
        neue_bohne, fehler = bohne_aus_formular(request.form, bohnen)
        if fehler:
            return render_template("bohne_formular.html", fehler=fehler, werte=request.form, bohne=None)
        bohnen.append(neue_bohne)
        speichere_bohnen(nutzer_id(), bohnen)
        flash(f"{neue_bohne['name']} wurde angelegt.")
        return redirect(url_for("bohne_detail", name=neue_bohne["name"]))
    return render_template("bohne_formular.html", fehler=[], werte={}, bohne=None)


@app.route("/bohne/foto", methods=["POST"])
def bohne_foto():
    # Packungsfoto → Claude liest + recherchiert → vorausgefülltes Formular.
    # Gespeichert wird hier NICHTS: Das macht erst "Bohne speichern" (Human in the Loop).
    if not eingeloggt():
        return redirect(url_for("login"))

    foto = request.files.get("foto")
    if foto is None or foto.filename == "":
        flash("Bitte zuerst ein Foto auswählen.", "fehler")
        return redirect(url_for("bohne_neu"))

    try:
        bild, typ = bild_vorbereiten(foto.read())
    except UnidentifiedImageError:
        flash("Dieses Bildformat kenne ich nicht. Bitte ein JPG oder PNG verwenden.", "fehler")
        return redirect(url_for("bohne_neu"))

    try:
        daten = packung_lesen(bild, typ)
    except Exception:
        # Genaue Fehlermeldung ins Error-Log (für dich), freundliche Meldung für den Nutzer
        app.logger.exception("Packung lesen fehlgeschlagen")
        flash("Claude konnte die Packung gerade nicht lesen. Versuch es nochmal "
              "oder füll das Formular selbst aus.", "fehler")
        return redirect(url_for("bohne_neu"))

    bohne = ki_zu_bohne(daten)
    return render_template("bohne_formular.html", fehler=[], werte=bohne_zu_formular(bohne),
                           bohne=None, hinweis=ki_hinweis(daten))


@app.route("/bohne/<name>")
def bohne_detail(name):
    bohne = finde_bohne(lade_bohnen(nutzer_id()), name)
    if bohne is None:
        abort(404)
    bezuege = []
    for bezug in bohne["bezuege"]:
        bezuege.append({"bezug": bezug, "schnitt": bewertung_schnitt(bezug),
                        "vergleich": vergleich(bohne, bezug)})
    return render_template("detail.html", bohne=bohne, bezuege=bezuege)


@app.route("/bohne/<name>/loeschen", methods=["POST"])
def bohne_loeschen(name):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    bohnen.remove(bohne)
    speichere_bohnen(nutzer_id(), bohnen)
    flash(f"{bohne['name']} wurde gelöscht.")
    return redirect(url_for("startseite"))


@app.route("/bohne/<name>/bearbeiten", methods=["GET", "POST"])
def bohne_bearbeiten(name):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    if request.method == "POST":
        neue_daten, fehler = bohne_aus_formular(request.form, bohnen, alter_name=bohne["name"])
        if fehler:
            return render_template("bohne_formular.html", fehler=fehler, werte=request.form, bohne=bohne)
        neue_daten["bezuege"] = bohne["bezuege"]          # Bezüge behalten!
        if "vorschlag" in bohne:
            neue_daten["vorschlag"] = bohne["vorschlag"]  # Vorschlag des Beraters auch behalten
        stelle = bohnen.index(bohne)
        bohnen[stelle] = neue_daten                       # alte Bohne ersetzen
        speichere_bohnen(nutzer_id(), bohnen)
        flash(f"{neue_daten['name']} wurde gespeichert.")
        return redirect(url_for("bohne_detail", name=neue_daten["name"]))
    return render_template("bohne_formular.html", fehler=[], werte=bohne_zu_formular(bohne), bohne=bohne)


@app.route("/bezug/neu", methods=["GET", "POST"])
def bezug_neu():
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    namen = []
    ziele = {}      # Röster-Rezept als Kurztext pro Bohne, fürs "Ziel" im Formular
    vorschlaege = {}  # gespeicherter Vorschlag des Dial-in-Beraters pro Bohne
    for bohne in bohnen:
        namen.append(bohne["name"])
        ziele[bohne["name"]] = rezept_text(bohne.get("roester_rezept"))
        vorschlaege[bohne["name"]] = vorschlag_fuer_anzeige(bohne)
    namen = sorted(namen, key=str.lower)

    if request.method == "POST":
        bohne = finde_bohne(bohnen, request.form.get("bohne", ""))
        bezug, fehler = bezug_aus_formular(request.form)
        if bohne is None:
            fehler.insert(0, "Bohne: Bitte eine Bohne auswählen.")
        if fehler:
            return render_template("bezug_formular.html", fehler=fehler, werte=request.form,
                                   namen=namen, kategorien=KATEGORIEN, bearbeiten=None, ziele=ziele,
                                   vorschlaege=vorschlaege)
        bohne["bezuege"].append(bezug)
        meldung = "Bezug gespeichert."
        if bohne.get("vorrat_g") is not None:
            bohne["vorrat_g"] = max(0, bohne["vorrat_g"] - bezug["dosis"])
            if bohne["vorrat_g"] == 0:
                meldung += f" {gramm(bezug['dosis'])} vom Vorrat abgezogen, der Vorrat ist jetzt leer."
            else:
                meldung += f" {gramm(bezug['dosis'])} vom Vorrat abgezogen, noch {gramm(bohne['vorrat_g'])}."
        speichere_bohnen(nutzer_id(), bohnen)
        flash(meldung)
        return redirect(url_for("bohne_detail", name=bohne["name"]))

    werte = {"bohne": request.args.get("bohne", "")}
    return render_template("bezug_formular.html", fehler=[], werte=werte,
                           namen=namen, kategorien=KATEGORIEN, bearbeiten=None, ziele=ziele,
                           vorschlaege=vorschlaege)


@app.route("/bohne/<name>/vorschlag", methods=["POST"])
def vorschlag_holen_route(name):
    # Dial-in-Berater fragen und den Vorschlag bei der Bohne speichern
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    try:
        bohne["vorschlag"] = vorschlag_holen(bohne, bohnen, lade_setup(nutzer_id()))
    except Exception:
        app.logger.exception("Dial-in-Vorschlag fehlgeschlagen")
        flash("Der Berater konnte gerade keinen Vorschlag machen. Versuch es nochmal.", "fehler")
        return redirect(url_for("bezug_neu", bohne=bohne["name"]))
    speichere_bohnen(nutzer_id(), bohnen)
    flash(f"Neuer Vorschlag für {bohne['name']} ist da.")
    return redirect(url_for("bezug_neu", bohne=bohne["name"]))


@app.route("/bohne/<name>/bezug/<int:nr>/bearbeiten", methods=["GET", "POST"])
def bezug_bearbeiten(name, nr):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None or nr < 0 or nr >= len(bohne["bezuege"]):
        abort(404)
    alter_bezug = bohne["bezuege"][nr]
    bearbeiten = {"bohne": bohne["name"], "nr": nr, "dosis": alter_bezug.get("dosis"),
                  "vorrat_bekannt": bohne.get("vorrat_g") is not None}

    if request.method == "POST":
        neuer_bezug, fehler = bezug_aus_formular(request.form)
        if fehler:
            return render_template("bezug_formular.html", fehler=fehler, werte=request.form,
                                   namen=[], kategorien=KATEGORIEN, bearbeiten=bearbeiten,
                                   ziele={bohne["name"]: rezept_text(bohne.get("roester_rezept"))})
        neuer_bezug["datum"] = alter_bezug.get("datum", "")     # Datum vom Original behalten
        # Vorrat ausgleichen: Tippfehler bei der Dosis war kein echter Verbrauch
        meldung = "Bezug gespeichert."
        if bohne.get("vorrat_g") is not None and alter_bezug.get("dosis") is not None:
            unterschied = alter_bezug["dosis"] - neuer_bezug["dosis"]
            bohne["vorrat_g"] = max(0, bohne["vorrat_g"] + unterschied)
            if unterschied > 0:
                meldung += f" {gramm(unterschied)} zurück in den Vorrat, jetzt {gramm(bohne['vorrat_g'])}."
            elif unterschied < 0:
                meldung += f" {gramm(-unterschied)} zusätzlich vom Vorrat abgezogen, noch {gramm(bohne['vorrat_g'])}."
        bohne["bezuege"][nr] = neuer_bezug
        speichere_bohnen(nutzer_id(), bohnen)
        flash(meldung)
        return redirect(url_for("bohne_detail", name=bohne["name"]))

    return render_template("bezug_formular.html", fehler=[], werte=bezug_zu_formular(alter_bezug, bohne["name"]),
                           namen=[], kategorien=KATEGORIEN, bearbeiten=bearbeiten,
                                   ziele={bohne["name"]: rezept_text(bohne.get("roester_rezept"))})


@app.route("/bohne/<name>/bezug/<int:nr>/loeschen", methods=["POST"])
def bezug_loeschen(name, nr):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None or nr < 0 or nr >= len(bohne["bezuege"]):
        abort(404)
    bezug = bohne["bezuege"].pop(nr)
    # Nur wenn angehakt: Dosis zurück in den Vorrat (Bezug wurde nicht wirklich gemacht)
    meldung = "Bezug gelöscht."
    if request.form.get("zurueck") == "ja" and bohne.get("vorrat_g") is not None and bezug.get("dosis"):
        bohne["vorrat_g"] = bohne["vorrat_g"] + bezug["dosis"]
        meldung += f" {gramm(bezug['dosis'])} zurück in den Vorrat, jetzt {gramm(bohne['vorrat_g'])}."
    speichere_bohnen(nutzer_id(), bohnen)
    flash(meldung)
    return redirect(url_for("bohne_detail", name=bohne["name"]))


@app.route("/vorrat")
def vorrat():
    im_vorrat = []
    leer = []
    unbekannt = []
    for bohne in sorted(lade_bohnen(nutzer_id()), key=lambda b: b["name"].lower()):
        menge = bohne.get("vorrat_g")
        eintrag = {"name": bohne["name"], "menge": menge, "bezuege_uebrig": None}
        if menge is None:
            unbekannt.append(eintrag)
        elif menge <= 0:
            leer.append(eintrag)
        else:
            # Wie viele Bezüge reicht das noch? Gerechnet mit der Dosis vom letzten Bezug
            if bohne["bezuege"] and bohne["bezuege"][-1].get("dosis"):
                eintrag["bezuege_uebrig"] = int(menge // bohne["bezuege"][-1]["dosis"])
            im_vorrat.append(eintrag)
    return render_template("vorrat.html", im_vorrat=im_vorrat, leer=leer, unbekannt=unbekannt)


@app.route("/bohne/<name>/vorrat", methods=["POST"])
def vorrat_setzen(name):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen(nutzer_id())
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    fehler = []
    menge = zahl_lesen(request.form.get("menge", ""), "Vorrat", 0, 5000, fehler)
    if fehler:
        flash(fehler[0], "fehler")
    elif menge is None:
        flash("Bitte eine Menge in Gramm eingeben.", "fehler")
    else:
        if request.form.get("aktion") == "dazu":
            # Nachfüllen: neue Packung zum bisherigen Vorrat dazurechnen
            bisher = bohne.get("vorrat_g") or 0
            bohne["vorrat_g"] = bisher + menge
            flash(f"{bohne['name']} nachgefüllt: +{gramm(menge)}, jetzt {gramm(bohne['vorrat_g'])}.")
        else:
            # Korrigieren: die eingegebene Menge ist der neue Vorrat
            bohne["vorrat_g"] = menge
            flash(f"Vorrat von {bohne['name']} auf {gramm(menge)} korrigiert.")
        speichere_bohnen(nutzer_id(), bohnen)
    return redirect(url_for("vorrat"))


##### ===== MEIN SETUP =====


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if request.method == "POST":
        if not eingeloggt():
            return redirect(url_for("login"))
        erkenntnisse = request.form.get("erkenntnisse", "").strip()
        if len(erkenntnisse) > MAX_ERKENNTNISSE:
            flash(f"Meine Erkenntnisse: höchstens {MAX_ERKENNTNISSE} Zeichen "
                  f"(gerade {len(erkenntnisse)}). Bitte kürzen.", "fehler")
            return render_template("setup.html", setup=request.form, max_erkenntnisse=MAX_ERKENNTNISSE)
        neues_setup = {
            "maschine": request.form.get("maschine", "").strip()[:80],
            "muehle": request.form.get("muehle", "").strip()[:80],
            "erkenntnisse": erkenntnisse,
        }
        speichere_setup(nutzer_id(), neues_setup)
        flash("Dein Setup wurde gespeichert.")
        return redirect(url_for("setup"))
    return render_template("setup.html", setup=lade_setup(nutzer_id()), max_erkenntnisse=MAX_ERKENNTNISSE)


##### ===== DATENSCHUTZ =====


@app.route("/datenschutz")
def datenschutz():
    return render_template("datenschutz.html")


##### ===== BACKUP =====


@app.route("/backup")
def backup():
    # Nur wer den richtigen Token im Header mitschickt, bekommt die Daten.
    erwartet = os.environ.get("BACKUP_TOKEN", "")
    geschickt = request.headers.get("X-Backup-Token", "")
    if not erwartet or not hmac.compare_digest(geschickt, erwartet):
        abort(403)

    # Alle Nutzer mit Setup und Bohnen (ohne Passwort-Hashes)
    verbindung = verbinden()
    try:
        alle = verbindung.execute("SELECT id, name FROM nutzer ORDER BY id").fetchall()
    finally:
        verbindung.close()
    daten = []
    for zeile in alle:
        daten.append({
            "name": zeile["name"],
            "setup": lade_setup(zeile["id"]),
            "bohnen": lade_bohnen(zeile["id"]),
        })
    text = json.dumps(daten, ensure_ascii=False, indent=4)
    return Response(text, mimetype="application/json")


if __name__ == "__main__":
    app.run(debug=True)