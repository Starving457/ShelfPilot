from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def home():
    """Strona główna: trzy duże przyciski prowadzące do głównych części programu."""
    return render_template("home.html")


@app.route("/produkty")
def products_and_racks():
    """Produkty i regały: szukanie produktu, przypisywanie do regału, zawartość regału."""
    return render_template("placeholder.html", title="Produkty i regały")


@app.route("/inwentaryzacja")
def inventory():
    """Inwentaryzacja: liczenie grup (producent + kategoria), raport dnia i rozbieżności."""
    return render_template("placeholder.html", title="Inwentaryzacja")


@app.route("/zarzadzanie")
def management():
    """Zarządzanie: rzadkie czynności (producenci i kategorie, regały, aktualizacja z WAPRO)."""
    return render_template("placeholder.html", title="Zarządzanie")


if __name__ == "__main__":
    # debug=True pokazuje czytelne błędy i sam odświeża program po zmianie plików.
    # Na komputerze w biurze (etap C) ustawimy to inaczej.
    app.run(debug=True)