import pytest

from app import app


@pytest.fixture
def client():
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