import re
import sys
import unicodedata
from importlib import import_module

SENTENCE_SEPARATORS = [".", ","]
SUPPORTED_LANGUAGES = ["en", "es", "hi", "ru", "uk"]
RE_BUG_LANGUAGES = ["hi"]
_NUMBER_TYPES = {"cardinal", "ordinal"}
_MAX_NUMBER_DIGITS = 4300
"""Longest digit string converted without an interpreter digit limit (int() is quadratic)."""
_SCALE_SKIP_TOKENS = {"en": ["and"]}
"""Skip tokens that can only follow a hundred or a bigger power of ten."""


class LanguageData:
    """Main language class to populate the requisite language-specific variables."""

    unit_numbers = {}
    direct_numbers = {}
    tens = {}
    hundreds = {}
    big_powers_of_ten = {}
    skip_tokens = []
    all_numbers = {}
    unit_and_direct_numbers = {}

    def __init__(self, language):
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f'"{language}" is not a supported language')
        language_info = import_module("number_parser.data." + language).info
        self.unit_numbers = _normalize_dict(language_info["UNIT_NUMBERS"])
        self.direct_numbers = _normalize_dict(language_info["DIRECT_NUMBERS"])
        self.tens = _normalize_dict(language_info["TENS"])
        self.hundreds = _normalize_dict(language_info["HUNDREDS"])
        self.big_powers_of_ten = _normalize_dict(language_info["BIG_POWERS_OF_TEN"])
        self.skip_tokens = language_info["SKIP_TOKENS"]
        self._scale_skip_tokens = _SCALE_SKIP_TOKENS.get(language, [])

        self.all_numbers = {
            **self.unit_numbers,
            **self.direct_numbers,
            **self.tens,
            **self.hundreds,
            **self.big_powers_of_ten,
        }
        self.unit_and_direct_numbers = {**self.unit_numbers, **self.direct_numbers}
        self.maximum_group_value = 10000 if language_info["USE_LONG_SCALE"] else 100


def _check_validity(
    current_token,
    previous_token,
    previous_power_of_10,
    total_value,
    current_grp_value,
    lang_data,
):
    """Identifies whether the new token can continue building the previous number."""
    if previous_token is None:
        return True

    if (
        current_token in lang_data.unit_and_direct_numbers
        and previous_token in lang_data.unit_and_direct_numbers
    ):
        # both tokens are "units" or "direct numbers"
        return False

    if current_token in lang_data.direct_numbers and previous_token in lang_data.tens:
        # current token in "direct numbers" and previous token in "tens"
        return False

    if current_token in lang_data.tens and (
        previous_token in lang_data.tens
        or previous_token in lang_data.unit_and_direct_numbers
    ):
        # current token in "tens" and previous token in "tens" or it's a "unit" or "direct number"
        return False

    if (
        current_token in lang_data.hundreds
        and previous_token not in lang_data.big_powers_of_ten
    ):
        # current token in "hundreds" and previous token is not a "big power of ten"
        return False

    if current_token in lang_data.big_powers_of_ten:
        # current token is a "big power of ten"
        power_of_ten = lang_data.big_powers_of_ten[current_token]
        if power_of_ten < current_grp_value:
            return False
        if previous_power_of_10 and power_of_ten >= previous_power_of_10:
            return False
    return True


def _check_large_multiplier(current_token, total_value, current_grp_value, lang_data):
    """Checks if the current token (power of ten) is larger than the total value formed till now."""
    combined_value = total_value + current_grp_value
    if combined_value and current_token in lang_data.big_powers_of_ten:
        large_value = lang_data.big_powers_of_ten[current_token]
        if large_value > combined_value and large_value != 100:
            return True
    return False


def _build_number(token_list, lang_data):  # noqa: PLR0915
    """Incrementally builds a number from the list of tokens.

    Returns the list of values built, and the index in *token_list* of the
    first token of the last value.
    """
    total_value = 0
    current_grp_value = 0
    group_has_token = False
    previous_token = None
    previous_power_of_10 = None
    value_list = []
    used_skip_tokens = []
    last_start = 0

    for index, token in enumerate(token_list):
        if not token.strip():
            continue
        if token in lang_data.skip_tokens:
            used_skip_tokens.append(token)
            continue

        is_large_multiplier = _check_large_multiplier(
            token, total_value, current_grp_value, lang_data
        )
        if is_large_multiplier:
            combined_value = total_value + current_grp_value
            total_value = combined_value * lang_data.big_powers_of_ten[token]
            previous_token = token
            current_grp_value = 0
            group_has_token = False
            used_skip_tokens = []
            previous_power_of_10 = lang_data.big_powers_of_ten[token]
            continue

        valid = _check_validity(
            token,
            previous_token,
            previous_power_of_10,
            total_value,
            current_grp_value,
            lang_data,
        )
        if (
            valid
            and previous_token not in lang_data.hundreds
            and previous_token not in lang_data.big_powers_of_ten
            and any(t in lang_data._scale_skip_tokens for t in used_skip_tokens)
        ):
            valid = False
        if not valid:
            total_value += current_grp_value
            value_list.append(str(total_value))
            total_value = 0
            current_grp_value = 0
            group_has_token = False
            value_list.extend(used_skip_tokens)
            previous_power_of_10 = None
            last_start = index

        if token in lang_data.unit_and_direct_numbers:
            current_grp_value += lang_data.unit_and_direct_numbers[token]
            group_has_token = True

        elif token in lang_data.tens:
            current_grp_value += lang_data.tens[token]
            group_has_token = True

        elif token in lang_data.hundreds:
            current_grp_value += lang_data.hundreds[token]
            group_has_token = True

        elif token in lang_data.big_powers_of_ten:
            power_of_ten = lang_data.big_powers_of_ten[token]
            if not group_has_token:
                current_grp_value = 1

            current_grp_value *= power_of_ten
            group_has_token = True
            if power_of_ten > lang_data.maximum_group_value:
                total_value += current_grp_value
                current_grp_value = 0
                group_has_token = False
                previous_power_of_10 = power_of_ten

        previous_token = token
        used_skip_tokens = []
    total_value += current_grp_value
    value_list.append(str(total_value))
    value_list.extend(used_skip_tokens)
    return value_list, last_start


def _tokenize(input_string, language):
    """Split on non-word characters, keeping combining marks with their base."""
    input_string = input_string.replace("\xad", "")
    if language in RE_BUG_LANGUAGES:
        return re.split(r"(\s+)", input_string)
    if input_string.isascii():
        return re.split(r"(\W)", input_string)

    # Keep the original spelling for words that parse() passes through.
    tokens = []
    start = 0
    for match in re.finditer(r"\W", input_string):
        if match.start() > start and unicodedata.category(match[0]).startswith("M"):
            continue
        # Keep internal Ukrainian apostrophes, but preserve quotation marks.
        if (
            language == "uk"
            and match[0] in "'’"
            and match.start() > start
            and match.end() < len(input_string)
            and input_string[match.end()].isalpha()
        ):
            continue
        tokens.extend((input_string[start : match.start()], match[0]))
        start = match.end()
    tokens.append(input_string[start:])
    return tokens


def _strip_accents(word):
    """Removes accent from the input word."""
    if word.isascii():
        return word
    # Decompose one character at a time to avoid reordering long runs of
    # combining marks before discarding them.
    return "".join(
        char
        for original in word
        for char in unicodedata.normalize("NFD", original)
        if unicodedata.category(char) != "Mn"
    )


def _remove_apostrophes(text):
    return text.replace("'", "").replace("’", "").replace("ʼ", "")


def _normalize_token(token, language):
    """Normalize a token for lookup without changing the original text."""
    if language == "uk" and len(token) > 1:
        # Match parse_number while keeping standalone quotation marks.
        token = _remove_apostrophes(token)
    return _strip_accents(token.lower())


def _normalize_dict(lang_data):
    """Remove accents and apostrophes from dictionary keys for lookup."""
    return {
        _strip_accents(_remove_apostrophes(word)): number
        for word, number in lang_data.items()
    }


def _is_cardinal_token(token, lang_data):
    """Checks if the given token is a cardinal number and returns token"""
    if token in lang_data.all_numbers:
        return token
    return None


def _is_ordinal_token(token, lang_data):
    """Checks if the given token is a ordinal number and returns token"""
    if _is_cardinal_token(token, lang_data) is None:
        return _is_number_token(token, lang_data)
    return None


def _is_number_token(token, lang_data):
    """
    Checks if the given token belongs to either cardinal or ordinal numbers
    and returns the cardinal form.
    """
    token = _apply_cardinal_conversion(token, lang_data)
    return _is_cardinal_token(token, lang_data)


def _is_skip_token(token, lang_data):
    return token in lang_data.skip_tokens


def _apply_cardinal_conversion(
    token, lang_data
):  # Currently only for English language.
    """Converts ordinal tokens to cardinal while leaving other tokens unchanged."""
    CARDINAL_DIRECT_NUMBERS = {
        "first": "one",
        "second": "two",
        "third": "three",
        "fifth": "five",
        "eighth": "eight",
        "ninth": "nine",
        "twelfth": "twelve",
    }

    for word, number in CARDINAL_DIRECT_NUMBERS.items():
        token = token.replace(word, number)

    token_cardinal_form_1 = re.sub(r"ieth$", "y", token)
    if _is_cardinal_token(token_cardinal_form_1, lang_data) is not None:
        return token_cardinal_form_1

    token_cardinal_form_2 = re.sub(r"th$", "", token)
    if _is_cardinal_token(token_cardinal_form_2, lang_data) is not None:
        return token_cardinal_form_2

    return token


def _valid_tokens_by_language(input_string):
    language_matches = {}

    for language in SUPPORTED_LANGUAGES:
        lang_data = LanguageData(language)
        tokens = _tokenize(input_string, language)
        normalized_tokens = [_normalize_token(token, language) for token in tokens]
        valid_list = [
            _is_number_token(token, lang_data) is not None
            or _is_skip_token(token, lang_data)
            for token in normalized_tokens
        ]
        cnt_valid_words = valid_list.count(True)
        language_matches[language] = cnt_valid_words

    best_language = max(language_matches, key=language_matches.get)
    if language_matches[best_language] == 0:  # return English if not matching words
        return "en"
    return best_language


def parse_ordinal(input_string, language=None):
    """Converts a single number in ordinal or cardinal form to it's numeric equivalent"""
    if language is None:
        language = _valid_tokens_by_language(input_string)

    lang_data = LanguageData(language)
    tokens = _tokenize(input_string, language)
    normalized_tokens = [_normalize_token(token, language) for token in tokens]
    processed_tokens = [
        _apply_cardinal_conversion(token, lang_data) for token in normalized_tokens
    ]
    output_string = " ".join(processed_tokens)
    return parse_number(output_string, language)


def parse_number(input_string, language=None):
    """Converts a single number written in natural language to a numeric type"""
    stripped_string = input_string.strip()
    if not stripped_string:
        return None

    if stripped_string.isdecimal():
        has_digit_limit = hasattr(sys, "get_int_max_str_digits")
        if not has_digit_limit and len(stripped_string) > _MAX_NUMBER_DIGITS:
            return None
        return int(stripped_string)

    if language is None:
        language = _valid_tokens_by_language(input_string)

    lang_data = LanguageData(language)

    tokens = _tokenize(_remove_apostrophes(input_string), language)
    normalized_tokens = [_normalize_token(token, language) for token in tokens]
    for index, token in enumerate(normalized_tokens):
        if _is_cardinal_token(token, lang_data) or not token.strip():
            continue
        if _is_skip_token(token, lang_data) and index != 0:
            continue
        return None
    number_built, _ = _build_number(normalized_tokens, lang_data)
    if len(number_built) == 1:
        return int(number_built[0])
    return None


def parse_fraction(input_string, language=None):
    """Converts a single number written in fraction to a numeric type"""
    if not input_string.strip():
        return None

    if language is None:
        language = _valid_tokens_by_language(input_string)

    FRACTION_SEPARATORS = ["divided by", "over", "by", "/"]

    for separator in FRACTION_SEPARATORS:
        position_of_separator = input_string.find(separator)

        if position_of_separator == -1:
            continue

        string_before_separator = input_string[:position_of_separator]
        string_after_separator = input_string[position_of_separator + len(separator) :]

        number_before_separator = parse_number(string_before_separator, language)
        number_after_separator = parse_number(string_after_separator, language)

        if number_before_separator is None or number_after_separator is None:
            return None

        return f"{number_before_separator}/{number_after_separator}"

    return None


def _ordinal_suffix(number):
    if number % 100 in (11, 12, 13):
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def parse(input_string, language=None, types=None):  # noqa: PLR0915
    """
    Converts all the numbers in a sentence written in natural language to their numeric type while keeping
    the other words unchanged. Returns the transformed string.

    *types* is a set of the types of numbers to convert, ``"cardinal"`` and
    ``"ordinal"``. It defaults to all supported types, including any that
    future versions add, so set it explicitly to keep the output stable.
    """
    if types is None:
        types = _NUMBER_TYPES
    elif unknown_types := set(types) - _NUMBER_TYPES:
        raise ValueError(f"Unknown number types: {sorted(unknown_types)}")

    if language is None:
        language = _valid_tokens_by_language(input_string)

    lang_data = LanguageData(language)

    tokens = _tokenize(input_string, language)

    final_sentence = []
    current_sentence = []
    tokens_taken = []
    # Original text of each taken token, including the whitespace before it.
    raw_tokens_taken = []
    pending_whitespace = []
    pop_last_space = True

    def _build_and_add_number(pop_last_space=False, number_type="cardinal"):
        if tokens_taken:
            # Keep separators that have no number after them in the original text.
            end = len(tokens_taken)
            while end and _is_skip_token(tokens_taken[end - 1], lang_data):
                end -= 1
            trailing_text = ""
            if end < len(tokens_taken):
                trailing_text = "".join(raw_tokens_taken[end:] + pending_whitespace)
                del tokens_taken[end:]
                del raw_tokens_taken[end:]

            # Only the last number of a run can be an ordinal, e.g. with
            # ordinals only, "two twenty first" becomes "two 21".
            values, last_start = _build_number(tokens_taken, lang_data)
            if number_type == "cardinal":
                parts = [("cardinal", values, raw_tokens_taken)]
            else:
                parts = [
                    ("cardinal", values[:-1], raw_tokens_taken[:last_start]),
                    (
                        number_type,
                        [values[-1] + _ordinal_suffix(int(values[-1]))],
                        raw_tokens_taken[last_start:],
                    ),
                ]
            result = []
            for part_type, part_values, part_raw_tokens in parts:
                if not part_raw_tokens:
                    continue
                if part_type in types:
                    result.extend(part_values)
                else:
                    result.append("".join(part_raw_tokens).lstrip())
            tokens_taken.clear()
            raw_tokens_taken.clear()
            pending_whitespace.clear()

            for number in result:
                current_sentence.extend([number, " "])

            if pop_last_space or trailing_text:
                current_sentence.pop()
            if trailing_text:
                current_sentence.append(trailing_text)

    def _take(token, compare_token):
        tokens_taken.append(compare_token)
        raw_tokens_taken.append("".join(pending_whitespace) + token)
        pending_whitespace.clear()

    for token in tokens:
        compare_token = _normalize_token(token, language)
        ordinal_number = _is_ordinal_token(compare_token, lang_data)

        if not compare_token.strip():
            if not tokens_taken:
                current_sentence.append(token)
                pop_last_space = True
            else:
                pending_whitespace.append(token)
                pop_last_space = False
            continue

        if compare_token in SENTENCE_SEPARATORS:
            _build_and_add_number(pop_last_space=pop_last_space)
            current_sentence.append(token)
            final_sentence.extend(current_sentence)
            current_sentence = []
            continue

        if ordinal_number:
            _take(token, ordinal_number)
            _build_and_add_number(pop_last_space=True, number_type="ordinal")
        elif _is_cardinal_token(compare_token, lang_data) or (
            _is_skip_token(compare_token, lang_data) and len(tokens_taken) != 0
        ):
            _take(token, compare_token)
        else:
            _build_and_add_number()
            current_sentence.append(token)

        pop_last_space = True

    _build_and_add_number()

    final_sentence.extend(current_sentence)
    return "".join(final_sentence).strip()
