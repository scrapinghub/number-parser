import json
import runpy
import shutil
from pathlib import Path

import pytest

SCRIPT_PATH = (
    Path(__file__).absolute().parent.parent
    / "number_parser_scripts"
    / "write_complete_language_data.py"
)
RAW_DATA = {
    "rbnf": {"rbnf": {"SpelloutRules": {"%spellout-cardinal": {"1": "raw one;"}}}}
}
SUPPLEMENTARY_DATA = {
    "UNIT_NUMBERS": {"extra two": 2},
    "DIRECT_NUMBERS": {},
    "TENS": {},
    "HUNDREDS": {},
    "BIG_POWERS_OF_TEN": {},
    "SKIP_TOKENS": [],
    "USE_LONG_SCALE": False,
}


def _run_script(root, monkeypatch, file_names):
    raw_path = root / "number_parser_data" / "raw_cldr_translation_data"
    supplementary_path = root / "number_parser_data" / "supplementary_translation_data"
    script_path = root / "number_parser_scripts" / SCRIPT_PATH.name
    for path in (raw_path, supplementary_path, script_path.parent):
        path.mkdir(parents=True)
    for file_name in file_names:
        (raw_path / file_name).write_text(json.dumps(RAW_DATA))
        (supplementary_path / file_name).write_text(json.dumps(SUPPLEMENTARY_DATA))
    shutil.copy(SCRIPT_PATH, script_path)
    monkeypatch.chdir(root)
    runpy.run_path(str(script_path), run_name="__main__")


@pytest.fixture
def target_path(tmp_path):
    path = tmp_path / "number_parser" / "data"
    path.mkdir(parents=True)
    return path


def test_write_language_modules(tmp_path, monkeypatch, target_path):
    file_names = ["uk.json", "en-IN.json", "zh-Hant.json", "root.json", "es-419.json"]
    _run_script(tmp_path, monkeypatch, file_names)
    assert {path.name for path in target_path.iterdir()} == {
        "uk.py",
        "en-IN.py",
        "zh-Hant.py",
    }
    info = runpy.run_path(str(target_path / "uk.py"))["info"]
    assert info["UNIT_NUMBERS"] == {"raw one": 1, "extra two": 2}


@pytest.mark.parametrize(
    "file_name",
    ["uk.extra.json", "__init__.json", "UK.json", "uk.txt"],
)
def test_invalid_file_name_writes_nothing(
    tmp_path, monkeypatch, target_path, file_name
):
    (target_path / "uk.py").write_text("original")
    with pytest.raises(ValueError, match="Invalid language file names"):
        _run_script(tmp_path, monkeypatch, ["en.json", file_name])
    assert [path.name for path in target_path.iterdir()] == ["uk.py"]
    assert (target_path / "uk.py").read_text() == "original"
