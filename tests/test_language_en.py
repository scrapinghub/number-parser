import pytest

from number_parser import parse, parse_number
from tests import (
    HUNDREDS_DIRECTORY,
    ORDINALS_DIRECTORY,
    ORDINALS_PERMUTATION_DIRECTORY,
    PERMUTATION_DIRECTORY,
    _test_files,
)

LANG = "en"


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("eleven", 11),
        ("nineteen", 19),
        ("hundred", 100),
        ("one hundred and forty two", 142),
        ("thousand", 1_000),
        ("two thousand and nineteen", 2_019),
        ("million", 1_000_000),
        ("two million three thousand and nineteen", 2_003_019),
        ("two million twenty three thousand and forty nine", 2_023_049),
        ("two million three thousand nine hundred and eighty four", 2_003_984),
        ("billion", 1_000_000_000),
        ("three billion", 3_000_000_000),
        ("three million", 3_000_000),
        (
            "one hundred twenty three million four hundred fifty six thousand seven hundred \
            and eighty nine",
            123_456_789,
        ),
        ("nineteen billion and nineteen", 19_000_000_019),
        ("five hundred and one thousand", 501_000),
        ("thirty and six hundred", None),
    ],
)
def test_parse_number(expected, test_input):
    assert parse_number(test_input, LANG) == expected


@pytest.mark.parametrize(
    "test_input",
    ["five and", "one hundred and ", "twenty-", "five and -"],
)
def test_parse_number_rejects_trailing_separators(test_input):
    assert parse_number(test_input, LANG) is None


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("100000", 100_000),
        ("1 2", None),
        ("twenty 1", None),
        ("12341252352314", 12_341_252_352_314),
    ],
)
def test_parse_number_digits(expected, test_input):
    assert parse_number(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        (
            "twenty-five cows, twelve chickens and one hundred twenty five kg of potatoes.",
            "25 cows, 12 chickens and 125 kg of potatoes.",
        ),
        ("I have eight cows", "I have 8 cows"),
        (
            "I have eight cows three bulls and seven hundred and twelve million dollars ",
            "I have 8 cows 3 bulls and 712000000 dollars",
        ),
        ("They just won seventy-five thousand dollars", "They just won 75000 dollars"),
        (
            "I have eight cows. I don't have eighteen cows",
            "I have 8 cows. I don't have 18 cows",
        ),
        ("thirty-four cows = thirty four cows", "34 cows = 34 cows"),
        ("thirty       four       cows = thirty four cows", "34 cows = 34 cows"),
        (
            "the     sun      is     hundred     and   twelve       km     away.",
            "the     sun      is     112 km     away.",
        ),
        ("thirty and six hundred", "30 and 600"),
        ("two hundred and thirty and six", "230 and 6"),
    ],
)
def test_parse_basic_sentences(expected, test_input):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("five and", "5 and"),
        ("one hundred and.", "100 and."),
        ("twenty-", "20-"),
        ("five and -", "5 and -"),
        ("five and - cows", "5 and - cows"),
        ("five  AND - cows", "5  AND - cows"),
    ],
)
def test_parse_preserves_trailing_separators(test_input, expected):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("one two three four twenty five.", "1 2 3 4 25."),
        ("one two three four twenty, five.", "1 2 3 4 20, 5."),
        ("three twenty seven.", "3 27."),
    ],
)
def test_parse_ambiguity_in_separators(expected, test_input):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("one, two, three,", "1, 2, 3,"),
        ("one , two , three ,", "1 , 2 , 3 ,"),
        ("fifty one . sixty two . seventy three .", "51 . 62 . 73 ."),
        ("one hundred five. two thousand eight .", "105. 2008 ."),
    ],
)
def test_parse_separators_and_spacing(expected, test_input):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "expected"),
    [
        ("two thousand thousand", "2000 1000"),
        ("two thousand million", "2000000000"),
        ("two thousand two million", "2002000000"),
        ("two thousand, two million", "2000, 2000000"),
        ("two hundred thousand", "200000"),
        ("two thousand hundred", "2100"),
        ("two hundred hundred", "200 100"),
        ("billion twenty three million", "1023000000"),
        ("million million", "1000000 1000000"),
        ("one hundred thousand thousand", "100000 1000"),
    ],
)
def test_parse_ambiguity_in_multipliers(expected, test_input):
    assert parse(test_input, LANG) == expected


@pytest.mark.parametrize(
    ("test_input", "types", "expected"),
    [
        (
            "First day, the Twenty  First and one hundred and second",
            {"cardinal"},
            "First day, the Twenty  First and one hundred and second",
        ),
        (
            "two and thirty seven coats, the twenty first",
            {"cardinal"},
            "2 and 37 coats, the twenty first",
        ),
        (
            "two and thirty seven coats, the twenty first",
            {"ordinal"},
            "two and thirty seven coats, the 21st",
        ),
        (
            "two and thirty seven coats, the twenty first",
            set(),
            "two and thirty seven coats, the twenty first",
        ),
        ("wait one second", {"cardinal"}, "wait 1 second"),
        ("wait one second", {"ordinal"}, "wait one 2nd"),
        ("two and twenty first", {"cardinal"}, "2 and twenty first"),
        ("two and twenty first", {"ordinal"}, "two and 21st"),
        ("two and twenty first", None, "2 and 21st"),
        ("two third prizes", None, "2 3rd prizes"),
        ("a second chance", None, "a 2nd chance"),
    ],
)
def test_parse_types(test_input, types, expected):
    assert parse(test_input, LANG, types=types) == expected


def test_parse_unknown_type():
    with pytest.raises(ValueError):  # noqa: PT011
        parse("two", LANG, types={"fraction"})


def test_parse_number_till_hundred():
    _test_files(HUNDREDS_DIRECTORY, LANG)


def test_parse_number_permutations():
    _test_files(PERMUTATION_DIRECTORY, LANG)


def test_parse_ordinal():
    _test_files(ORDINALS_DIRECTORY, LANG, is_ordinal=True)


def test_parse_ordinal_permutations():
    _test_files(ORDINALS_PERMUTATION_DIRECTORY, LANG)
