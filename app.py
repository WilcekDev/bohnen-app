
from flask import Flask, render_template, abort, request, redirect, url_for
from datei import lade_bohnen, speichere_bohnen
from helfer import rangliste, bester_schnitt, finde_bohne, bewertung_schnitt
from formular import bohne_aus_formular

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


@app.route("/bohne/neu", methods=["GET", "POST"])
def bohne_neu():
    if request.method == "POST":
        bohnen = lade_bohnen()
        neue_bohne, fehler = bohne_aus_formular(request.form, bohnen)
        if fehler:
            return render_template("bohne_neu.html", fehler=fehler, werte=request.form)
        bohnen.append(neue_bohne)
        speichere_bohnen(bohnen)
        return redirect(url_for("bohne_detail", name=neue_bohne["name"]))
    return render_template("bohne_neu.html", fehler=[], werte={})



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
    bohnen = lade_bohnen()                 # 1. laden und auffangen
    bohne = finde_bohne(bohnen, name)      # 2. in DIESER Liste suchen
    if bohne is None:                      #    nicht gefunden?
        abort(404)                         #    → 404
    bohnen.remove(bohne)                   # 3. aus der Liste entfernen
    speichere_bohnen(bohnen)               # 4. in die Datei schreiben
    return redirect(url_for("startseite")) # 5. zurück zur Rangliste


@app.route("/vorrat")
def vorrat():
    return "<h1>📦 Mein Vorrat</h1><p>Kommt bald!</p>"


if __name__ == "__main__":
    app.run(debug=True)