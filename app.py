from flask import Flask, abort, g, redirect, render_template, request, url_for

from database.db import SessionLocal
from services.approval_service import (
    find_suggestion_group,
    list_sure_groups,
    list_suggestion_summaries,
)
from services.classification_service import (
    approve_suggestions,
    confidence_of,
    reject_suggestions,
)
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


def _products_word(count):
    """Pomocnicza: poprawna polska forma słowa 'produkt' dla danej liczby."""
    if count == 1:
        return "produkt"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "produkty"
    return "produktów"


def _done_message(done, count):
    """Pomocnicza: tekst komunikatu po zatwierdzeniu lub odrzuceniu (None, gdy nie ma komunikatu).
    Komunikat składamy sami z kodu w adresie, żeby nikt nie mógł wstawić na stronę dowolnego tekstu."""
    if done == "approved":
        return f"Zatwierdzono: {count} {_products_word(count)}."
    if done == "rejected":
        return f"Odrzucono: {count} {_products_word(count)} (wrócą na listę do uzupełnienia)."
    if done == "nothing":
        return "Nic nie zaznaczono."
    return None


@app.route("/zarzadzanie")
def management():
    """Zarządzanie: rzadkie czynności (producenci i kategorie, regały, aktualizacja z WAPRO)."""
    session = get_session()
    waiting = sum(group.product_count for group in list_suggestion_summaries(session))
    return render_template("management.html", waiting=waiting)


@app.route("/zarzadzanie/sugestie")
def suggestions():
    """Lista grup podpowiedzi AI (producent + kategoria), które czekają na zatwierdzenie."""
    only_to_check = request.args.get("tylko_do_sprawdzenia") == "1"
    session = get_session()

    groups = list_suggestion_summaries(session, only_to_check=only_to_check)
    sure_products = sum(len(items) for _, _, items in list_sure_groups(session))

    return render_template(
        "suggestions.html",
        groups=groups,
        total=sum(group.product_count for group in groups),
        only_to_check=only_to_check,
        sure_products=sure_products,
        message=_done_message(request.args.get("done"), request.args.get("n", 0, type=int)),
    )


@app.route("/zarzadzanie/sugestie/grupa", methods=["GET", "POST"])
def suggestion_group():
    """Produkty jednej grupy podpowiedzi: zatwierdź albo odrzuć wszystkie lub zaznaczone.
    Grupa jest wskazana w adresie: ?producent=...&kategoria=..."""
    manufacturer = request.values.get("producent", "")
    category = request.values.get("kategoria", "")
    session = get_session()
    items = find_suggestion_group(session, manufacturer, category)

    if request.method == "POST":
        action = request.form.get("action")
        selected_ids = {int(value) for value in request.form.getlist("ids") if value.isdigit()}

        if action in ("approve_all", "reject_all"):
            chosen = items
        elif action in ("approve_selected", "reject_selected"):
            # Bierzemy tylko produkty z tej grupy, nawet gdyby ktoś wysłał obce numery
            chosen = [product for product in items if product.id in selected_ids]
        else:
            abort(400)

        if not chosen:
            done, count = "nothing", 0
        elif action.startswith("approve"):
            done, count = "approved", approve_suggestions(session, chosen)
        else:
            done, count = "rejected", reject_suggestions(session, chosen)

        if find_suggestion_group(session, manufacturer, category):
            return redirect(url_for(
                "suggestion_group", producent=manufacturer, kategoria=category, done=done, n=count
            ))
        return redirect(url_for("suggestions", done=done, n=count))

    # Pierwsza pisownia z bazy (np. "Vortex"), a nie to, co ktoś wpisał w adresie
    shown_manufacturer = items[0].suggested_manufacturer if items else manufacturer
    shown_category = items[0].suggested_category if items else category

    return render_template(
        "suggestion_group.html",
        manufacturer=shown_manufacturer,
        category=shown_category,
        rows=[{"product": product, "confidence": confidence_of(product)} for product in items],
        message=_done_message(request.args.get("done"), request.args.get("n", 0, type=int)),
    )


@app.route("/zarzadzanie/sugestie/pewne", methods=["GET", "POST"])
def suggestions_sure():
    """Zatwierdzanie naraz wszystkich grup, w których każdy produkt ma wysoką pewność AI.
    GET pokazuje, co zostanie zatwierdzone (z ostrzeżeniem), POST zatwierdza."""
    session = get_session()
    groups = list_sure_groups(session)
    products = [product for _, _, items in groups for product in items]

    if request.method == "POST":
        count = approve_suggestions(session, products) if products else 0
        return redirect(url_for("suggestions", done="approved", n=count))

    return render_template(
        "suggestions_sure.html",
        groups=[(manufacturer, category, len(items)) for manufacturer, category, items in groups],
        total=len(products),
    )


if __name__ == "__main__":
    # debug=True pokazuje czytelne błędy i sam odświeża program po zmianie plików.
    # Na komputerze w biurze (etap C) ustawimy to inaczej.
    app.run(debug=True)