
from flask import Flask, render_template, abort
from datei import lade_bohnen
from helfer import rangliste, bester_schnitt, finde_bohne, bewertung_schnitt

app = Flask(__name__)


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


@app.route("/bohne/<name>")
def bohne_detail(name):
    bohne = finde_bohne(lade_bohnen(), name)
    if bohne is None:
        abort(404)
    bezuege = []
    for bezug in bohne["bezuege"]:
        bezuege.append({"bezug": bezug, "schnitt": bewertung_schnitt(bezug)})
    return render_template("detail.html", bohne=bohne, bezuege=bezuege)


@app.route("/vorrat")
def vorrat():
    return "<h1>📦 Mein Vorrat</h1><p>Kommt bald!</p>"


if __name__ == "__main__":
    app.run(debug=True)