import pytest

from app import app
from database.models import Product
from services.location_service import add_product_to_location, create_location


@pytest.fixture
def client(session, monkeypatch):
    """Klient testowy na tymczasowej bazie w pamięci (nie na prawdziwym shelfpilot.db)."""
    monkeypatch.setattr("app.SessionLocal", lambda: session)
    return app.test_client()


def test_home_page_opens(client):
    response = client.get("/")

    assert response.status_code == 200


def test_home_page_has_main_buttons(client):
    html = client.get("/").get_data(as_text=True)

    assert "Produkty i regały" in html
    assert "Inwentaryzacja" in html
    assert "Zarządzanie" in html


@pytest.mark.parametrize("url", ["/produkty", "/inwentaryzacja", "/zarzadzanie"])
def test_section_pages_open(client, url):
    response = client.get(url)

    assert response.status_code == 200


@pytest.mark.parametrize("url", ["/", "/produkty", "/inwentaryzacja", "/zarzadzanie"])
def test_every_page_has_link_to_home(client, url):
    html = client.get(url).get_data(as_text=True)

    assert 'href="/"' in html
    assert "Strona główna" in html


def test_section_page_shows_its_title(client):
    html = client.get("/inwentaryzacja").get_data(as_text=True)

    assert "<h1>Inwentaryzacja</h1>" in html


def test_unknown_page_returns_404(client):
    response = client.get("/nie-ma-takiej-strony")

    assert response.status_code == 404


# --- Ekran "Produkty i regały": wyszukiwarka ---


@pytest.fixture
def client_with_data(session, monkeypatch):
    """Klient testowy działający na tymczasowej bazie w pamięci (a nie na prawdziwym shelfpilot.db)."""
    monkeypatch.setattr("app.SessionLocal", lambda: session)

    vortex = Product(code="V1", ean="111", name="Diamondback 8x32", manufacturer="Vortex",
                     category="Lornetki", wapro_quantity=4)
    zeiss = Product(code="Z1", ean="222", name="Conquest 10x42", manufacturer="Zeiss",
                    category="Lornetki", wapro_quantity=2)
    lost = Product(code="L1", ean="333", name="Łuski testowe", wapro_quantity=1)
    session.add_all([vortex, zeiss, lost])
    session.commit()

    create_location(session, "A1")
    create_location(session, "B2")
    add_product_to_location(session, vortex, "A1")
    add_product_to_location(session, vortex, "B2")

    return app.test_client()


def test_products_page_without_search_shows_form_and_no_results(client):
    html = client.get("/produkty").get_data(as_text=True)

    assert 'name="q"' in html
    assert "Szukaj" in html
    assert "Znaleziono" not in html
    assert "Nic nie znaleziono" not in html


def test_products_search_shows_product_and_its_shelves(client_with_data):
    html = client_with_data.get("/produkty?q=Vortex").get_data(as_text=True)

    assert "Diamondback 8x32" in html
    assert "A1, B2" in html
    assert "Conquest" not in html


def test_products_search_shows_manufacturer_category_and_stock(client_with_data):
    html = client_with_data.get("/produkty?q=V1").get_data(as_text=True)

    assert "Vortex / Lornetki" in html
    assert "<td>4</td>" in html


def test_products_search_product_without_shelf(client_with_data):
    html = client_with_data.get("/produkty?q=Conquest").get_data(as_text=True)

    assert "brak regału" in html


def test_products_search_unclassified_product_shows_dashes(client_with_data):
    html = client_with_data.get("/produkty?q=L1").get_data(as_text=True)

    assert "- / -" in html


def test_products_search_no_results_message(client_with_data):
    html = client_with_data.get("/produkty?q=nieistnieje").get_data(as_text=True)

    assert "Nic nie znaleziono" in html


def test_products_search_empty_submit_asks_for_text(client_with_data):
    html = client_with_data.get("/produkty?q=").get_data(as_text=True)

    assert "Wpisz kod, EAN" in html
    assert "Diamondback" not in html


def test_products_search_ignores_polish_letter_case(client_with_data):
    html = client_with_data.get("/produkty?q=ŁUSKI").get_data(as_text=True)

    assert "Łuski testowe" in html


def test_products_search_keeps_the_typed_text_in_the_field(client_with_data):
    html = client_with_data.get("/produkty?q=Vortex").get_data(as_text=True)

    assert 'value="Vortex"' in html


def test_products_search_escapes_html_in_the_typed_text(client_with_data):
    html = client_with_data.get("/produkty?q=<script>").get_data(as_text=True)

    assert "<script>" not in html


def test_products_search_limits_number_of_results(session, monkeypatch):
    monkeypatch.setattr("app.SessionLocal", lambda: session)
    monkeypatch.setattr("app.MAX_RESULTS", 3)
    for i in range(5):
        session.add(Product(code=f"C{i}", name=f"Lornetka numer {i}", wapro_quantity=1))
    session.commit()

    html = app.test_client().get("/produkty?q=Lornetka").get_data(as_text=True)

    assert "Znaleziono 5 produktów, pokazuję pierwsze 3" in html
    assert html.count("Lornetka numer") == 3