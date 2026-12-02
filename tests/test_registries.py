"""Offline tests for the registry layer: parsing, matching and safe refresh. No network."""
import pytest

from clinicguard import registries
from clinicguard.registries import Registry, match_key, parse_moh_rows, refresh

URL = registries.MOH_CATEGORIES["hospital"]

# rows as pdfplumber returns them from the ministry PDF (title, header, then data with wrapped cells)
PDF_ROWS = [
    ["SAĞLIK TURİZMİ YETKİ BELGESİ ALMAYA HAK KAZANAN SAĞLIK TESİSLERİ\n(İSİMLER ALFABETİK SIRADADIR.)",
     None, None, None, None, None],
    ["SIRA\nNO", "İL", "SAĞLIK TESİSİ ADI", "SAĞLIK TESİSİ TÜRÜ", "ADRES", "TELEFON"],
    ["3", "Adana", "Özel Acıbadem Adana Hastanesi", "Özel Hastane", "Döşeme Mahallesi\nSeyhan/Adana", "0 322 455 44 44"],
    ["234", "İstanbul", "Özel Acıbadem Maslak Hastanesi", "Özel Hastane", "Büyükdere Cad.\nSarıyer", "444 55 44"],
    ["235", "İstanbul", "Özel Acıbadem\nHastanesi", "Özel Hastane", "Adres", "444"],
    ["236", "İstanbul", "Özel Memorial Şişli Hastanesi", "Özel Hastane", "Şişli", "444 7 888"],
    ["237", "İstanbul", "Dr. Elif Genç Muayenehanesi", "Muayenehane", "Kadıköy", "0 216"],
]


@pytest.fixture
def reg(tmp_path):
    r = Registry(tmp_path / "reg.db")
    r.replace_category("moh_health_tourism", "hospital", parse_moh_rows(PDF_ROWS, "hospital", URL, 0))
    return r


def test_match_key_ignores_generic_words_and_turkish_letters():
    assert match_key("Özel Acıbadem Maslak Hastanesi") == match_key("Acibadem Maslak Hospital") == "acibadem maslak"
    assert match_key("Dr. Elif Genç Muayenehanesi") == "elif genc"


def test_parse_skips_title_and_header_and_joins_wrapped_cells():
    entries = parse_moh_rows(PDF_ROWS, "hospital", URL, 0)
    assert [e["name"] for e in entries][:2] == ["Özel Acıbadem Adana Hastanesi", "Özel Acıbadem Maslak Hastanesi"]
    assert entries[0]["address"] == "Döşeme Mahallesi Seyhan/Adana" and entries[2]["name"] == "Özel Acıbadem Hastanesi"
    assert entries[0]["external_id"] == parse_moh_rows(PDF_ROWS, "hospital", URL, 99)[0]["external_id"]


def test_lookup_exact_and_with_city_in_the_name(reg):
    for q in ("Acibadem Maslak Hospital", "Acıbadem Maslak Hospital, Istanbul"):
        hits = reg.lookup(q)
        assert len(hits) == 1 and hits[0]["name"] == "Özel Acıbadem Maslak Hastanesi"
        assert hits[0]["score"] == 1.0  # the entry's own city is not an extra word
        assert hits[0]["url"] == URL and hits[0]["valid_until"] is None


def test_partial_and_typo_matches_score_below_one(reg):
    assert reg.lookup("Acibadem Maslk")[0]["score"] < 1.0
    assert reg.lookup("Elif")[0]["score"] < 1.0  # one shared word of 'Elif Genç' is only a possible match


def test_lookup_tolerates_typos(reg):
    assert reg.lookup("Acibadem Maslk")[0]["name"] == "Özel Acıbadem Maslak Hastanesi"


def test_lone_shared_brand_word_is_not_a_match(reg):
    # 'Özel Acıbadem Hastanesi' has one distinctive word; it must not confirm 'Acibadem Maslak'
    assert all(h["name"] != "Özel Acıbadem Hastanesi" for h in reg.lookup("Acibadem Maslak"))


def test_brand_only_query_is_ambiguous(reg):
    hits = reg.lookup("Acıbadem")
    assert len(hits) == 3 and sum(h["score"] == 1.0 for h in hits) > 1  # several 1.0 hits: not verifiable
    assert [h["name"] for h in reg.lookup("Acıbadem", city="Adana")] == ["Özel Acıbadem Adana Hastanesi"]


def test_city_filter_handles_dotted_i(reg):
    assert reg.lookup("Memorial Sisli", city="Istanbul")[0]["name"] == "Özel Memorial Şişli Hastanesi"
    assert reg.lookup("Memorial Sisli", city="Adana") == []


def test_unknown_clinic_has_no_hits(reg):
    assert reg.lookup("Totally Fake Clinic Istanbul") == []


def test_refresh_replaces_rows_and_keeps_them_when_a_list_breaks(tmp_path, monkeypatch):
    monkeypatch.setattr(registries, "MIN_ROWS", {k: 2 for k in registries.MIN_ROWS})
    r = Registry(tmp_path / "reg.db")

    def good(category, client):
        return category

    written = refresh(r, client=object(), fetch=good, to_rows=lambda _: PDF_ROWS)
    assert set(written) == {f"moh_health_tourism/{c}" for c in registries.MOH_CATEGORIES}
    before = r.counts()

    def broken(category, client):
        if category == "hospital":
            raise ValueError("not a PDF")
        return category

    written = refresh(r, client=object(), fetch=broken, to_rows=lambda _: PDF_ROWS[:3])  # 1 data row: too short
    assert written == {} and r.counts() == before
