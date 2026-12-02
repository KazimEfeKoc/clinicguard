"""Offline tests for Poland's RPWDL register (G4). A tiny ZIP in memory stands in for the 35 MB download."""
import io
import zipfile

from clinicguard import agent, registries
from clinicguard.registries import Registry, parse_pl_zip

Z_HEAD = ('"ID Księgi";"ID ZOZ";"Regon";"Rodzaj działalności";"Nazwa";"Teryt";"Teryt opis";"Ulica";"Budynek";'
          '"Lokal";"Kod pocztowy";"Miejscowość";"Telefon";"Email";"Strona WWW";"Kod SIMC";"Kod ulicy";'
          '"Data rozpoczęcia działalności";"Data zakończenia działalności"')
P_HEAD = ('"ID Księgi";"NIP";"REGON";"Numer księgi rejestrowej";"Data wykreślenia z rejestru";"Nazwa";'
          '"Miejscowość";"Ulica";"Budynek";"Telefon";"Data zakończenia działalności"')


def z_row(book, zoz, name, city, end="NULL"):
    return f'"{book}";"{zoz}";"1";"3";"{name}";"1";"x";"Ulica";"1";"1";"00-001";"{city}";"1";"e";"NULL";"1";"1";"2000-01-01";"{end}"'


def p_row(book, name, city, deleted="NULL"):
    return f'"{book}";"1";"1";"1";"{deleted}";"{name}";"{city}";"Ulica";"1";"1";"NULL"'


def make_zip(z_rows, p_rows):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("zaklady.csv", "﻿" + "\n".join([Z_HEAD, *z_rows]))
        z.writestr("podmioty.csv", "﻿" + "\n".join([P_HEAD, *p_rows]))
    return buf.getvalue()


DATA = make_zip([z_row(1, 10, "Klinika Estetyczna Nova Sp. z o.o.", "WARSZAWA"),
                 z_row(2, 20, "Old Closed Clinic", "Kraków", end="2020-01-01")],
                [p_row(1, "Klinika Estetyczna Nova Sp. z o.o.", "Warszawa"),
                 p_row(3, "Struck Off Clinic", "Gdańsk", deleted="2021-05-05")])


def test_parse_keeps_only_active_rows():
    parsed = parse_pl_zip(DATA, 0)
    assert [e["name"] for e in parsed["pl_establishment"]] == ["Klinika Estetyczna Nova Sp. z o.o."]
    assert [e["name"] for e in parsed["pl_provider"]] == ["Klinika Estetyczna Nova Sp. z o.o."]
    e = parsed["pl_establishment"][0]
    assert e["source"] == "pl_rpwdl" and e["city"] == "Warszawa" and e["url"] == registries.PL_DATASET
    assert e["name_key"] == "estetyczna nova"  # legal form and facility words dropped


def _registry(tmp_path, monkeypatch):
    reg = Registry(tmp_path / "reg.db")
    for cat, rows in parse_pl_zip(DATA, 0).items():
        reg.replace_category("pl_rpwdl", cat, rows)
    reg.replace_category("moh_health_tourism", "hospital", [{
        "source": "moh_health_tourism", "external_id": "t1", "category": "hospital", "name": "Nova Hastanesi",
        "name_key": "nova", "city": "İstanbul", "facility_type": "Özel Hastane", "address": "", "phone": "",
        "url": "https://shgmturizmdb.saglik.gov.tr/x", "fetched_at": 0}])
    monkeypatch.setattr(registries, "DB_PATH", str(tmp_path / "reg.db"))
    monkeypatch.setattr(registries, "lookup", lambda n, c=None, s=None: reg.lookup(n, c, source=s))
    return reg


def test_lookup_filters_by_source(tmp_path, monkeypatch):
    reg = _registry(tmp_path, monkeypatch)
    assert {h["source"] for h in reg.lookup("Nova", source="pl_rpwdl")} == {"pl_rpwdl"}
    assert {h["source"] for h in reg.lookup("Nova", source="moh_health_tourism")} == {"moh_health_tourism"}


def test_poland_location_verifies_from_rpwdl_with_attribution(tmp_path, monkeypatch):
    _registry(tmp_path, monkeypatch)
    f = agent._registry_finding("Klinika Estetyczna Nova", "Warsaw, Poland")
    assert f is None  # city filter is exact: "Warsaw" is not "Warszawa"
    f = agent._registry_finding("Klinika Estetyczna Nova", "Warszawa, Poland")
    assert f and f["status"] == "verified" and f["source_urls"] == [registries.PL_DATASET]
    assert "RPWDL" in f["detail"] and "CC BY 4.0" in f["detail"]  # listed as provider and establishment: one hit
    assert agent._registry_finding("Klinika Estetyczna Nova", "Poland")["check"] == "clinic_license"


def test_other_countries_use_no_registry(tmp_path, monkeypatch):
    _registry(tmp_path, monkeypatch)
    assert agent._registry_finding("Klinika Estetyczna Nova", "Berlin, Germany") is None
    assert agent._registry_scope("Kraków, Polska") == ("pl_rpwdl", "krakow")
    assert agent._registry_scope("") == ("moh_health_tourism", None)


def test_refresh_pl_keeps_old_rows_when_the_download_is_short(tmp_path, monkeypatch):
    reg = Registry(tmp_path / "r.db")
    monkeypatch.setattr(registries, "PL_MIN_ROWS", 1)
    assert registries.refresh_pl(reg, client=None, fetch=lambda: DATA) == {
        "pl_rpwdl/pl_establishment": 1, "pl_rpwdl/pl_provider": 1}
    monkeypatch.setattr(registries, "PL_MIN_ROWS", 5)
    assert registries.refresh_pl(reg, client=None, fetch=lambda: DATA) == {}
    assert reg.counts() == {"pl_rpwdl/pl_establishment": 1, "pl_rpwdl/pl_provider": 1}


def test_polish_letters_normalise():
    from clinicguard.store import entity_key
    assert entity_key("Łódź") == entity_key("Lodz") == "lodz"
    assert agent._registry_scope("Łódź, Polska") == ("pl_rpwdl", "lodz")
