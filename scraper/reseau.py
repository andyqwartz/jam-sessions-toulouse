"""Client HTTP poli (spec, section 1.2) : une requête à la fois par domaine, 1 s de pause,
User-Agent explicite, robots.txt lu avant tout scraping HTML."""

from __future__ import annotations

import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

DEPOT = "https://github.com/andyqwartz/jam-sessions-toulouse"
USER_AGENT = f"jam-sessions-toulouse/1.0 (+{DEPOT})"
PAUSE = 1.0
DELAI = 30


class InterditParRobots(Exception):
    pass


_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT
_derniere: dict[str, float] = {}
_robots: dict[str, RobotFileParser] = {}


def _attendre(domaine: str) -> None:
    ecart = time.monotonic() - _derniere.get(domaine, 0.0)
    if ecart < PAUSE:
        time.sleep(PAUSE - ecart)
    _derniere[domaine] = time.monotonic()


def verifier_robots(url: str) -> None:
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in _robots:
        rp = RobotFileParser()
        _attendre(parts.netloc)
        r = _session.get(base + "/robots.txt", timeout=DELAI)
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        _robots[base] = rp
    if not _robots[base].can_fetch(USER_AGENT, url):
        raise InterditParRobots(url)


def get(url: str, *, params=None, headers=None, html: bool = False) -> requests.Response:
    """GET poli. html=True impose la vérification de robots.txt."""
    if html:
        verifier_robots(requests.Request("GET", url, params=params).prepare().url)
    _attendre(urlsplit(url).netloc)
    r = _session.get(url, params=params, headers=headers, timeout=DELAI)
    r.raise_for_status()
    return r
