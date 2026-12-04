from dataclasses import dataclass

from services.classification_service import confidence_of, list_suggestion_groups


@dataclass
class SuggestionGroupSummary:
    """Jedna grupa podpowiedzi AI (producent + kategoria) do pokazania na liście."""

    manufacturer: str
    category: str
    product_count: int
    to_check_count: int  # ile produktów w grupie ma pewność inną niż wysoka


def count_levels(items):
    """Zwraca (liczba pewnych, liczba do sprawdzenia) dla listy produktów z podpowiedziami AI."""
    levels = [confidence_of(product) for product in items]
    sure = levels.count("high")
    return sure, len(levels) - sure


def list_suggestion_summaries(session, only_to_check=False):
    """Zwraca listę grup podpowiedzi (SuggestionGroupSummary), alfabetycznie.
    only_to_check=True zostawia tylko grupy, w których jest produkt bez wysokiej pewności."""
    summaries = []
    for manufacturer, category, items in list_suggestion_groups(session):
        _, to_check = count_levels(items)
        if only_to_check and to_check == 0:
            continue
        summaries.append(
            SuggestionGroupSummary(
                manufacturer=manufacturer,
                category=category,
                product_count=len(items),
                to_check_count=to_check,
            )
        )
    return summaries


def find_suggestion_group(session, manufacturer, category):
    """Zwraca produkty jednej grupy podpowiedzi (bez względu na wielkość liter w nazwach).
    Pusta lista, jeśli takiej grupy nie ma albo jest już rozpatrzona."""
    for group_manufacturer, group_category, items in list_suggestion_groups(session):
        if (
            group_manufacturer.lower() == manufacturer.lower()
            and group_category.lower() == category.lower()
        ):
            return items
    return []


def list_sure_groups(session):
    """Zwraca grupy (producent, kategoria, produkty), w których KAŻDY produkt ma wysoką pewność AI."""
    return [
        (manufacturer, category, items)
        for manufacturer, category, items in list_suggestion_groups(session)
        if count_levels(items)[1] == 0
    ]