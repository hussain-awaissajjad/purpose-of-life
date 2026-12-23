from pol.textnorm import normalize


def test_removes_harakat_and_tatweel():
    assert normalize("بِسۡمِ") == normalize("بسم")
    assert normalize("كـــتاب") == normalize("كتاب")


def test_arabic_and_urdu_spellings_meet():
    assert normalize("الله") == normalize("اللہ")
    assert normalize("رحمة") == normalize("رحمۃ")
    assert normalize("كيف") == normalize("کیف")


def test_alef_forms_become_plain_alef():
    assert normalize("أإآٱ") == "اااا"


def test_latin_is_lowercased_and_punctuation_removed():
    assert normalize("  Sirat-e-Mustaqeem   KYA hai?? ") == "sirat e mustaqeem kya hai"
    assert normalize("کیا؟ ہاں، ٹھیک۔") == "کیا ہاں ٹھیک"
