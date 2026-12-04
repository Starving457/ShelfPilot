from flask import Flask, g, render_template, request

from database.db import SessionLocal
from services.location_service import get_product_locations
from services.product_service import search_products

app = Flask(__name__)

# Tyle wyników pokazujemy naraz (żeby strona nie robiła się ogromna)
MAX_RESULTS = 100


def get_session():
    """Zwraca sesję bazy dla bieżącego zapytania (jedna sesja na jedno wejście na stronę)."""
    if "session" not in g:
        g.session = SessionLocal()
    return g.session


@app.teardown_appcontext
def close_session(error):
    """Po obsłużeniu zapytania zamyka sesję bazy."""
    session = g.pop("session", None)
    if session is not None:
        session.close()


@app.route("/")
def home():
    """Strona główna: trzy duże przyciski prowadzące do głównych części programu."""
    return render_template("home.html")


@app.route("/produkty")
def products_and_racks():
    """Produkty i regały: szukanie produktu (kod, EAN, nazwa, producent, kategoria)
    i pokazanie, na których regałach leży. Szukane słowa przychodzą w adresie jako ?q=..."""
    query = request.args.get("q", "").strip()

    rows = []
    total = 0
    if query:
        session = get_session()
        found = search_products(session, query)
        total = len(found)
        for product in found[:MAX_RESULTS]:
            codes = [loc.code for loc in get_product_locations(session, product)]
            rows.append({"product": product, "locations": codes})

    return render_template(
        "products.html",
        query=query,
        searched="q" in request.args,
        rows=rows,
        total=total,
        max_results=MAX_RESULTS,
    )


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