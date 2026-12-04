from datetime import date
from pathlib import Path

from scraper.filters import meme_lieu
from scraper.sources import metropole, taquin

FIX = Path(__file__).parent / "fixtures"


def test_taquin_lit_le_json_embarque_en_heure_de_paris():
    cands = taquin.analyser((FIX / "taquin.html").read_text(), date(2026, 12, 4), date(2027, 2, 2))
    assert len(cands) == 10
    fom = [c for c in cands if "FÔM" in c.event.titre][0]
    assert fom.event.debut.isoformat() == "2026-12-09T21:00:00+01:00"
    assert "mixité choisie" in fom.description


def test_metropole_lit_toutes_les_dates_du_calendrier():
    cands = metropole.lire_fiche((FIX / "metropole_sesilha.html").read_text(), "u")
    assert [c.event.debut.date() for c in cands] == [date(2026, 10, 16), date(2026, 12, 4)]
    assert cands[1].event.debut.hour == 18 and cands[1].event.debut.minute == 30


def test_meme_lieu_ignore_la_ponctuation():
    assert meme_lieu("COMDT", "Centre occitan des musiques et danses traditionnelles (COMDT)")
    assert not meme_lieu("Le Chorus", "Le Taquin")


def test_comdt_lit_le_flux_ical_en_heure_de_paris():
    from scraper.sources import comdt
    cands = comdt.analyser((FIX / "comdt.ics").read_bytes(), date(2026, 12, 4), date(2027, 2, 2))
    sesilhas = [c.event for c in cands if c.event.titre.upper() == "SESILHA"]
    assert [e.debut.isoformat() for e in sesilhas] == ["2026-12-04T18:30:00+01:00", "2027-01-08T18:30:00+01:00"]
    assert all(e.lieu == "COMDT" and e.source == "comdt" and e.confirme for e in sesilhas)
    # les journées entières (stages) sont ignorées
    assert not any(c.event.titre == "Polyphonies pyrénéennes" for c in cands)


def test_cantada_et_sesilha_passent_le_filtre():
    from scraper.filters import garder
    assert garder("CANTADA") and garder("SESILHA")
    assert not garder("Nawras Ibrahim Trio")
