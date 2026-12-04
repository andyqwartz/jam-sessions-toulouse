from datetime import date, datetime

from scraper.filters import dedoublonner, detecter_styles, garder
from scraper.model import TZ, Event
from scraper.recurring import fusionner, generer, pleines_lunes


def ev(lieu, h, m=0, **kw):
    return Event(titre=kw.pop("titre", "Jam"), debut=datetime(2026, 12, 9, h, m, tzinfo=TZ),
                 lieu=lieu, source=kw.pop("source", "test"), **kw)


def test_filtre_garde_les_jams():
    assert garder("Collectif FÔM - JAM #4")
    assert garder("Soirée", "Grande scène ouverte à tous")
    assert garder("Le bœuf du lundi")
    assert garder("Open Irish Session", "session irlandaise au pub")


def test_filtre_ecarte_faux_positifs():
    assert not garder("Soirée de Noël", "on n'a jamais vu ça")
    assert not garder("Atelier pyjama")
    assert not garder("Jambon party")
    assert not garder("Scène ouverte", "plateau d'humour")


def test_styles():
    assert detecter_styles("Jam blues et funk") == ["blues", "funk"]
    assert detecter_styles("Sesilha occitane") == ["occitan"]
    assert detecter_styles("Soirée ouverte") == ["tous"]


def test_dedoublonnage_garde_le_plus_complet():
    a = ev("Le Taquin", 21)
    b = ev("Taquin (Le)", 21, 15, prix="gratuit", url="https://x")
    c = ev("Le Chorus", 21)
    res = dedoublonner([a, b, c])
    assert len(res) == 2 and b in res and c in res


def test_sesilha_premier_vendredi():
    sesilhas = [e for e in generer(date(2026, 12, 1), 60) if e.lieu == "COMDT"]
    assert [e.debut.date() for e in sesilhas] == [date(2026, 12, 4), date(2027, 1, 1)]
    assert all(e.debut.hour == 18 and e.debut.minute == 30 and not e.confirme for e in sesilhas)
    assert sesilhas[0].debut.utcoffset().total_seconds() == 3600


def test_pleine_lune_hors_saison():
    assert pleines_lunes(date(2027, 7, 1), date(2027, 9, 15)) == []
    assert len(pleines_lunes(date(2026, 12, 1), date(2026, 12, 31))) == 1


def test_fusion_remplace_la_recurrence():
    reel = Event(titre="Jam #4", debut=datetime(2026, 12, 9, 21, tzinfo=TZ),
                 lieu="Taquin", source="taquin")
    recs = generer(date(2026, 12, 1), 31)
    fusion = fusionner([reel], recs)
    du_9 = [e for e in fusion if e.debut.date() == date(2026, 12, 9) and "Taquin" in e.lieu]
    assert du_9 == [reel]


def test_canoniser_lieux():
    from scraper.recurring import canoniser_lieux
    e = Event(titre="Sesilha", debut=datetime(2026, 12, 4, 18, 30, tzinfo=TZ),
              lieu="Centre occitan des musiques et danses traditionnelles (COMDT)", source="metropole")
    canoniser_lieux([e])
    assert e.lieu == "COMDT" and e.adresse.startswith("5 rue du Pont de Tounis")
