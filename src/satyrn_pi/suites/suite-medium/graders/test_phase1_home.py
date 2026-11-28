"""Phase 1 of the Medium suite: the home page.

Re-earned from the pinned source at `0e4a9b68`, keeping its module and test names because
`expected.json` names them. Nothing here reaches the data module: a phase-1 workspace has
none, and pytest imports a module during collection, before any selector applies.
"""

from turbohtml import parse

from _contract import TAGLINE, _has_html5_doctype, _normalized_text, client


def test_home_still_returns_200_and_tagline():
    response = client.get("/")
    assert response.status_code == 200
    assert TAGLINE in response.text


def test_home_has_html5_doctype():
    document = parse(client.get("/").text)
    assert _has_html5_doctype(document)


def test_home_html_element_declares_english_language():
    document = parse(client.get("/").text)
    html = document.select_one("html")
    assert html is not None and html.attr("lang").casefold() == "en"


def test_home_still_has_navigation_links():
    body = client.get("/").text
    document = parse(body)
    assert "AgentClinic" in body
    assert any(
        link.attr("href") == "/" and _normalized_text(link).casefold() == "home"
        for link in document.select("a")
    )
    assert any(
        link.attr("href") == "/complaints"
        and _normalized_text(link).casefold() == "complaints"
        for link in document.select("a")
    )
