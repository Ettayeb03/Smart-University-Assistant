"""Collecte les pages publiques autorisées du site officiel EMSI."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "data" / "emsi" / "emsi_rag_documents.jsonl"
BASE_URL = "https://emsi.ma/"
ROBOTS_URL = urljoin(BASE_URL, "robots.txt")
USER_AGENT = "SmartUniversityAssistantBot/1.0 (+https://emsi.ma/)"
REQUEST_TIMEOUT = 20
REQUEST_DELAY_SECONDS = 1.5
MAX_PAGES = 40

SEED_URLS = {
    "presentation": "https://emsi.ma/lemsi/",
    "campus": "https://emsi.ma/campus/",
    "contact": "https://emsi.ma/contact/",
    "candidature": "https://emsi.ma/candidature/",
    "cursus": "https://emsi.ma/cursus-des-etudes/",
    "frais": "https://emsi.ma/frais-et-financement/",
    "formations": "https://emsi.ma/ingenierie-informatique-et-reseaux/",
    "formation_genie_electrique": "https://emsi.ma/genie-electrique-et-systemes-intelligents/",
    "formation_automatisme": "https://emsi.ma/ingenierie-automatisme-et-informatique-industrielle/",
    "formation_genie_civil": "https://emsi.ma/genie-civil-batiments-et-travaux-publics-btp/",
    "formation_genie_industriel": "https://emsi.ma/genie-industriel/",
    "formation_genie_financier": "https://emsi.ma/genie-financier/",
}


class PageText(HTMLParser):
    """Extrait le texte utile et le titre d'une page HTML."""

    IGNORED_TAGS = {"script", "style", "noscript", "svg", "header", "nav", "footer"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ignored_depth = 0
        self.title_depth = 0
        self.in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.IGNORED_TAGS:
            self.ignored_depth += 1
        if tag == "title":
            self.in_title = True
        if tag in {"p", "br", "li", "h1", "h2", "h3", "h4", "section", "article"}:
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.IGNORED_TAGS and self.ignored_depth:
            self.ignored_depth -= 1
        if tag == "title":
            self.in_title = False
        if tag in {"p", "br", "li", "h1", "h2", "h3", "h4", "section", "article"}:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if not self.ignored_depth:
            self.text_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join(" ".join(self.title_parts).split())

    @property
    def text(self) -> str:
        lines = [re.sub(r"\s+", " ", line).strip() for line in "".join(self.text_parts).splitlines()]
        return "\n".join(line for line in lines if line)


def get_robots(session: requests.Session) -> RobotFileParser:
    response = request_official(session, ROBOTS_URL)
    response.raise_for_status()
    parser = RobotFileParser(ROBOTS_URL)
    parser.parse(response.text.splitlines())
    return parser


def allowed_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in {"emsi.ma", "www.emsi.ma"}


def request_official(
    session: requests.Session,
    url: str,
    robots: RobotFileParser | None = None,
) -> requests.Response:
    """Fetch a same-domain URL without following unchecked redirects."""
    target = url
    for redirect_number in range(4):
        if not allowed_url(target):
            raise ValueError(f"URL hors du domaine autorisé : {target}")
        if robots and not robots.can_fetch(USER_AGENT, target):
            raise PermissionError(f"URL interdite par robots.txt : {target}")
        if redirect_number:
            time.sleep(REQUEST_DELAY_SECONDS)
        response = session.get(
            target,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
        if response.status_code not in {301, 302, 303, 307, 308}:
            return response
        location = response.headers.get("Location")
        if not location:
            response.raise_for_status()
            raise requests.HTTPError(f"Redirection sans cible pour {target}")
        target = urljoin(target, location)
    raise requests.TooManyRedirects(f"Trop de redirections pour {url}")


def collect() -> list[dict[str, str]]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html"})
    robots = get_robots(session)
    documents: list[dict[str, str]] = []
    visited: set[str] = set()

    for category, seed_url in SEED_URLS.items():
        url = seed_url
        if not allowed_url(url) or not robots.can_fetch(USER_AGENT, url):
            print(f"URL ignorée par les règles robots.txt : {url}")
            continue
        if url in visited or len(visited) >= MAX_PAGES:
            continue
        visited.add(url)
        if len(visited) > 1:
            time.sleep(REQUEST_DELAY_SECONDS)
        try:
            response = request_official(session, url, robots)
            response.raise_for_status()
            if "text/html" not in response.headers.get("Content-Type", ""):
                print(f"Contenu non HTML ignoré : {url}")
                continue
            parser = PageText()
            parser.feed(response.text)
            text = parser.text.strip()
            if not text:
                print(f"Page sans texte exploitable : {url}")
                continue
            canonical_url = response.url
            if not allowed_url(canonical_url):
                print(f"Redirection hors domaine ignorée : {canonical_url}")
                continue
            page_title = parser.title or category.replace("_", " ").title()
            document_id = hashlib.sha256(canonical_url.encode("utf-8")).hexdigest()[:16]
            documents.append({
                "document_id": document_id,
                "title": page_title,
                "category": category,
                "text": text,
                "url": canonical_url,
                "collected_at": datetime.now(ZoneInfo("Africa/Casablanca")).date().isoformat(),
            })
        except requests.RequestException as exc:
            print(f"Échec HTTP pour {url} : {exc}")

    required = {"presentation", "campus", "contact", "candidature", "cursus", "formations"}
    collected_categories = {doc["category"] for doc in documents}
    missing = required - collected_categories
    if missing:
        raise RuntimeError(
            "Collecte incomplète (" + ", ".join(sorted(missing)) + "); corpus existant conservé."
        )
    return documents


def write_corpus(documents: list[dict[str, str]], output_path: Path = OUTPUT_PATH) -> None:
    if not documents:
        raise ValueError("Aucun document EMSI reçu; corpus existant conservé.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=output_path.parent,
            prefix=f".{output_path.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            for document in documents:
                handle.write(json.dumps(document, ensure_ascii=False) + "\n")
        temp_path.replace(output_path)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


def main() -> None:
    documents = collect()
    write_corpus(documents)
    print(f"Pages EMSI enregistrées : {len(documents)} dans {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
