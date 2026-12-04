"""Filtre « jam session », détection des styles et dédoublonnage (spec, section 6)."""

from __future__ import annotations

import re
import unicodedata
from datetime import timedelta

from rapidfuzz import fuzz

from scraper.model import Event

INCLURE = ["jam", "boeuf", "scene ouverte", "open mic", "openmic", "sesilha", "cantada",
           "session irlandaise", "irish session", "bal trad ouvert", "impro collective"]
EXCLURE = ["jambon", "confiture", "jamboree scout", "slam uniquement", "stand-up", "humour"]
MOTS_RECHERCHE = ["jam", "jam session", "scène ouverte", "open mic", "session"]

# Style affiché -> mots qui le signalent dans le texte normalisé.
STYLES = {
    "jazz": ["jazz", "be-bop", "bebop", "swing"],
    "blues": ["blues"],
    "funk": ["funk"],
    "soul": ["soul"],
    "groove": ["groove"],
    "rock": ["rock"],
    "latin": ["latin", "latina", "salsa", "cumbia"],
    "brésil": ["bresil", "bresilien", "samba", "bossa", "choro"],
    "manouche": ["manouche", "django"],
    "trad": ["trad", "traditionnel", "folk"],
    "bluegrass": ["bluegrass"],
    "irlandais": ["irlandais", "irlandaise", "irish", "celtique"],
    "occitan": ["occitan", "occitane", "sesilha"],
    "hip-hop": ["hip-hop", "hip hop", "rap"],
    "électro": ["electro", "electronique"],
}


def normaliser(texte: str | None) -> str:
    """Minuscules, sans accents, ligatures dépliées (bœuf -> boeuf)."""
    if not texte:
        return ""
    texte = texte.lower().replace("œ", "oe").replace("æ", "ae")
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte)


def _motif(terme: str) -> re.Pattern:
    # Mot entier, pluriel en -s toléré : « jam » prend « jams » mais pas « jamais » ni « pyjama ».
    return re.compile(r"(?<![a-z0-9])" + re.escape(terme) + r"s?(?![a-z0-9])")


_INCLURE = [_motif(t) for t in INCLURE]
_EXCLURE = [_motif(t) for t in EXCLURE]


def garder(titre: str | None, description: str | None = None) -> bool:
    texte = normaliser(f"{titre or ''} {description or ''}")
    if any(m.search(texte) for m in _EXCLURE):
        return False
    return any(m.search(texte) for m in _INCLURE)


def detecter_styles(*textes: str | None) -> list[str]:
    texte = normaliser(" ".join(t for t in textes if t))
    trouves = [style for style, mots in STYLES.items()
               if any(_motif(normaliser(m)).search(texte) for m in mots)]
    return trouves or ["tous"]


def meme_lieu(a: str, b: str) -> bool:
    """token_set_ratio ≥ 85 sur des noms sans accents ni ponctuation (« (COMDT) » = « COMDT »)."""
    nettoyer = lambda t: re.sub(r"[^a-z0-9]+", " ", normaliser(t)).strip()  # noqa: E731
    return fuzz.token_set_ratio(nettoyer(a), nettoyer(b)) >= 85


def meme_evenement(a: Event, b: Event) -> bool:
    proches = abs(a.debut - b.debut) <= timedelta(minutes=30)
    return proches and meme_lieu(a.lieu, b.lieu)


def dedoublonner(evenements: list[Event]) -> list[Event]:
    """Garde, pour chaque groupe de doublons, l'événement qui a le plus de champs remplis."""
    gardes: list[Event] = []
    for ev in sorted(evenements, key=lambda e: e.debut):
        for i, deja in enumerate(gardes):
            if meme_evenement(ev, deja):
                if ev.champs_remplis() > deja.champs_remplis():
                    gardes[i] = ev
                break
        else:
            gardes.append(ev)
    return gardes


def detecter_type(*textes: str | None) -> str:
    texte = normaliser(" ".join(t for t in textes if t))
    if any(_motif(m).search(texte) for m in ["sesilha", "session irlandaise", "irish session",
                                               "bal trad ouvert", "session trad", "cantada"]):
        return "session_trad"
    if any(_motif(m).search(texte) for m in ["scene ouverte", "open mic", "openmic", "micro ouvert"]):
        return "scene_ouverte"
    return "jam"


# Les 37 communes de Toulouse Métropole (zone couverte par le site, spec section 1).
COMMUNES_METROPOLE = {
    "aigrefeuille", "aucamville", "aussonne", "balma", "beaupuy", "beauzelle", "blagnac", "brax",
    "bruguieres", "castelginest", "colomiers", "cornebarrieu", "cugnaux", "dremil-lafage",
    "fenouillet", "flourens", "fonbeauzard", "gagnac-sur-garonne", "gratentour", "l'union",
    "launaguet", "lespinasse", "mondonville", "mondouzil", "mons", "montrabe", "pibrac",
    "pin-balma", "quint-fonsegrives", "saint-alban", "saint-jean", "saint-jory",
    "saint-orens-de-gameville", "seilh", "toulouse", "tournefeuille", "villeneuve-tolosane",
}
_COMMUNE = re.compile(r"\b\d{5}\s+([^,\d]+)")


def dans_la_metropole(adresse: str | None) -> bool:
    """Lit la commune qui suit le code postal. Sans code postal lisible, on garde l'événement."""
    m = _COMMUNE.search(adresse or "")
    if not m:
        return True
    commune = re.sub(r"[\s-]+", "-", normaliser(m.group(1)).strip().replace("’", "'"))
    commune = re.sub(r"^st-", "saint-", commune)
    return commune in COMMUNES_METROPOLE


def nettoyer_lieu(lieu: str, adresse: str | None) -> str:
    """Certaines fiches OpenAgenda recopient l'adresse dans le nom du lieu."""
    if adresse and adresse in lieu and lieu.strip() != adresse.strip():
        return lieu.replace(adresse, "").strip(" ,-–")
    return lieu
