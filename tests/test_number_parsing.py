import sys
import unicodedata

import pytest

from number_parser import parse, parse_fraction, parse_number
from number_parser.parser import _MAX_NUMBER_DIGITS, LanguageData, parse_ordinal


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        # empty / not-a-number
        ("", None, None),
        ("example of sentence", None, None),
        # numeric
        ("32", 32, None),
        (" 3 ", 3, None),
        ("٣", 3, None),
        ("三", None, None),
        ("Ⅻ", None, None),
        ("½", None, None),
        ("²", None, "en"),
        # en
        ("eleven", 11, "en"),
        ("one hundred and forty two", 142, "en"),
        ("two thousand and nineteen", 2_019, "en"),
        ("two million three thousand and nineteen", 2_003_019, "en"),
        ("billion", 1_000_000_000, "en"),
        (
            "one hundred twenty three million four hundred fifty six thousand seven hundred \
            and eighty nine",
            123_456_789,
            "en",
        ),
        ("nineteen billion and nineteen", 19_000_000_019, "en"),
        # an explicit zero before a power word must stay zero (issue #117)
        ("zero", 0, "en"),
        ("zero hundred", 0, "en"),
        ("zero thousand", 0, "en"),
        ("zero million", 0, "en"),
        ("thousand", 1_000, "en"),
        ("zero thousand thousand", None, "en"),
        # hi
        ("छह सौ छियासठ", 666, "hi"),
        ("एक लाख", 100000, "hi"),
        ("चौदह लाख बत्तीस हज़ार पाँच सौ चौबीस", 1_432_524, "hi"),
        ("शून्य सौ", 0, "hi"),
        ("शून्य हज़ार", 0, "hi"),
        # ru
        ("пятьсот девяносто шесть", 596, "ru"),
        ("пятьюстами девяноста шестью", 596, "ru"),
        ("пятистах девяноста шести", 596, "ru"),
        ("тысяче", 1_000, "ru"),
        ("ноль тысяч", 0, "ru"),
        # es
        (
            "Dos mil ciento cuarenta y siete millones cuatrocientos ochenta \
            y tres mil seiscientos cuarenta y siete",
            2_147_483_647,
            "es",
        ),
        ("tres mil millones veinticuatro", 3_000_000_024, "es"),
        (
            "tres mil veintitrés millones mil cuatrocientos treinta y dos",
            3_023_001_432,
            "es",
        ),
        ("cero mil", 0, "es"),
        # uk
        ("нуль тисяч", 0, "uk"),
        ("нуль мільйонів", 0, "uk"),
    ],
)
def test_parse_number(expected, test_input, lang):
    assert parse_number(test_input, language=lang) == expected


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        # en
        (
            "twenty-five cows, twelve chickens and one hundred twenty five kg of potatoes.",
            "25 cows, 12 chickens and 125 kg of potatoes.",
            "en",
        ),
        ("I have eight cows", "I have 8 cows", "en"),
        (
            "I have eight cows three bulls and seven hundred and twelve million dollars ",
            "I have 8 cows 3 bulls and 712000000 dollars",
            "en",
        ),
        ("thirty       four       cows = thirty four cows", "34 cows = 34 cows", "en"),
        (
            "the     sun      is     hundred     and   twelve       km     away.",
            "the     sun      is     112 km     away.",
            "en",
        ),
        ("report at zero hundred hours", "report at 0 hours", "en"),
        ("zero thousand books", "0 books", "en"),
        # es
        (
            "dos y dos son cuatro cuatro y dos son seis seis y dos son ocho y ocho dieciséis",
            "2 y 2 son 4 4 y 2 son 6 6 y 2 son 8 y 8 16",
            "es",
        ),
        (
            "doscientos cincuenta y doscientos treinta y uno y doce",
            "250 y 231 y 12",
            "es",
        ),
    ],
)
def test_parse_basic_sentences(expected, test_input, lang):
    assert parse(test_input, lang) == expected


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        ("OnE DaY at a Time.", "1 DaY at a Time.", "en"),
        ("SeVentY THREE days of SUMMER!!!.", "73 days of SUMMER!!!.", "en"),
        ("Twelve 11 pm", "12 11 pm", "en"),
    ],
)
def test_parse_case_of_string(expected, test_input, lang):
    assert parse(test_input, lang) == expected


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        # 'en'
        ("eleventh", 11, "en"),
        ("nineteenth", 19, "en"),
        ("hundredth", 100, "en"),
        ("one hundred and forty second", 142, "en"),
        ("thousandth", 1_000, "en"),
        ("two thousand and fifth", 2_005, "en"),
        ("millionth", 1_000_000, "en"),
        ("two million three thousand and nineteenth", 2_003_019, "en"),
        ("two million twenty three thousand and forty ninth", 2_023_049, "en"),
        ("two million three thousand nine hundred and eighty fourth", 2_003_984, "en"),
        ("billionth", 1_000_000_000, "en"),
        ("with goldsmith", None, "en"),
        ("th th", None, "en"),
        ("fifth fiftieth", None, "en"),
        # Some ambiguos cases
        ("fiftieth fifth", 55, "en"),
        ("fiftieth five", 55, "en"),
        ("fifty five", 55, "en"),
        ("½", None, "en"),
    ],
)
def test_parse_ordinal(expected, test_input, lang):
    assert parse_ordinal(test_input, lang) == expected


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        ("eleventh day of summer", "11th day of summer", "en"),
        ("nineteenth may two thousand", "19th may 2000", "en"),
        ("hundredth and one", "100th and 1", "en"),
        ("one hundred and forty second", "142nd", "en"),
        ("five thousandth and one", "5000th and 1", "en"),
        ("thirty seven and fifth", "37 and 5th", "en"),
        (
            "eighth month of year two thousand and twentieth",
            "8th month of year 2020th",
            "en",
        ),
        (
            "He crieth, a path with fifty fifth steps",
            "He crieth, a path with 55th steps",
            "en",
        ),
        ("twentieth seventh fiftieth third", "20th 7th 50th 3rd", "en"),
    ],
)
def test_parse_sentences_ordinal(expected, test_input, lang):
    assert parse(test_input, lang) == expected


@pytest.mark.parametrize(
    ("test_input", "expected", "lang"),
    [
        # empty / not-a-number
        ("", None, None),
        ("example of sentence", None, None),
        # numeric
        ("32", None, None),
        (" 3 ", None, None),
        # en
        ("eleven", None, "en"),
        ("one hundred and forty two by a sentence", None, "en"),
        ("sentence / eleven", None, "en"),
        ("one hundred and forty two by eleven", "142/11", "en"),
        ("one hundred and forty two divided by eleven", "142/11", "en"),
        ("one hundred and forty two / eleven", "142/11", "en"),
        ("one hundred and forty two over eleven", "142/11", "en"),
        (
            "two million three thousand and nineteen/two thousand and nineteen",
            "2003019/2019",
            "en",
        ),
        ("billion over nineteen billion and nineteen", "1000000000/19000000019", "en"),
    ],
)
def test_parse_fraction(expected, test_input, lang):
    assert parse_fraction(test_input, language=lang) == expected


@pytest.mark.parametrize(
    ("text", "language", "expected"),
    [
        ("девяно\u0301сто пять", "ru", 95),
        ("три\u0301ста", "ru", 300),
        ("ві\u0301сімдесят", "uk", 80),
        ("во\u0301семьдесят", None, 80),
        ("diecise\u0301is", "es", 16),
    ],
)
def test_combining_marks_in_number_words(text, language, expected):
    assert parse(text, language) == str(expected)
    assert parse_number(text, language) == expected


def test_combining_marks_do_not_expose_number_fragments():
    text = "сто\u0301ит, пожалуи\u0306ста"
    assert parse(text, "ru") == text


def test_mark_after_space_stays_separate_from_number():
    assert parse("a \u0301one", "en") == "a \u0301" + "1"


def test_out_of_order_marks_are_not_normalized_as_a_run(monkeypatch):
    normalize = unicodedata.normalize

    def check_marks(form, text):
        # Avoid a timing assertion: older Python versions reorder these marks
        # in quadratic time if they reach normalize together.
        assert "\u0301\u0316" not in text
        return normalize(form, text)

    with monkeypatch.context() as patch:
        patch.setattr(unicodedata, "normalize", check_marks)
        assert parse("one" + "\u0301" * 100 + "\u0316" * 100, "en") == "1"


def test_combining_marks_in_ordinals():
    assert parse_ordinal("fi\u0301rst", "en") == 1
    assert parse("fi\u0301rst, second", "en") == "1st, 2nd"


@pytest.fixture
def no_interpreter_digit_limit(monkeypatch):
    # Behave like an interpreter without sys.get_int_max_str_digits
    monkeypatch.delattr(sys, "get_int_max_str_digits", raising=False)


@pytest.mark.parametrize("function", [parse_number, parse_ordinal])
@pytest.mark.parametrize("lang", [None, "en"])
def test_digit_string_length_limit(no_interpreter_digit_limit, function, lang):
    longest = "1" * _MAX_NUMBER_DIGITS
    assert function(longest, lang) == int(longest)
    assert function(f" {longest}\n", lang) == int(longest)
    assert function(longest + "1", lang) is None


@pytest.mark.skipif(
    not hasattr(sys, "set_int_max_str_digits"),
    reason="the interpreter has no int/str digit limit",
)
def test_raised_interpreter_digit_limit_is_honoured():
    previous = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(10000)
    try:
        longer = "1" * (_MAX_NUMBER_DIGITS + 1)
        assert parse_number(longer) == int(longer)
    finally:
        sys.set_int_max_str_digits(previous)


def test_digit_string_with_separator_control_characters():
    # str.strip() removes U+001C to U+001F, int() does not accept them
    assert parse_number("5\x1c", "en") == 5


@pytest.mark.parametrize(
    ("test_input", "expected", "lang", "types"),
    [
        # Soft hyphens are kept in words that are not numbers...
        ("jav\xadascript", "jav\xadascript", "en", None),
        ("jav\xadascript", "jav\xadascript", None, None),
        ("ऐ\xadसा", "ऐ\xadसा", "hi", None),
        # ...and still ignored when matching number words.
        ("twen\xadty one cows", "21 cows", "en", None),
        ("twen\xadty one cows", "21 cows", None, None),
        ("jav\xadascript is twen\xadty one", "jav\xadascript is 21", "en", None),
        ("दो ला\xadख ऐ\xadसा", "200000 ऐ\xadसा", "hi", None),
        ("twen\xadty fir\xadst", "21st", "en", None),
        # Number words that are not converted are echoed unchanged.
        ("twen\xadty fir\xadst", "twen\xadty fir\xadst", "en", {"cardinal"}),
        ("twen\xadty one", "twen\xadty one", "en", {"ordinal"}),
    ],
)
def test_parse_keeps_soft_hyphens_in_echoed_text(test_input, expected, lang, types):
    assert parse(test_input, lang, types=types) == expected


def test_fraction_with_long_digit_string(no_interpreter_digit_limit):
    too_long = "1" * (_MAX_NUMBER_DIGITS + 1)
    assert parse_fraction(f"{too_long}/2") is None
    assert parse_fraction(f"2/{too_long}") is None


def test_LanguageData_unsupported_language():
    with pytest.raises(ValueError, match='"xxxx" is not a supported language'):
        LanguageData("xxxx")
