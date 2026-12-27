import pytest

from number_parser import parse, parse_number
from tests import HUNDREDS_DIRECTORY, PERMUTATION_DIRECTORY, _test_files

LANG = "hi"


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("छब्बीस", 26),
        ("इकतीस", 31),
        ("एक सौ एक", 101),
        ("दो सौ छप्पन", 256),
        ("तीन सौ दो", 302),
        ("तीन सौ बयालीस", 342),
        ("चार सौ चौबीस", 424),
        ("छह सौ छियासठ", 666),
        ("एक लाख", 100000),
        ("चौदह लाख बत्तीस हज़ार पाँच सौ चौबीस", 1_432_524),
        ("एक अरब", 1_000_000_000),
        ("दो अरब चौदह करोड़ चौहत्तर लाख तिरासी हज़ार छह सौ सैंतालीस", 2_147_483_647),
    ],
)
def test_parse_number(expected, test_input):
    assert parse_number(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("तेरह जनवरी 1997 11:08", "13 जनवरी 1997 11:08"),
        ("मैें बीस साल का हूँ", "मैें 20 साल का हूँ"),
        ("एक दो तीन", "1 2 3"),
        ("उनका मासिक वेतन एक लाख है", "उनका मासिक वेतन 100000 है"),
        ("खेल शुरू किया जाय", "खेल शुरू किया जाय"),
    ],
)
def test_parse(expected, test_input):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("दो लाख।", "200000।"),
        ("दो सौ पाँच।", "205।"),
        ("पाँच सौ.", "500."),
        ("दो सौ पाँच, छह सौ।", "205, 600।"),
        ("आठ-नौ सौ", "8-900"),
        ("दो-तीन लाख", "2-300000"),
    ],
)
def test_parse_preserves_punctuation(text, expected):
    assert parse(text, LANG) == expected


def test_parse_number_rejects_sentence_punctuation():
    assert parse_number("दो लाख।", LANG) is None


def test_parse_number_till_hundred():
    _test_files(HUNDREDS_DIRECTORY, LANG)


def test_parse_number_permutations():
    _test_files(PERMUTATION_DIRECTORY, LANG)
