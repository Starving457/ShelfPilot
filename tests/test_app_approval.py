import pytest

from app import app
from database.models import Product


def _suggested(session, code, manufacturer, category, source="ai-high", name=None):
    product = Product(
        code=code,
        name=name or f"Product {code}",
        wapro_quantity=2,
        suggested_manufacturer=manufacturer,
        suggested_category=category,
        suggested_source=source,
    )
    session.add(product)
    session.commit()
    return product


@pytest.fixture
def client(session, monkeypatch):
    """Klient testowy na tymczasowej bazie w pamięci (nie na prawdziwym shelfpilot.db)."""
    monkeypatch.setattr("app.SessionLocal", lambda: session)
    return app.test_client()


def _status_of(session, code):
    """Zwraca (review_status, producent, kategoria) produktu o danym kodzie, prosto z bazy."""
    session.expire_all()
    product = session.query(Product).filter(Product.code == code).one()
    return product.review_status, product.manufacturer, product.category


# --- Zarządzanie ---


def test_management_page_shows_number_of_waiting_suggestions(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Zeiss", "Lornetki")

    html = client.get("/zarzadzanie").get_data(as_text=True)

    assert "Zatwierdzanie podpowiedzi AI" in html
    assert "2 do sprawdzenia" in html


def test_management_page_when_nothing_waits(client):
    html = client.get("/zarzadzanie").get_data(as_text=True)

    assert "nic nie czeka" in html


# --- Lista grup ---


def test_suggestions_page_lists_groups(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki")
    _suggested(session, "C", "Zeiss", "Luneta")

    html = client.get("/zarzadzanie/sugestie").get_data(as_text=True)

    assert "Vortex" in html
    assert "Zeiss" in html
    assert "Czeka: 3 produktów w 2 grupach" in html


def test_suggestions_page_when_nothing_waits(client):
    html = client.get("/zarzadzanie/sugestie").get_data(as_text=True)

    assert "Nie ma podpowiedzi AI do rozpatrzenia" in html


def test_suggestions_page_only_to_check_filter(client, session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Zeiss", "Lornetki", "ai-low")

    html = client.get("/zarzadzanie/sugestie?tylko_do_sprawdzenia=1").get_data(as_text=True)

    assert "Zeiss" in html
    assert "Vortex" not in html


def test_suggestions_page_offers_sure_groups_button_only_when_there_are_any(client, session):
    _suggested(session, "A", "Zeiss", "Lornetki", "ai-low")
    html = client.get("/zarzadzanie/sugestie").get_data(as_text=True)
    assert "Zatwierdź grupy z wysoką pewnością" not in html

    _suggested(session, "B", "Vortex", "Lornetki", "ai-high")
    html = client.get("/zarzadzanie/sugestie").get_data(as_text=True)
    assert "Zatwierdź grupy z wysoką pewnością AI (1)" in html


def test_suggestions_page_shows_message_after_action(client):
    html = client.get("/zarzadzanie/sugestie?done=approved&n=5").get_data(as_text=True)

    assert "Zatwierdzono: 5 produktów." in html


def test_suggestions_page_ignores_unknown_message_codes(client):
    html = client.get("/zarzadzanie/sugestie?done=<b>hack</b>&n=5").get_data(as_text=True)

    assert "hack" not in html


def test_suggestions_message_uses_correct_polish_word_form(client):
    assert "Zatwierdzono: 1 produkt." in client.get("/zarzadzanie/sugestie?done=approved&n=1").get_data(as_text=True)
    assert "Zatwierdzono: 3 produkty." in client.get("/zarzadzanie/sugestie?done=approved&n=3").get_data(as_text=True)
    assert "Zatwierdzono: 12 produktów." in client.get("/zarzadzanie/sugestie?done=approved&n=12").get_data(as_text=True)
    assert "Zatwierdzono: 22 produkty." in client.get("/zarzadzanie/sugestie?done=approved&n=22").get_data(as_text=True)


# --- Jedna grupa ---


def test_group_page_shows_products_and_confidence(client, session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high", name="Diamondback 8x32")
    _suggested(session, "B", "Vortex", "Lornetki", "ai-low", name="Viper 10x42")

    html = client.get("/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki").get_data(as_text=True)

    assert "Diamondback 8x32" in html
    assert "Viper 10x42" in html
    assert "wysoka" in html
    assert "niska" in html


def test_group_page_for_unknown_group_says_it_is_resolved(client):
    html = client.get("/zarzadzanie/sugestie/grupa?producent=Nikt&kategoria=Nic").get_data(as_text=True)

    assert "Ta grupa jest już rozpatrzona" in html


def test_group_page_works_for_names_with_special_characters(client, session):
    _suggested(session, "A", "K&F Concept", "Akcesoria foto / wideo")

    html = client.get(
        "/zarzadzanie/sugestie/grupa?producent=K%26F+Concept&kategoria=Akcesoria+foto+%2F+wideo"
    ).get_data(as_text=True)

    assert "Product A" in html


def test_approve_all_in_group(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki")
    _suggested(session, "C", "Zeiss", "Lornetki")

    response = client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_all"},
    )

    assert response.status_code == 302
    assert _status_of(session, "A") == ("confirmed", "Vortex", "Lornetki")
    assert _status_of(session, "B") == ("confirmed", "Vortex", "Lornetki")
    assert _status_of(session, "C")[0] != "confirmed"


def test_after_approving_whole_group_user_returns_to_list_with_message(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")

    response = client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_all"},
        follow_redirects=True,
    )
    html = response.get_data(as_text=True)

    assert "Zatwierdzono: 1 produkt." in html
    assert "Nie ma podpowiedzi AI do rozpatrzenia" in html


def test_approve_selected_only_changes_selected_products(client, session):
    a = _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki")

    client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_selected", "ids": [str(a.id)]},
    )

    assert _status_of(session, "A")[0] == "confirmed"
    assert _status_of(session, "B")[0] != "confirmed"


def test_after_partial_approval_user_stays_in_group(client, session):
    a = _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki", name="Reszta grupy")

    html = client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_selected", "ids": [str(a.id)]},
        follow_redirects=True,
    ).get_data(as_text=True)

    assert "Zatwierdzono: 1 produkt." in html
    assert "Reszta grupy" in html


def test_reject_selected_clears_only_their_suggestions(client, session):
    a = _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki")

    client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "reject_selected", "ids": [str(a.id)]},
    )

    session.expire_all()
    rejected = session.query(Product).filter(Product.code == "A").one()
    kept = session.query(Product).filter(Product.code == "B").one()
    assert rejected.suggested_manufacturer is None
    assert rejected.review_status != "confirmed"
    assert kept.suggested_manufacturer == "Vortex"


def test_reject_all_in_group(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")
    _suggested(session, "B", "Vortex", "Lornetki")

    client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "reject_all"},
    )

    session.expire_all()
    assert session.query(Product).filter(Product.suggested_manufacturer.isnot(None)).count() == 0


def test_action_with_nothing_selected_changes_nothing(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")

    html = client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_selected"},
        follow_redirects=True,
    ).get_data(as_text=True)

    assert "Nic nie zaznaczono" in html
    assert _status_of(session, "A")[0] != "confirmed"


def test_selected_ids_from_other_groups_are_ignored(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")
    zeiss = _suggested(session, "B", "Zeiss", "Lornetki")

    client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "approve_selected", "ids": [str(zeiss.id)]},
    )

    assert _status_of(session, "B")[0] != "confirmed"


def test_unknown_action_returns_400(client, session):
    _suggested(session, "A", "Vortex", "Lornetki")

    response = client.post(
        "/zarzadzanie/sugestie/grupa?producent=Vortex&kategoria=Lornetki",
        data={"action": "delete_everything"},
    )

    assert response.status_code == 400
    assert _status_of(session, "A")[0] != "confirmed"


# --- Grupy z wysoką pewnością ---


def test_sure_page_shows_warning_and_groups(client, session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Zeiss", "Lornetki", "ai-low")

    html = client.get("/zarzadzanie/sugestie/pewne").get_data(as_text=True)

    assert "wysoka pewność to ocena AI, a nie gwarancja" in html
    assert "Vortex" in html
    assert "Zeiss" not in html


def test_sure_page_get_does_not_approve_anything(client, session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")

    client.get("/zarzadzanie/sugestie/pewne")

    assert _status_of(session, "A")[0] != "confirmed"


def test_sure_page_post_approves_only_fully_sure_groups(client, session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Zeiss", "Lornetki", "ai-high")
    _suggested(session, "C", "Zeiss", "Lornetki", "ai-medium")

    response = client.post("/zarzadzanie/sugestie/pewne")

    assert response.status_code == 302
    assert _status_of(session, "A")[0] == "confirmed"
    assert _status_of(session, "B")[0] != "confirmed"
    assert _status_of(session, "C")[0] != "confirmed"


def test_sure_page_when_no_sure_groups(client, session):
    _suggested(session, "A", "Zeiss", "Lornetki", "ai-low")

    html = client.get("/zarzadzanie/sugestie/pewne").get_data(as_text=True)

    assert "Nie ma grup, w których wszystkie podpowiedzi mają wysoką pewność" in html


# --- Po zatwierdzeniu wyszukiwarka widzi producenta ---


def test_product_search_finds_product_by_manufacturer_after_approval(client, session):
    _suggested(session, "A", "Hikmicro", "Monokulary", name="Model bez marki w nazwie")
    client.post(
        "/zarzadzanie/sugestie/grupa?producent=Hikmicro&kategoria=Monokulary",
        data={"action": "approve_all"},
    )

    html = client.get("/produkty?q=hikmicro").get_data(as_text=True)

    assert "Model bez marki w nazwie" in html
    assert "Hikmicro / Monokulary" in html