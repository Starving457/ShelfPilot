from services.inventory_service import list_groups


def search_groups(session, search_term):
    """Szuka grup inwentaryzacji (producent + kategoria) po słowach z wyszukiwarki.
    Każde słowo musi pasować do producenta albo kategorii grupy (wielkość liter nie ma znaczenia).
    Np. 'hikmicro' zwraca wszystkie kategorie producenta Hikmicro, a 'hikmicro lunety'
    tylko jego lunety. Zwraca listę GroupSummary (pustą, gdy nic nie pasuje albo wpisano puste pole)."""
    words = search_term.lower().split()
    if not words:
        return []

    matching = []
    for group in list_groups(session):
        text = f"{group.manufacturer} {group.category}".lower()
        if all(word in text for word in words):
            matching.append(group)

    return matching