from database.models import Product
from services.product_service import search_products


def test_search_po_dokladnym_kodzie(session):
    produkt = Product(code="ABC123", ean="5901234567890", name="Lornetka Vortex", wapro_quantity=3)
    session.add(produkt)
    session.commit()

    wyniki = search_products(session, "ABC123")

    assert len(wyniki) == 1
    assert wyniki[0].name == "Lornetka Vortex"


def test_search_po_ean(session):
    produkt = Product(code="ABC123", ean="5901234567890", name="Lornetka Vortex", wapro_quantity=3)
    session.add(produkt)
    session.commit()

    wyniki = search_products(session, "5901234567890")

    assert len(wyniki) == 1
    assert wyniki[0].code == "ABC123"


def test_search_po_fragmencie_nazwy(session):
    produkt = Product(code="ABC123", ean="5901234567890", name="Vortex Diamondback Super Edition 8x32 pro", wapro_quantity=3)
    session.add(produkt)
    session.commit()

    wyniki = search_products(session, "8x32 Diamondback")

    assert len(wyniki) == 1
    assert wyniki[0].code == "ABC123"


def test_search_brak_wynikow(session):
    wyniki = search_products(session, "COSNIEISTNIEJACEGO")

    assert wyniki == []


def test_search_po_producencie(session):
    session.add(Product(code="A1", name="Model X 8x42", manufacturer="Vortex", category="Lornetki", wapro_quantity=1))
    session.add(Product(code="A2", name="Model Y 10x42", manufacturer="Zeiss", category="Lornetki", wapro_quantity=1))
    session.commit()

    wyniki = search_products(session, "Vortex")

    assert [p.code for p in wyniki] == ["A1"]


def test_search_po_kategorii(session):
    session.add(Product(code="A1", name="Model X", manufacturer="Vortex", category="Lornetki", wapro_quantity=1))
    session.add(Product(code="A2", name="Model Y", manufacturer="Vortex", category="Lunety celownicze", wapro_quantity=1))
    session.commit()

    wyniki = search_products(session, "Lunety")

    assert [p.code for p in wyniki] == ["A2"]


def test_search_producent_i_slowo_z_nazwy(session):
    session.add(Product(code="A1", name="Diamondback 8x32", manufacturer="Vortex", category="Lornetki", wapro_quantity=1))
    session.add(Product(code="A2", name="Viper 8x32", manufacturer="Vortex", category="Lornetki", wapro_quantity=1))
    session.add(Product(code="A3", name="Diamondback 8x32", manufacturer="Zeiss", category="Lornetki", wapro_quantity=1))
    session.commit()

    wyniki = search_products(session, "Vortex Diamondback")

    assert [p.code for p in wyniki] == ["A1"]


def test_search_dziala_dla_produktu_bez_producenta(session):
    session.add(Product(code="A1", name="Lornetka bez klasyfikacji", wapro_quantity=1))
    session.commit()

    wyniki = search_products(session, "Lornetka")

    assert [p.code for p in wyniki] == ["A1"]

def test_search_nie_rozroznia_wielkosci_polskich_liter(session):
    session.add(Product(code="A1", name="Łuski do przeładowywania", manufacturer="Lapua", category="Akcesoria", wapro_quantity=1))
    session.commit()

    assert [p.code for p in search_products(session, "łuski")] == ["A1"]
    assert [p.code for p in search_products(session, "Łuski")] == ["A1"]
    assert [p.code for p in search_products(session, "ŁUSKI")] == ["A1"]


def test_search_nie_rozroznia_wielkosci_liter_w_kodzie(session):
    session.add(Product(code="ABC123", name="Lornetka", wapro_quantity=1))
    session.commit()

    assert [p.code for p in search_products(session, "abc123")] == ["ABC123"]


def test_search_puste_pole_zwraca_pusta_liste(session):
    session.add(Product(code="A1", name="Lornetka", wapro_quantity=1))
    session.commit()

    assert search_products(session, "") == []
    assert search_products(session, "   ") == []