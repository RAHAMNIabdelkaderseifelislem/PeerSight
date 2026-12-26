import pytest

from peersight import language, prompts

FRENCH = (
    "Nous présentons une méthode pour l'analyse des données. Les résultats sont "
    "présentés dans la section suivante et le modèle est validé pour des jeux de données."
)
ENGLISH = (
    "We present a method for the analysis of data. The results are shown in the next "
    "section and the model is validated on several datasets."
)
ARABIC = "نقدم في هذه الورقة طريقة جديدة لتحليل البيانات والنتائج تظهر في القسم التالي"


def test_detects_each_language():
    assert language.detect_language(FRENCH) == "fr"
    assert language.detect_language(ENGLISH) == "en"
    assert language.detect_language(ARABIC) == "ar"


def test_empty_text_defaults_to_english():
    assert language.detect_language("") == "en"


def test_explicit_language_overrides_detection():
    assert language.resolve_language("en", FRENCH) == "en"
    assert language.resolve_language("auto", FRENCH) == "fr"


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError):
        language.resolve_language("de", ENGLISH)


def test_english_review_has_no_language_rule():
    assert language.language_instruction("en") == ""
    prompt = prompts.format_strict_review_prompt("Body.", "General Academic")
    assert "Write the body text" not in prompt


def test_french_review_prompt_asks_for_french_body_and_keeps_headers():
    rule = language.language_instruction("fr")
    prompt = prompts.format_strict_review_prompt(
        "Corps.", "General Academic", language_rule=rule
    )
    assert "in French" in prompt
    assert "## Summary" in prompt  # headers still in English
