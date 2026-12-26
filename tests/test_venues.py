import pytest

from peersight import venues


def test_parses_full_profile():
    profile = venues.parse_venue_text(
        "Name: Example Conf 2026\n"
        "Page limit: 8\n"
        "Anonymous: yes\n"
        "Citation style: ACM\n"
        "Required sections: Introduction; Related Work; Ethics Statement\n"
        "Notes: Appendices do not count toward the limit.\n"
    )
    assert profile.name == "Example Conf 2026"
    assert profile.page_limit == 8
    assert profile.anonymous is True
    assert profile.citation_style == "ACM"
    assert profile.required_sections == [
        "Introduction",
        "Related Work",
        "Ethics Statement",
    ]
    assert "Appendices" in profile.notes


def test_minimal_profile_leaves_optional_fields_unset():
    profile = venues.parse_venue_text("Name: Workshop X\n")
    assert profile.page_limit is None
    assert profile.anonymous is None
    assert profile.required_sections == []


def test_missing_name_is_rejected():
    with pytest.raises(ValueError, match="Name"):
        venues.parse_venue_text("Page limit: 6\n")


@pytest.mark.parametrize("value", ["eight", "0", "-3"])
def test_bad_page_limit_is_rejected(value):
    with pytest.raises(ValueError, match="Page limit"):
        venues.parse_venue_text(f"Name: X\nPage limit: {value}\n")


def test_unknown_keys_and_comments_are_ignored():
    profile = venues.parse_venue_text("# comment\nName: X\nDeadline: soon\n")
    assert profile.name == "X"


def test_prompt_block_is_empty_without_profile():
    assert venues.venue_prompt_block(None) == ""


def test_prompt_block_lists_requirements():
    profile = venues.parse_venue_text(
        "Name: X\nPage limit: 6\nAnonymous: no\nRequired sections: Limitations\n"
    )
    block = venues.venue_prompt_block(profile)
    assert "Target venue: X" in block
    assert "Page limit: 6" in block
    assert "Double-blind review: no" in block
    assert "Required sections: Limitations" in block


def test_load_venue_file(tmp_path):
    path = tmp_path / "venue.txt"
    path.write_text("Name: From File\n", encoding="utf-8")
    assert venues.load_venue_file(str(path)).name == "From File"
