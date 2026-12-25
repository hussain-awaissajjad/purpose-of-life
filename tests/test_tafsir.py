import json

import pytest

from pol.tafsir import (
    Edition,
    TafsirError,
    TafsirStore,
    build,
    group_identical,
    parse_surah_file,
)


def test_parse_both_file_shapes_and_skip_empty_ayat():
    rows = [{"surah": 112, "ayah": 1, "text": "one"}, {"surah": 112, "ayah": 2, "text": " "}]
    assert parse_surah_file(json.dumps(rows).encode(), 112) == {1: "one"}
    wrapped = json.dumps({"ayahs": rows}).encode()
    assert parse_surah_file(wrapped, 112) == {1: "one"}


def test_wrong_surah_in_file_is_an_error():
    rows = [{"surah": 113, "ayah": 1, "text": "x"}]
    with pytest.raises(TafsirError, match="contains surah 113"):
        parse_surah_file(json.dumps(rows).encode(), 112)


def test_one_passage_covering_several_ayat_is_stored_once():
    texts = {"Q112:1": "whole", "Q112:2": "whole", "Q113:1": "own", "Q114:1": "whole"}
    assert group_identical(texts) == [
        {"covers": ["Q112:1", "Q112:2", "Q114:1"], "text": "whole"},
        {"covers": ["Q113:1"], "text": "own"},
    ]


def fake_fetch(url: str) -> bytes:
    surah = int(url.rsplit("/", 1)[1].split(".")[0])
    rows = [{"surah": surah, "ayah": a, "text": "same" if surah == 112 else f"t{a}"}
            for a in range(1, 3)]
    return json.dumps(rows).encode()


def test_build_records_sources_missing_ayat_and_lookup():
    ed = Edition("x-test", "Test Tafsir", "A Scholar", "en", "short")
    lib = build(fake_fetch, [ed], {112: 2, 113: 3})
    e = lib["editions"][0]
    assert len(e["files"]) == 2 and all(len(f["sha256"]) == 64 for f in e["files"])
    assert e["missing"] == ["Q113:3"]
    store = TafsirStore(lib)
    [t] = store.for_ayah("Q112:2")
    assert t["text"] == "same" and t["covers"] == ["Q112:1", "Q112:2"]
    assert t["scholar"] == "A Scholar"
    assert store.for_ayah("Q113:3") == []
    assert store.text("x-test", "Q113:2") == ("t2", ["Q113:2"])
