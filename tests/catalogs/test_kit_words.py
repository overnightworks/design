import pytest

from design import words


def test_text_gives_the_sentence_of_a_marked_kit_word_without_its_markers():
    """LANG-25."""
    assert words.text("en", "seatRefusal.notKnownYes") == (
        "An agent is here. You can join once you have said yes to agents in your account."
    )


def test_message_refuses_the_marked_kit_word_so_a_host_sends_its_reason_code():
    """LANG-26."""
    with pytest.raises(TypeError, match="marked"):
        words.message("seatRefusal.notKnownYes")


def test_message_gives_the_token_of_the_plain_seat_refusal_word():
    """LANG-26."""
    assert words.message("seatRefusal.agentsUnavailable") == {"key": "seatRefusal.agentsUnavailable", "values": {}}
