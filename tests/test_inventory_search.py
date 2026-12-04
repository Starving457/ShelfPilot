from database.models import Product
from services.classification_service import set_product_attributes
from services.inventory_search import search_groups


def _make_classified(session, code, manufacturer, category, wapro_quantity=3):
    product = Product(code=code, name=f"Product {code}", wapro_quantity=wapro_quantity)
    session.add(product)
    session.commit()
    set_product_attributes(session, product, manufacturer, category)
    return product


def test_search_groups_by_manufacturer_returns_all_its_categories(session):
    _make_classified(session, "A", "Hikmicro", "Lunety termowizyjne")
    _make_classified(session, "B", "Hikmicro", "Monokulary")
    _make_classified(session, "C", "Vortex", "Lornetki")

    groups = search_groups(session, "hikmicro")

    assert [(g.manufacturer, g.category) for g in groups] == [
        ("Hikmicro", "Lunety termowizyjne"),
        ("Hikmicro", "Monokulary"),
    ]


def test_search_groups_by_category(session):
    _make_classified(session, "A", "Hikmicro", "Monokulary")
    _make_classified(session, "B", "Pard", "Monokulary")
    _make_classified(session, "C", "Vortex", "Lornetki")

    groups = search_groups(session, "monokulary")

    assert [g.manufacturer for g in groups] == ["Hikmicro", "Pard"]


def test_search_groups_manufacturer_and_category_together(session):
    _make_classified(session, "A", "Hikmicro", "Lunety termowizyjne")
    _make_classified(session, "B", "Hikmicro", "Monokulary")
    _make_classified(session, "C", "Pard", "Lunety termowizyjne")

    groups = search_groups(session, "hikmicro lunety")

    assert [(g.manufacturer, g.category) for g in groups] == [("Hikmicro", "Lunety termowizyjne")]


def test_search_groups_ignores_letter_case_including_polish_letters(session):
    _make_classified(session, "A", "Hikmicro", "Łuski i amunicja")

    assert len(search_groups(session, "HIKMICRO")) == 1
    assert len(search_groups(session, "łuski")) == 1
    assert len(search_groups(session, "ŁUSKI")) == 1


def test_search_groups_empty_search_returns_nothing(session):
    _make_classified(session, "A", "Hikmicro", "Monokulary")

    assert search_groups(session, "") == []
    assert search_groups(session, "   ") == []


def test_search_groups_no_match_returns_nothing(session):
    _make_classified(session, "A", "Hikmicro", "Monokulary")

    assert search_groups(session, "swarovski") == []


def test_search_groups_skips_groups_outside_rotation(session):
    _make_classified(session, "A", "Hikmicro", "Monokulary", wapro_quantity=0)

    assert search_groups(session, "hikmicro") == []