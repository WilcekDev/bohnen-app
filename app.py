import hmac
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, abort, request, redirect, url_for, session
from datei import lade_bohnen, speichere_bohnen
from helfer import rangliste, bester_schnitt, finde_bohne, bewertung_schnitt
from formular import bohne_aus_formular, bohne_zu_formular, bezug_aus_formular, zahl_lesen, KATEGORIEN

load_dotenv(Path(__file__).parent / ".env")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY fehlt: Bitte eine .env-Datei anlegen (siehe README).")


##### ===== LOGIN =====


def eingeloggt():
    return session.get("eingeloggt") is True


@app.context_processor
def login_status_fuer_vorlagen():
    # Damit jede Vorlage {{ eingeloggt }} kennt
    return {"eingeloggt": eingeloggt()}


@app.route("/login", methods=["GET", "POST"])
def login():
    fehler = ""
    if request.method == "POST":
        eingabe = request.form.get("passwort", "")
        richtig = os.environ.get("BOHNEN_PASSWORT", "")
        if richtig != "" and hmac.compare_digest(eingabe.encode(), richtig.encode()):
            session["eingeloggt"] = True
            return redirect(url_for("startseite"))
        fehler = "Das Passwort stimmt nicht."
    return render_template("login.html", fehler=fehler)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("startseite"))


##### ===== SEITEN =====


@app.route("/")
def startseite():
    bewertete = []
    unbewertete = []
    for bohne in rangliste(lade_bohnen()):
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
        bohnen = lade_bohnen()
        neue_bohne, fehler = bohne_aus_formular(request.form, bohnen)
        if fehler:
            return render_template("bohne_formular.html", fehler=fehler, werte=request.form, bohne=None)
        bohnen.append(neue_bohne)
        speichere_bohnen(bohnen)
        return redirect(url_for("bohne_detail", name=neue_bohne["name"]))
    return render_template("bohne_formular.html", fehler=[], werte={}, bohne=None)


@app.route("/bohne/<name>")
def bohne_detail(name):
    bohne = finde_bohne(lade_bohnen(), name)
    if bohne is None:
        abort(404)
    bezuege = []
    for bezug in bohne["bezuege"]:
        bezuege.append({"bezug": bezug, "schnitt": bewertung_schnitt(bezug)})
    return render_template("detail.html", bohne=bohne, bezuege=bezuege)


@app.route("/bohne/<name>/loeschen", methods=["POST"])
def bohne_loeschen(name):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen()
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    bohnen.remove(bohne)
    speichere_bohnen(bohnen)
    return redirect(url_for("startseite"))


@app.route("/bohne/<name>/bearbeiten", methods=["GET", "POST"])
def bohne_bearbeiten(name):
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen()
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    if request.method == "POST":
        neue_daten, fehler = bohne_aus_formular(request.form, bohnen, alter_name=bohne["name"])
        if fehler:
            return render_template("bohne_formular.html", fehler=fehler, werte=request.form, bohne=bohne)
        neue_daten["bezuege"] = bohne["bezuege"]          # Bezüge behalten!
        stelle = bohnen.index(bohne)
        bohnen[stelle] = neue_daten                       # alte Bohne ersetzen
        speichere_bohnen(bohnen)
        return redirect(url_for("bohne_detail", name=neue_daten["name"]))
    return render_template("bohne_formular.html", fehler=[], werte=bohne_zu_formular(bohne), bohne=bohne)


@app.route("/bezug/neu", methods=["GET", "POST"])
def bezug_neu():
    if not eingeloggt():
        return redirect(url_for("login"))
    bohnen = lade_bohnen()
    namen = []
    for bohne in bohnen:
        namen.append(bohne["name"])
    namen = sorted(namen, key=str.lower)

    if request.method == "POST":
        bohne = finde_bohne(bohnen, request.form.get("bohne", ""))
        bezug, fehler = bezug_aus_formular(request.form)
        if bohne is None:
            fehler.insert(0, "Bohne: Bitte eine Bohne auswählen.")
        if fehler:
            return render_template("bezug_formular.html", fehler=fehler, werte=request.form,
                                   namen=namen, kategorien=KATEGORIEN)
        bohne["bezuege"].append(bezug)
        if bohne.get("vorrat_g") is not None:
            bohne["vorrat_g"] = max(0, bohne["vorrat_g"] - bezug["dosis"])
        speichere_bohnen(bohnen)
        return redirect(url_for("bohne_detail", name=bohne["name"]))

    werte = {"bohne": request.args.get("bohne", "")}
    return render_template("bezug_formular.html", fehler=[], werte=werte,
                           namen=namen, kategorien=KATEGORIEN)


@app.route("/vorrat")
def vorrat():
    im_vorrat = []
    leer = []
    unbekannt = []
    for bohne in sorted(lade_bohnen(), key=lambda b: b["name"].lower()):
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
    bohnen = lade_bohnen()
    bohne = finde_bohne(bohnen, name)
    if bohne is None:
        abort(404)
    fehler = []
    menge = zahl_lesen(request.form.get("menge", ""), "Vorrat", 0, 5000, fehler)
    if not fehler and menge is not None:
        if request.form.get("aktion") == "dazu":
            # Nachfüllen: neue Packung zum bisherigen Vorrat dazurechnen
            bisher = bohne.get("vorrat_g") or 0
            bohne["vorrat_g"] = bisher + menge
        else:
            # Korrigieren: die eingegebene Menge ist der neue Vorrat
            bohne["vorrat_g"] = menge
        speichere_bohnen(bohnen)
    return redirect(url_for("vorrat"))


if __name__ == "__main__":
    app.run(debug=True)