from database.models import Product


def _normalize(text):
    """Pomocnicza: zamienia tekst na małe litery (też polskie, np. Ł -> ł) i traktuje pusty tekst jak ''."""
    return (text or "").casefold()


def search_products(session, search_term):
    """Szuka produktów po dokładnym kodzie, dokładnym EAN, albo po słowach (w dowolnej kolejności).
    Każde słowo musi pasować do nazwy, producenta albo kategorii produktu.
    Wielkość liter nie ma znaczenia (też dla polskich liter: 'łuski' i 'Łuski' dają ten sam wynik).
    Puste pole wyszukiwania zwraca pustą listę. Zwraca listę pasujących produktów (może być pusta)."""

    term = _normalize(search_term).strip()
    if not term:
        return []

    # Pracujemy w Pythonie, bo SQLite nie rozróżnia wielkości polskich liter w wyszukiwaniu.
    # Dla kilku tysięcy produktów jest to wystarczająco szybkie.
    products = session.query(Product).all()

    # Najpierw sprawdzamy dokładne dopasowanie po kodzie lub EAN
    exact_matches = [
        p for p in products
        if _normalize(p.code) == term or _normalize(p.ean) == term
    ]

    if exact_matches:
        return exact_matches

    # Jeśli nic nie pasuje dokładnie, szukamy po słowach w nazwie, producencie i kategorii
    words = term.split()

    matches = []
    for product in products:
        text = " ".join(
            [_normalize(product.name), _normalize(product.manufacturer), _normalize(product.category)]
        )
        if all(word in text for word in words):
            matches.append(product)

    return matches