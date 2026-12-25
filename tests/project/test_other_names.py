"""The names that are not built from the family and the style: waiting, shown and written."""

import json
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from foundrytools_cli.lib.batch import SaveOptions

from font_naming_assistant.api import Api
from font_naming_assistant.project import other_names
from font_naming_assistant.project.apply import apply_rows
from font_naming_assistant.project.other_names import BY_KEY, NAMES, Edits
from font_naming_assistant.project.state import NamesCache, open_project
from font_naming_assistant.project.values import FontValues, read_values

PLEX = "IBMPlexSans-Bold.ttf"
SOURCE = "SourceSans3-Regular.otf"
WIN, MAC, GERMAN = (3, 1, 0x409), (1, 0, 0), (3, 1, 0x407)


def _values(**records: str) -> FontValues:
    """The values of a font with a license in some records."""
    where = {"win": WIN, "mac": MAC, "de": GERMAN}
    return FontValues(others={(13, *where[k]): v for k, v in records.items()})


def _license(values: FontValues, edits: Edits) -> dict[str, str]:
    where = {WIN: "win", MAC: "mac", GERMAN: "de"}
    after = other_names.values_with(values, edits).others
    return {where[(k[1], k[2], k[3])]: v for k, v in after.items()}


def test_a_text_goes_to_english_and_leaves_the_other_languages() -> None:
    values, edits = _values(win="A", de="B"), Edits()
    other_names.set_value(values, edits, BY_KEY["13"], "New")
    assert _license(values, edits) == {"win": "New", "de": "B"}
    values, edits = _values(mac="A", win="A"), Edits()
    other_names.set_value(values, edits, BY_KEY["13"], "New")
    assert _license(values, edits) == {"mac": "New", "win": "New"}
    # The Macintosh record can't have the text: it goes, the Windows one has it.
    other_names.set_value(values, edits, BY_KEY["13"], "Łukasz")
    assert _license(values, edits) == {"win": "Łukasz"}
    after = other_names.values_with(values, edits)
    assert other_names.loses_mac(values, after, BY_KEY["13"])


def test_what_changes_nothing_is_no_edit() -> None:
    values, edits = _values(win="A\r\nB", mac="other"), Edits()
    other_names.set_value(values, edits, BY_KEY["13"], "A\nB")
    other_names.set_value(values, edits, BY_KEY["7"], None)
    assert edits == {}
    other_names.set_value(values, edits, BY_KEY["13"], "New")
    other_names.set_value(values, edits, BY_KEY["13"], "A\nB")
    assert edits == {}
    other_names.set_value(FontValues(), edits, BY_KEY["13"], "a font that can't be read")
    assert edits == {}


def test_deleted_in_every_language() -> None:
    values, edits = _values(win="A", de="B"), Edits()
    other_names.set_value(values, edits, BY_KEY["13"], None)
    assert edits == {"13": None} and _license(values, edits) == {}
    other_names.take_back(edits, BY_KEY["13"])
    assert _license(values, edits) == {"win": "A", "de": "B"}


def test_a_command_changes_every_language() -> None:
    values, edits = _values(win="My font ", mac="font", de="Schrift "), Edits()
    found = other_names.change_texts(values, edits, NAMES, str.strip)
    assert [c.new for c in found] == ["My font", "Schrift"]
    assert _license(values, edits) == {"win": "My font", "mac": "font", "de": "Schrift"}
    other_names.change_texts(values, edits, NAMES, lambda t: t.replace("font", ""))
    assert _license(values, edits) == {"win": "My ", "de": "Schrift"}
    # Typed after it, the text takes the place of the English ones alone.
    other_names.set_value(values, edits, BY_KEY["13"], "New")
    assert _license(values, edits) == {"win": "New", "mac": "New", "de": "Schrift"}


def test_a_command_says_what_it_cant_write() -> None:
    values, edits = _values(win="a", mac="a"), Edits()
    found = other_names.change_texts(values, edits, NAMES, lambda t: t.replace("a", "Ł"))
    assert sorted(bool(c.problem) for c in found) == [False, True]
    assert _license(values, edits) == {"win": "Ł", "mac": "a"}


def test_the_table_agrees_with_what_is_written(fonts_folder: Path) -> None:
    for name in (PLEX, SOURCE):
        with TTFont(fonts_folder / name) as font:
            font["name"].setName("Hersteller", 8, *GERMAN)
            font["name"].setName("Mac maker", 8, *MAC)
            font.save(fonts_folder / name)
    state = open_project(fonts_folder)
    # The alternative Unique ID takes the manufacturer, or the designer without one.
    state.options.alt_uid = True
    cache = NamesCache()
    texts: tuple[dict[str, str | None], ...] = (
        {"8": "Maker"},
        {"8": None, "9": "Someone"},
        {"8": "Łódź", "13": None, "0": "© me"},
        {"CFF/Notice": "(c) me", "CFF/Copyright": None},
    )
    for texts_by_key in texts:
        for row in state.rows:
            edits = Edits()
            values = cache.values(state, row)
            for key, text in texts_by_key.items():
                other_names.set_value(values, edits, BY_KEY[key], text)
            state.other[row.file_name] = edits
        names = [cache.names(state, row) for row in state.rows]
        output = fonts_folder / "out"
        apply_rows(state, SaveOptions(output_dir=output, overwrite=True))
        for row, row_names in zip(state.rows, names, strict=True):
            edits = state.edits_of(row)
            expected = other_names.values_with(cache.values(state, row), edits)
            written = read_values(output / row.file_name)
            assert written.others == expected.others
            assert written.cff_others == expected.cff_others
            unique_id = next((c for c in row_names.changes if "(ID 3)" in c), "")
            if "8" in texts_by_key:
                assert unique_id.endswith(written.names[3]), unique_id


def test_cff_names_are_ascii(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    with pytest.raises(ValueError, match=r"write “\(c\)”"):
        api.set_other_name([0, 1, 2], "CFF/Notice", "© me")
    assert not api.snapshot()["undo"]
    found = api.preview_replace([0, 1, 2], ["CFF/Notice"], "Adobe", "Adobé")
    assert found["fonts"] == 0 and all(t["problem"] for t in found["texts"])


def _ids(snap: dict, *files: str) -> list[int]:
    return [r["id"] for r in snap["rows"] if not files or r["file"] in files]


def _field(api: Api, ids: list[int], key: str) -> dict:
    return next(n for n in api.other_names(ids) if n["key"] == key)


def test_edits_wait_are_saved_and_undone(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    ids = _ids(api.initial())
    before = {r["id"]: r["other"] for r in api.snapshot()["rows"]}
    assert not any(before.values())
    assert len(_field(api, ids, "0")["values"]) > 1
    assert _field(api, ids, "CFF/Notice")["fonts"] == 2
    snap = api.set_other_name(ids, "0", "© me")
    assert snap["undo"] == "Copyright of 3 fonts"
    assert all(r["other"] == ["Copyright"] and r["changed"] for r in snap["rows"])
    field = _field(api, ids, "0")
    assert field["values"] == [["© me", 3]] and field["changed"] == 3
    # Saved at once, and read when the folder is opened again.
    file = fonts_folder / "ftCLI_files" / "other_names.json"
    assert json.loads(file.read_text(encoding="utf-8"))["fonts"][PLEX] == {"0": "© me"}
    assert _field(api, ids, "0") == _field(_opened(fonts_folder), ids, "0")
    # The same text again is no step.
    assert api.set_other_name(ids, "0", "© me")["undo"] == "Copyright of 3 fonts"
    assert api.take_back_other_name(ids[:1], "0")["undo"] == "Take back Copyright of 1 font"
    api.travel()
    assert _field(api, ids, "0")["changed"] == 3
    snap = api.travel()
    assert not any(r["other"] for r in snap["rows"]) and not file.exists()
    assert all(r["other"] for r in api.travel(back=False)["rows"])


def _opened(folder: Path) -> Api:
    api = Api(str(folder))
    api.initial()
    return api


def test_an_unreadable_file_is_said(fonts_folder: Path) -> None:
    file = fonts_folder / "ftCLI_files" / "other_names.json"
    file.parent.mkdir()
    for text in ("{", '{"version": 2}', '{"version": 1, "fonts": {"a.ttf": {"1": "x"}}}'):
        file.write_text(text, encoding="utf-8")
        assert any("other_names.json" in e for e in _opened(fonts_folder).snapshot()["errors"])


def test_commands(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    ids = _ids(api.initial())
    found = api.preview_replace(ids, ["0", "13"], "Copyright", "(c)")
    assert found["fonts"] and all("Copyright" in t["old"] for t in found["texts"])
    snap = api.replace_other_names(ids, ["0", "13"], "Copyright", "(c)")
    assert sum(bool(r["other"]) for r in snap["rows"]) == found["fonts"]
    api.delete_other_names(ids, ["13", "14"])
    assert _field(api, ids, "13")["values"] == [[None, 3]]
    with pytest.raises(ValueError, match="Unknown name"):
        api.delete_other_names(ids, ["1"])
    api.set_other_name(ids, "9", " me ")
    api.strip_other_names(ids)
    assert _field(api, ids, "9")["values"] == [["me", 3]]


def test_a_write_takes_the_edits_and_undo_brings_them_back(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.write()
    before = {f.name: f.read_bytes() for f in fonts_folder.glob("*.?tf")}
    ids = _ids(api.set_other_name([0, 1, 2], "13", None))
    # Copies: the fonts are as they were, and the changes wait.
    api.write(str(fonts_folder / "out"))
    assert _field(api, ids, "13")["changed"] == 3
    result = api.write(rename=True)
    assert result["report"]["written"] == 3
    snap = result["snapshot"]
    assert not any(r["changed"] or r["other"] for r in snap["rows"])
    assert not (fonts_folder / "ftCLI_files" / "other_names.json").exists()
    for row in snap["rows"]:
        with TTFont(fonts_folder / row["file"]) as font:
            assert font["name"].getDebugName(13) is None
    # Undone, the fonts and the changes are as before; the steps too.
    snap = api.travel()
    assert {f.name: f.read_bytes() for f in fonts_folder.glob("*.?tf")} == before
    assert all(r["other"] == ["License"] for r in snap["rows"])
    assert snap["undo"] == "License of 3 fonts"
    snap = api.travel(back=False)
    assert not any(r["other"] for r in snap["rows"])
    api.travel()
    # A change made since the write was undone is not lost when it is made again.
    api.set_other_name(ids[:1], "9", "me")
    api.travel()
    api.travel(back=False)
    api.travel(back=False)
    assert [r["other"] for r in api.snapshot()["rows"]][1:] == [[], []]


def test_edits_follow_the_file_and_revert(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    ids = _ids(api.initial())
    api.set_other_name(ids, "9", "me")
    api = _opened(fonts_folder)
    source = next(r for r in api.snapshot()["rows"] if r["file"] == SOURCE)
    api.set_checked([i for i in ids if i != source["id"]], False)
    api.edit([source["id"]], "family", "Other family")
    api.set_other_name([source["id"]], "9", "you")
    api.write(rename=True)
    # The font skipped keeps its change; Revert puts the changes back by the new file names.
    assert sum(bool(r["other"]) for r in api.snapshot()["rows"]) == 2
    api.revert()
    file = fonts_folder / "ftCLI_files" / "other_names.json"
    fonts = json.loads(file.read_text(encoding="utf-8"))["fonts"]
    assert len(fonts) == 3 and SOURCE not in fonts
    assert all((fonts_folder / name).exists() for name in fonts)


def test_details_show_the_change(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    (font,) = _ids(snap, SOURCE)
    api.set_other_name([font], "0", "© me")
    api.set_other_name([font], "CFF/Notice", "(c) me")
    lines = [line for s in api.details(font)["sections"] for line in s["lines"] if line["changed"]]
    assert {"© me", "(c) me"} <= {line["new"] for line in lines}
