from database.models import Product
from services.approval_service import (
    count_levels,
    find_suggestion_group,
    list_sure_groups,
    list_suggestion_summaries,
)


def _suggested(session, code, manufacturer, category, source="ai-high"):
    product = Product(
        code=code,
        name=f"Product {code}",
        wapro_quantity=2,
        suggested_manufacturer=manufacturer,
        suggested_category=category,
        suggested_source=source,
    )
    session.add(product)
    session.commit()
    return product


def test_count_levels_splits_sure_and_to_check(session):
    items = [
        _suggested(session, "A", "Vortex", "Lornetki", "ai-high"),
        _suggested(session, "B", "Vortex", "Lornetki", "ai-medium"),
        _suggested(session, "C", "Vortex", "Lornetki", "ai-low"),
    ]

    assert count_levels(items) == (1, 2)


def test_count_levels_empty_list(session):
    assert count_levels([]) == (0, 0)


def test_summaries_list_groups_with_counts(session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Vortex", "Lornetki", "ai-medium")
    _suggested(session, "C", "Zeiss", "Lornetki", "ai-high")

    summaries = list_suggestion_summaries(session)

    assert [(s.manufacturer, s.category, s.product_count, s.to_check_count) for s in summaries] == [
        ("Vortex", "Lornetki", 2, 1),
        ("Zeiss", "Lornetki", 1, 0),
    ]


def test_summaries_only_to_check_hides_fully_sure_groups(session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Zeiss", "Lornetki", "ai-low")

    summaries = list_suggestion_summaries(session, only_to_check=True)

    assert [s.manufacturer for s in summaries] == ["Zeiss"]


def test_summaries_empty_when_nothing_waits(session):
    assert list_suggestion_summaries(session) == []


def test_find_group_ignores_letter_case(session):
    _suggested(session, "A", "Vortex", "Lornetki")

    items = find_suggestion_group(session, "VORTEX", "lornetki")

    assert [p.code for p in items] == ["A"]


def test_find_group_returns_empty_list_for_unknown_group(session):
    _suggested(session, "A", "Vortex", "Lornetki")

    assert find_suggestion_group(session, "Zeiss", "Lornetki") == []


def test_sure_groups_contain_only_groups_where_everything_is_high(session):
    _suggested(session, "A", "Vortex", "Lornetki", "ai-high")
    _suggested(session, "B", "Zeiss", "Lornetki", "ai-high")
    _suggested(session, "C", "Zeiss", "Lornetki", "ai-medium")
    _suggested(session, "D", "Sony", "Kamery", "ai-high")

    groups = list_sure_groups(session)

    assert [(m, c, [p.code for p in items]) for m, c, items in groups] == [
        ("Sony", "Kamery", ["D"]),
        ("Vortex", "Lornetki", ["A"]),
    ]