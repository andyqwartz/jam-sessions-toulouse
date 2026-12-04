"""Ce que chaque source renvoie à run.py : un événement brut et son texte, avant filtrage."""

from dataclasses import dataclass

from scraper.model import Event


@dataclass
class Candidat:
    event: Event
    description: str = ""
