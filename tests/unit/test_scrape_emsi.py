import pytest
from pathlib import Path

from scripts.scrape_emsi import PageText, allowed_url, write_corpus


def test_page_text_omits_navigation_and_scripts():
    parser = PageText()
    parser.feed("<html><title>EMSI</title><nav>Menu</nav><script>x()</script><h1>Formations</h1><p>Génie informatique</p></html>")
    assert parser.title == "EMSI"
    assert "Formations" in parser.text
    assert "Génie informatique" in parser.text
    assert "Menu" not in parser.text
    assert "x()" not in parser.text


def test_allowed_url_restricts_scheme_and_host():
    assert allowed_url("https://emsi.ma/campus/")
    assert allowed_url("https://www.emsi.ma/campus/")
    assert not allowed_url("http://emsi.ma/")
    assert not allowed_url("https://emsi.ma.example.org/")
    assert not allowed_url("https://example.org/")


def test_write_corpus_replaces_file_with_jsonl(tmp_path: Path):
    output = tmp_path / "nested" / "corpus.jsonl"
    write_corpus([{"title": "École", "text": "Données"}], output)
    assert output.read_text(encoding="utf-8").strip() == '{"title": "École", "text": "Données"}'


def test_write_corpus_rejects_empty_input_and_preserves_previous(tmp_path: Path):
    output = tmp_path / "corpus.jsonl"
    output.write_text("previous\n", encoding="utf-8")
    try:
        write_corpus([], output)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected empty corpus to be rejected")
    assert output.read_text(encoding="utf-8") == "previous\n"


# ---------- Réseau simulé : aucun accès à emsi.ma pendant les tests ----------

import requests  # noqa: E402

from scripts import scrape_emsi  # noqa: E402


class FakeResponse:
    def __init__(self, status=200, text="", headers=None, url="https://emsi.ma/"):
        self.status_code, self.text, self.url = status, text, url
        self.headers = headers or {"Content-Type": "text/html; charset=utf-8"}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


class FakeSession:
    def __init__(self, routes):
        self.routes, self.headers, self.requested = routes, {}, []

    def get(self, url, timeout, allow_redirects):
        self.requested.append(url)
        response = self.routes[url]
        if isinstance(response, Exception):
            raise response
        response.url = url
        return response


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(scrape_emsi.time, "sleep", lambda _s: None)


def test_request_official_follows_safe_redirect():
    session = FakeSession({
        "https://emsi.ma/a": FakeResponse(301, headers={"Location": "/b"}),
        "https://emsi.ma/b": FakeResponse(200, "ok"),
    })
    assert scrape_emsi.request_official(session, "https://emsi.ma/a").text == "ok"


def test_request_official_blocks_redirect_to_other_domain():
    session = FakeSession({"https://emsi.ma/a": FakeResponse(302, headers={"Location": "https://evil.example.org/"})})
    with pytest.raises(ValueError, match="hors du domaine"):
        scrape_emsi.request_official(session, "https://emsi.ma/a")


def test_request_official_rejects_redirect_loops_and_missing_location():
    loop = FakeSession({"https://emsi.ma/a": FakeResponse(302, headers={"Location": "/a"})})
    with pytest.raises(requests.TooManyRedirects):
        scrape_emsi.request_official(loop, "https://emsi.ma/a")
    nowhere = FakeSession({"https://emsi.ma/a": FakeResponse(302, headers={})})
    with pytest.raises(requests.HTTPError):
        scrape_emsi.request_official(nowhere, "https://emsi.ma/a")


def test_request_official_honours_robots_txt():
    from urllib.robotparser import RobotFileParser

    robots = RobotFileParser()
    robots.parse(["User-agent: *", "Disallow: /prive/"])
    session = FakeSession({"https://emsi.ma/prive/x": FakeResponse(200, "secret")})
    with pytest.raises(PermissionError):
        scrape_emsi.request_official(session, "https://emsi.ma/prive/x", robots)
    assert session.requested == []  # la page interdite n'est jamais requêtée


def _install_fake_site(monkeypatch, missing=(), broken=()):
    page = "<html><title>Page EMSI</title><h1>Titre</h1><p>Contenu utile</p></html>"
    routes = {"https://emsi.ma/robots.txt": FakeResponse(200, "User-agent: *\nAllow: /")}
    for category, url in scrape_emsi.SEED_URLS.items():
        if category in missing:
            routes[url] = FakeResponse(200, "<html><nav>Menu</nav></html>")
        elif category in broken:
            routes[url] = requests.ConnectionError("réseau coupé")
        else:
            routes[url] = FakeResponse(200, page)
    session = FakeSession(routes)
    monkeypatch.setattr(scrape_emsi.requests, "Session", lambda: session)
    return session


def test_collect_builds_documents_with_metadata(monkeypatch):
    _install_fake_site(monkeypatch)
    documents = scrape_emsi.collect()
    assert len(documents) == len(scrape_emsi.SEED_URLS)
    first = documents[0]
    assert first["title"] == "Page EMSI" and "Contenu utile" in first["text"]
    assert first["url"].startswith("https://emsi.ma/") and first["collected_at"]
    assert len({d["document_id"] for d in documents}) == len(documents)


def test_collect_refuses_incomplete_corpus(monkeypatch):
    _install_fake_site(monkeypatch, broken={"campus"})
    with pytest.raises(RuntimeError, match="Collecte incomplète"):
        scrape_emsi.collect()


def test_collect_skips_empty_pages(monkeypatch):
    _install_fake_site(monkeypatch, missing={"frais"})
    assert "frais" not in {d["category"] for d in scrape_emsi.collect()}


def test_collect_ignores_non_html(monkeypatch):
    session = _install_fake_site(monkeypatch)
    session.routes["https://emsi.ma/frais-et-financement/"] = FakeResponse(200, "%PDF", {"Content-Type": "application/pdf"})
    assert "frais" not in {d["category"] for d in scrape_emsi.collect()}


def test_main_collects_then_writes_corpus(monkeypatch):
    _install_fake_site(monkeypatch)
    written = []
    # write_corpus est remplacé : le vrai corpus data/emsi/ n'est jamais touché par les tests.
    monkeypatch.setattr(scrape_emsi, "write_corpus", lambda documents: written.append(documents))
    scrape_emsi.main()
    assert len(written) == 1 and len(written[0]) == len(scrape_emsi.SEED_URLS)
