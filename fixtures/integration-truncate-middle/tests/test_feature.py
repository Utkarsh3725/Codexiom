"""Feature tests for click.utils.truncate_middle (independent of the reference patch)."""

import pytest


def truncate_middle(text, max_length):
    """Resolve the function lazily so each test fails individually if it is missing."""
    import click.utils

    return click.utils.truncate_middle(text, max_length)


def test_short_text_is_returned_unchanged():
    assert truncate_middle("hello", 10) == "hello"


def test_text_equal_to_max_length_is_unchanged():
    assert truncate_middle("hello", 5) == "hello"


def test_empty_text_is_unchanged_for_valid_max_length():
    assert truncate_middle("", 3) == ""


def test_result_is_exactly_max_length_when_truncated():
    text = "abcdefghijklmnopqrstuvwxyz"
    for max_length in range(3, len(text)):
        assert len(truncate_middle(text, max_length)) == max_length


def test_five_kept_characters_split_three_and_two():
    # max_length=8 keeps 5 chars: 3 leading, 2 trailing.
    assert truncate_middle("abcdefghij", 8) == "abc...ij"


def test_odd_extra_character_goes_to_leading_part():
    # max_length=8 keeps 5 chars (odd), so leading gets 3 and trailing gets 2.
    assert truncate_middle("abcdefghi", 8) == "abc...hi"


def test_even_kept_count_example():
    # max_length=7 keeps 4 chars: 2 leading, 2 trailing.
    assert truncate_middle("abcdefghij", 7) == "ab...ij"


def test_minimum_length_returns_only_ellipsis():
    assert truncate_middle("abcdef", 3) == "..."


def test_length_four_keeps_one_leading_character():
    assert truncate_middle("abcdef", 4) == "a..."


def test_non_ascii_counts_code_points():
    text = "héllo wörld ünïcode"
    result = truncate_middle(text, 9)
    assert len(result) == 9
    assert result.count("...") == 1
    assert result.startswith(text[:3])
    assert result.endswith(text[-3:])


def test_max_length_below_three_raises_value_error():
    with pytest.raises(ValueError):
        truncate_middle("abcdef", 2)


def test_max_length_below_three_raises_even_for_short_text():
    with pytest.raises(ValueError):
        truncate_middle("ab", 0)


def test_negative_max_length_raises_value_error():
    with pytest.raises(ValueError):
        truncate_middle("abc", -1)


def test_function_is_public_in_click_utils():
    import click.utils

    assert callable(getattr(click.utils, "truncate_middle", None))
