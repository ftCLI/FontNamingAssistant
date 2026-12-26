import json
from io import BytesIO
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import SFNTReader
from fontTools.ttLib.ttFont import reorderFontTables

from font_naming_assistant.api import Api, display_file_name, plain_warning


def _files(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_snapshot_is_json_and_nothing_is_written(fonts_folder: Path) -> None:
    before = _files(fonts_folder)
    api = Api(str(fonts_folder))
    snap = api.initial()
    assert snap is not None
    json.dumps(snap)  # the page receives it as JSON
    assert [r["file"] for r in snap["rows"]] == [
        "IBMPlexSans-Bold.ttf",
        "SourceSans3-It.otf",
        "SourceSans3-Regular.otf",
    ]
    assert snap["source"].startswith("New project")
    assert snap["revertable"] is False
    assert snap["collisions"] == []
    italic = snap["rows"][1]
    assert italic["slope"] == "italic"
    assert italic["weightText"] == "400 · Regular (Rg)"
    assert italic["old"] and italic["new"]
    assert {"width", "weight", "slope", "optical", "recalc"} <= set(snap["choices"])
    assert _files(fonts_folder) == before


def test_no_folder() -> None:
    api = Api()
    assert api.initial() is None
    assert api.snapshot() is None
    assert api.pick_folder() is None
    with pytest.raises(RuntimeError):
        api.save()


def test_pick_folder_uses_the_dialog(fonts_folder: Path) -> None:
    api = Api(folder_dialog=lambda: str(fonts_folder))
    snap = api.pick_folder()
    assert snap is not None and len(snap["rows"]) == 3
    assert Api(folder_dialog=lambda: None).pick_folder() is None


def test_edits_are_saved_at_once_and_change_the_names(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    snap = api.edit([1, 2], "family", "Test Sans")
    assert {r["family"] for r in snap["rows"][1:]} == {"Test Sans"}
    assert snap["revertable"] is True and snap["save_error"] == ""
    assert snap["source"] == "Project in ftCLI_files"
    data = json.loads((fonts_folder / "ftCLI_files" / "fonts_data.json").read_text())
    assert "Test Sans" in json.dumps(data)
    snap = api.edit([2], "weight", 700)
    assert snap["rows"][2]["weightText"] == "700 · Bold (Bd)"
    assert snap["rows"][2]["new"] == "Test Sans Bold"
    assert snap["rows"][2]["changed"] is True
    assert any("Full name (ID 4)" in c for c in snap["rows"][2]["changes"])
    snap = api.edit([2], "slope", "oblique")
    assert snap["rows"][2]["slope"] == "oblique"
    snap = api.edit([2], "width", 3)
    assert snap["rows"][2]["width"] == 3
    snap = api.edit([2], "optical", "Display")
    assert snap["rows"][2]["optical"] == "Display"
    assert snap["uses_optical"] is True
    # A blank family is ignored.
    assert api.edit([2], "family", "  ")["rows"][2]["family"] == "Test Sans"
    with pytest.raises(ValueError):
        api.edit([2], "colour", "red")


def test_fonts_that_word_shows_alike_are_marked(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    # 31 characters are the same: "Acme Grotesque Display Condensed" is one longer.
    api.edit([0, 1], "family", "Acme Grotesque Display Condensed")
    api.edit([0, 1], "slope", "upright")
    api.edit([0], "weight", 300)
    snap = api.edit([1], "weight", 500)
    assert snap["collisions"] == []
    assert len(snap["similar"]) == 1
    assert snap["similar"][0].startswith(
        "Same first 31 characters 'Acme Grotesque Display Condense' for: "
    )
    assert [r["similar"] for r in snap["rows"]] == [i in (0, 1) for i in range(len(snap["rows"]))]
    snap = api.set_checked([0], False)
    assert snap["similar"] == [] and not any(r["similar"] for r in snap["rows"])


def test_collisions_are_marked(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0, 1, 2], "family", "Same")
    snap = api.edit([0, 1, 2], "slope", "upright")
    snap = api.edit([0, 1, 2], "weight", 400)
    assert snap["collisions"]
    assert any(c.startswith("Same family and style 'Same") for c in snap["collisions"])
    assert all(r["collision"] for r in snap["rows"])
    snap = api.set_checked([0, 1], False)
    assert not any(r["collision"] for r in snap["rows"])
    assert snap["collisions"] == []


def test_recalc_keeps_the_checks(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.set_checked([0], False)
    api.edit([1], "weight", 900)
    snap = api.recalc([1], 1)
    assert snap["rows"][1]["weight"] == 400
    assert [r["checked"] for r in snap["rows"]] == [False, True, True]


def test_rebuild_and_save(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0], "family", "Changed")
    snap = api.rebuild()
    assert snap["rows"][0]["family"] == "IBM Plex Sans"
    snap = api.save()
    assert snap["source"] == "Project in ftCLI_files"
    data = json.loads((fonts_folder / "ftCLI_files" / "fonts_data.json").read_text())
    assert len(data["fonts"]) == 3
    assert (fonts_folder / "ftCLI_files" / "styles_mapping.json").exists()
    # Opened again, the project comes from ftCLI_files.
    assert Api(str(fonts_folder)).initial()["source"] == "Project in ftCLI_files"  # type: ignore[index]


@pytest.mark.parametrize(
    ("stored", "shown"),
    [
        ("Font-Bold.otf", "Font-Bold.otf"),
        ("sub/Font-Bold.otf", "sub/Font-Bold.otf"),
        (r"C:\Users\me\fonts\Font-Bold.ttf", "Font-Bold.ttf"),
        ("C:/Users/me/fonts/Font-Bold.ttf", "Font-Bold.ttf"),
        ("/home/me/fonts/Font-Bold.ttf", "Font-Bold.ttf"),
    ],
)
def test_display_file_name(stored: str, shown: str) -> None:
    assert display_file_name(stored) == shown


def test_the_elidable_word_follows_its_rename(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    assert snap is not None
    # The italic: "Source Sans 3 Italic", without the word of weight 400.
    italic_names = snap["rows"][1]["new"]
    weights = [w if w[0] != 400 else [400, "Nm", "Normal"] for w in snap["mapping"]["weights"]]
    snap = api.set_mapping("weights", weights)
    # The option takes the new word, and the rows that had the old one too: still left out.
    assert snap["options"]["weight_elidable"] == "Normal"
    assert snap["rows"][2]["weightText"] == "400 · Normal (Nm)"
    assert snap["rows"][1]["new"] == italic_names
    # And after Detect style from too.
    assert api.recalc([1], 1)["rows"][1]["new"] == italic_names
    widths = [w if w[0] != 5 else [5, "Std", "Standard"] for w in snap["mapping"]["widths"]]
    assert api.set_mapping("widths", widths)["options"]["width_elidable"] == "Standard"
    # Back to the defaults: back to Normal.
    assert api.reset_mapping("widths")["options"]["width_elidable"] == "Normal"
    # Another word renamed: the option stays.
    snap = api.set_mapping("weights", [w if w[0] != 700 else [700, "Hv", "Heavy"] for w in weights])
    assert snap["options"]["weight_elidable"] == "Normal"


def test_mapping_edits(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    assert snap is not None
    assert snap["mapping"]["slopes"] == [["italic", "It", "Italic"], ["oblique", "Obl", "Oblique"]]
    weights = snap["mapping"]["weights"]
    weights = [w if w[0] != 700 else [700, "Heavy", "Hv"] for w in weights]
    snap = api.set_mapping("weights", weights)
    assert [700, "Hv", "Heavy"] in snap["mapping"]["weights"]
    # The rows keep their words until the style is detected again.
    assert snap["rows"][0]["weightText"] == "700 · Bold (Bd)"
    snap = api.recalc([0], 1)
    assert snap["rows"][0]["weightText"] == "700 · Heavy (Hv)"
    snap = api.set_mapping("slopes", [["italic", "Ita", "Kursiv"]])
    assert snap["mapping"]["slopes"][0] == ["italic", "Ita", "Kursiv"]
    snap = api.set_mapping("optical", [[1, "Sm", "Small"]])
    assert snap["mapping"]["optical"] == [[1, "Sm", "Small"]]
    for bad in ([[1001, "X", "Xx"]], [[400, "A", "Aa"], [400, "B", "Bb"]], [[400, "", "A"]], []):
        with pytest.raises(ValueError):
            api.set_mapping("weights", bad)
    with pytest.raises(ValueError):
        api.set_mapping("colours", [])
    for kind in ("weights", "widths", "slopes", "optical"):
        snap = api.reset_mapping(kind)
    assert [400, "Rg", "Regular"] in snap["mapping"]["weights"]
    assert snap["mapping"]["slopes"][0] == ["italic", "It", "Italic"]


def test_options(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    assert snap is not None
    options = snap["options"]
    assert options["linked_styles"] == [400, 700]
    assert snap["name_ids"]["all"] == [1, 2, 3, 4, 5, 6, 16, 17, 21, 22]
    snap = api.set_options({**options, "linked_styles": [700, 300], "weight_elidable": " Book "})
    assert snap["options"]["linked_styles"] == [300, 700]
    assert snap["options"]["weight_elidable"] == "Book"
    with pytest.raises(ValueError):
        api.set_options({**options, "linked_styles": [400, 400]})
    snap = api.set_options({**options, "exclude_name_ids": [3, 5]})
    assert snap["options"]["exclude_name_ids"] == [3, 5]
    assert api.reset_options()["options"] == options
    # Options that are not the defaults are saved.
    api.set_options({**options, "alt_uid": True})
    api.save()
    assert (fonts_folder / "ftCLI_files" / "assistant_options.json").exists()


def test_write(fonts_folder: Path, tmp_path: Path) -> None:
    api = Api(str(fonts_folder), folder_dialog=lambda: str(tmp_path / "out"))
    api.initial()
    api.edit([0, 1, 2], "family", "Written")
    api.set_checked([0], False)
    out = api.pick_output_folder()
    assert out is not None
    result = api.write(out)
    report = result["report"]
    assert report["written"] == 2 and report["failed"] == 0
    assert sorted(f["file"] for f in report["fonts"]) == [
        "SourceSans3-It.otf",
        "SourceSans3-Regular.otf",
    ]
    assert (tmp_path / "out" / "SourceSans3-Regular.otf").exists()
    # In place: the names are written, and writing again changes nothing.
    report = api.write()["report"]
    assert report["written"] == 2
    snap = api.snapshot()
    assert snap is not None and snap["rows"][2]["old"] == "Written Regular"
    assert api.write()["report"]["unchanged"] == 2


def test_write_only_selected(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0, 1, 2], "family", "Written")
    api.set_checked([1], False)
    # Rows 1 (skipped) and 2 are selected: only row 2 is written.
    report = api.write(None, [1, 2])["report"]
    assert [f["file"] for f in report["fonts"]] == ["SourceSans3-Regular.otf"]
    assert report["written"] == 1
    snap = api.snapshot()
    assert snap is not None
    assert [r["checked"] for r in snap["rows"]] == [True, False, True]
    # The others are written later.
    assert api.write()["report"]["written"] == 1


def test_write_refuses_collisions(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0, 1, 2], "family", "Same")
    api.edit([0, 1, 2], "slope", "upright")
    api.edit([0, 1, 2], "weight", 400)
    with pytest.raises(ValueError, match="Nothing was written"):
        api.write()


def test_plain_warning() -> None:
    cli = (
        "is_bold is false in the fonts data, but the bold flag is set only for the bold weight "
        "of --linked-styles: bold flag set"
    )
    assert "--linked-styles" not in plain_warning(cli)
    assert plain_warning(cli.replace("flag set", "flag cleared")).startswith(
        "The bold flag was set"
    )
    assert plain_warning("Name shortened") == "Name shortened"


def test_preview(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([2], "family", "Previewed")
    preview = api.preview(2)
    family = next(line for line in preview["lines"] if line["label"] == "Family name (ID 1)")
    assert family["new"] == "Previewed" and family["changed"] is True
    with pytest.raises(ValueError, match="No row"):
        api.preview(99)


def test_details(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snapshot = api.initial()
    assert snapshot is not None
    cff_row = next(r["id"] for r in snapshot["rows"] if r["file"] == "SourceSans3-Regular.otf")
    before = (fonts_folder / "SourceSans3-Regular.otf").read_bytes()
    api.edit([cff_row], "family", "Detailed")
    details = api.details(cff_row)
    sections = {s["title"]: s for s in details["sections"]}
    assert list(sections) == ["Names written", "Other names", "CFF names", "OS/2", "head", "post"]
    assert sections["Other names"]["compact"] and not sections["Names written"]["compact"]
    assert all(not line["label"].startswith("1 ·") for line in sections["Other names"]["lines"])
    family = next(
        line for line in sections["Names written"]["lines"] if line["label"] == "1 · Family name"
    )
    assert family["old"] == "Source Sans 3" and family["new"] == "Detailed" and family["changed"]
    names = sections["Names written"]["lines"] + sections["Other names"]["lines"]
    assert any(line["other_platform"] for line in names)
    # CFF names are written only with the option on.
    assert sections["CFF names"]["note"]
    assert not any(line["changed"] for line in sections["CFF names"]["lines"])
    options = dict(snapshot["options"], cff=True)
    api.set_options(options)
    cff = {line["field"]: line for line in api.details(cff_row)["sections"][2]["lines"]}
    assert cff["CFF.FamilyName"]["new"] == "Detailed" and cff["CFF.FamilyName"]["changed"]
    # The values are named in words, with the field of the table next to them.
    assert cff["CFF.FamilyName"]["label"] == "Family name"
    os2 = {line["field"]: line["label"] for line in sections["OS/2"]["lines"]}
    assert os2["OS/2.usWeightClass"] == "Weight class" and os2["OS/2.fsSelection"] == "Style flags"
    # Nothing is written to the font.
    assert (fonts_folder / "SourceSans3-Regular.otf").read_bytes() == before
    with pytest.raises(ValueError, match="No row"):
        api.details(99)


def test_close(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0], "family", "Kept")
    assert api.close() is None
    assert api.snapshot() is None
    # The change was saved when it was made.
    assert Api(str(fonts_folder)).initial()["rows"][0]["family"] == "Kept"  # type: ignore[index]
    with pytest.raises(RuntimeError, match="No fonts folder"):
        api.preview(0)


def test_revert_a_new_project(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0], "family", "Reverted")
    assert (fonts_folder / "ftCLI_files").is_dir()
    snap = api.revert()
    # The project did not exist: its files and folder are gone, the rows come from the fonts.
    assert not (fonts_folder / "ftCLI_files").exists()
    assert snap["rows"][0]["family"] == "IBM Plex Sans"
    assert snap["revertable"] is False and snap["source"].startswith("New project")


def test_revert_a_saved_project(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0], "family", "Saved before")
    data = fonts_folder / "ftCLI_files" / "fonts_data.json"
    saved = data.read_bytes()
    api = Api(str(fonts_folder))
    api.initial()
    api.set_options(dict(api.snapshot()["options"], cff=True))  # type: ignore[index]
    api.edit([0], "family", "Changed after")
    assert data.read_bytes() != saved
    snap = api.revert()
    assert data.read_bytes() == saved
    assert not (fonts_folder / "ftCLI_files" / "assistant_options.json").exists()
    assert snap["rows"][0]["family"] == "Saved before"
    assert snap["options"]["cff"] is False


def test_write_updates_the_modified_date_on_request(fonts_folder: Path) -> None:
    def modified() -> int:
        return int(TTFont(fonts_folder / "SourceSans3-Regular.otf")["head"].modified)

    api = Api(str(fonts_folder))
    api.initial()
    before = modified()
    api.edit([2], "family", "Kept")
    assert api.write()["report"]["written"] >= 1
    assert modified() == before
    api.edit([2], "family", "Stamped")
    assert api.write(None, None, True, True)["report"]["written"] >= 1
    assert modified() > before


def test_write_keeps_the_table_order_on_request(fonts_folder: Path) -> None:
    path = fonts_folder / "SourceSans3-Regular.otf"

    def order() -> list[str]:
        with path.open("rb") as f:
            tables = SFNTReader(f).tables
            return [tag for tag, entry in sorted(tables.items(), key=lambda t: t[1].offset)]

    recommended = order()
    with path.open("rb") as f:
        data = BytesIO(f.read())
    with path.open("wb") as f:
        reorderFontTables(data, f, sorted(recommended))
    by_tag = order()
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([2], "family", "Kept")
    assert api.write(None, None, False)["report"]["written"] >= 1
    assert order() == by_tag
    api.edit([2], "family", "Ordered")
    assert api.write()["report"]["written"] >= 1
    assert order() == recommended


def test_autosave_failure_is_shown(fonts_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = Api(str(fonts_folder))
    api.initial()

    def fail(*_: object) -> None:
        raise PermissionError("read-only folder")

    monkeypatch.setattr(api, "_save", fail)
    snap = api.edit([0], "family", "In memory")
    assert snap["rows"][0]["family"] == "In memory"
    assert "read-only folder" in snap["save_error"]


def test_family_names_suggestions(tmp_path: Path) -> None:
    from fontTools.ttLib import TTFont

    folder = tmp_path / "fonts"
    folder.mkdir()
    for weight, word in ((400, ""), (800, "ExtraBold")):
        font = TTFont(Path(__file__).parent / "fixtures" / "fonts" / "IBMPlexSans-Bold.ttf")
        name = font["name"]
        for record in [r for r in name.names if r.nameID in (16, 17)]:
            name.removeNames(nameID=record.nameID)
        family = f"Test Sans {word}".strip()
        style = word or "Regular"
        name.setName(family, 1, 3, 1, 0x409)
        name.setName("Regular", 2, 3, 1, 0x409)
        name.setName(f"TestSans-{style}", 6, 3, 1, 0x409)
        font["OS/2"].usWeightClass = weight
        font.save(folder / f"TestSans-{style}.ttf")
    api = Api(str(folder))
    snap = api.initial()
    assert snap is not None
    hints = snap["family_names"]
    assert hints["dismissed"] is False
    assert [(s["old"], s["new"]) for s in hints["suggestions"]] == [
        ("Test Sans ExtraBold", "Test Sans")
    ]
    assert hints["suggestions"][0]["example"]["before"] == "Test Sans ExtraBold ExtraBold"
    assert hints["suggestions"][0]["example"]["after"] == "Test Sans ExtraBold"
    assert api.dismiss_family_names()["family_names"]["dismissed"] is True
    snap = api.apply_family_names([hints["suggestions"][0]["key"]])
    assert {r["family"] for r in snap["rows"]} == {"Test Sans"}
    assert snap["family_names"]["suggestions"] == []


def test_super_family_says_how_many_fonts_it_changes(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    assert snap is not None
    # No width and no optical size: the option has nothing to move.
    assert snap["super_family"] == {"fonts": 0, "possible": False}
    assert api.edit([2], "optical", "Display")["super_family"] == {"fonts": 1, "possible": True}
    # The same with the option on: it is the difference it makes.
    snap = api.set_options({**snap["options"], "super_family": True})
    assert snap["super_family"] == {"fonts": 1, "possible": True}
    # A skipped font doesn't count, nor do names that are not written.
    assert api.set_checked([2], False)["super_family"]["fonts"] == 0
    api.set_checked([2], True)
    snap = api.set_options({**snap["options"], "exclude_name_ids": [3, 4, 6, 16, 17, 21, 22]})
    assert snap["super_family"] == {"fonts": 0, "possible": True}


def test_no_family_names_suggestions_on_the_fixtures(fonts_folder: Path) -> None:
    snap = Api(str(fonts_folder)).initial()
    assert snap is not None
    assert snap["family_names"]["suggestions"] == snap["family_names"]["proposals"] == []


def _opened(folder: Path) -> Api:
    api = Api(str(folder))
    api.initial()
    return api


def test_undo_and_redo(fonts_folder: Path) -> None:
    api = _opened(fonts_folder)
    snap = api.snapshot()
    assert snap is not None and snap["undo"] is None and snap["redo"] is None
    first = snap["rows"]
    snap = api.edit([1, 2], "family", "Test Sans")
    assert snap["undo"] == "Family of 2 fonts"
    snap = api.edit([2], "weight", 700)
    assert snap["undo"] == "Weight of 1 font"
    # A change that changes nothing is no step.
    assert api.edit([2], "weight", 700)["undo"] == "Weight of 1 font"
    snap = api.travel(True)
    assert snap["rows"][2]["weight"] == first[2]["weight"]
    assert snap["undo"] == "Family of 2 fonts" and snap["redo"] == "Weight of 1 font"
    # Undo is saved, as every change.
    data = json.loads((fonts_folder / "ftCLI_files" / "fonts_data.json").read_text())
    assert "Test Sans" in json.dumps(data)
    snap = api.travel(False)
    assert snap["rows"][2]["weight"] == 700 and snap["redo"] is None
    api.travel(True)
    snap = api.travel(True)
    assert [r["family"] for r in snap["rows"]] == [r["family"] for r in first]
    assert snap["undo"] is None
    with pytest.raises(ValueError):
        api.travel(True)
    # A new change drops what Redo had.
    snap = api.set_checked([0], False)
    assert snap["undo"] == "Don’t write: 1 font" and snap["redo"] is None


def test_undo_covers_the_mapping_and_the_options(fonts_folder: Path) -> None:
    api = _opened(fonts_folder)
    snap = api.snapshot()
    assert snap is not None
    options, weights = snap["options"], snap["mapping"]["weights"]
    api.set_mapping("weights", [w if w[0] != 700 else [700, "Hv", "Heavy"] for w in weights])
    snap = api.set_options({**options, "alt_uid": True})
    assert snap["undo"] == "Naming options"
    snap = api.travel(True)
    assert snap["options"] == options and snap["undo"] == "Styles mapping: weights"
    snap = api.travel(True)
    assert snap["mapping"]["weights"] == weights
    # Reading again rows that are as the fonts have them changes nothing.
    assert api.rebuild()["undo"] is None
    api.edit([0], "weight", 900)
    snap = api.rebuild()
    assert snap["undo"] == "Read the fonts again"
    assert api.travel(True)["rows"][0]["weight"] == 900


def test_writing_over_the_fonts_ends_the_steps_of_the_changes(
    fonts_folder: Path, tmp_path: Path
) -> None:
    api = _opened(fonts_folder)
    api.edit([0, 1, 2], "family", "Written")
    # Copies: the fonts are as they were, Undo stays.
    assert api.write(str(tmp_path / "out"))["snapshot"]["undo"] == "Family of 3 fonts"
    result = api.write()
    snap = result["snapshot"]
    # Undo now takes back the write itself.
    assert result["report"]["undoable"] is True
    assert snap["undo"] == "Write to 3 fonts" and snap["redo"] is None


def test_a_write_over_the_fonts_is_taken_back(fonts_folder: Path, tmp_path: Path) -> None:
    api = _opened(fonts_folder)
    files = sorted(p for p in fonts_folder.iterdir() if p.is_file())
    original = {p: p.read_bytes() for p in files}
    api.edit([2], "family", "Renamed")
    assert api.write(str(tmp_path / "out"), [2])["report"]["undoable"] is False

    snap = api.write(None, [2])["snapshot"]
    written = {p: p.read_bytes() for p in files}
    assert sum(written[p] != original[p] for p in files) == 1
    assert snap["undo"] == "Write to 1 font" and not snap["rows"][2]["changed"]

    # The font is as it was, its names wait again, and the edit can be taken back as before.
    snap = api.travel(True)
    assert {p: p.read_bytes() for p in files} == original
    assert snap["rows"][2]["changed"]
    assert (snap["undo"], snap["redo"]) == ("Family of 1 font", "Write to 1 font")

    snap = api.travel(False)
    assert {p: p.read_bytes() for p in files} == written
    assert (snap["undo"], snap["redo"]) == ("Write to 1 font", None)

    # A font changed since can't be put back, and nothing is written.
    changed = next(p for p in files if written[p] != original[p])
    changed.write_bytes(written[changed] + b" ")
    with pytest.raises(RuntimeError, match="changed after this step"):
        api.travel(True)
    assert changed.read_bytes() == written[changed] + b" "


def test_a_saved_project_gets_rows_for_new_fonts(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    snap = api.initial()
    api.edit([0], "family", "Saved before")
    count = len(snap["rows"])
    # A font added to the folder after the project was saved: opened again, it has its row,
    # after the others, and the saved rows keep their changes.
    bold = next(fonts_folder.glob("*.ttf"))
    (fonts_folder / f"Copy-{bold.name}").write_bytes(bold.read_bytes())
    snap = Api(str(fonts_folder)).initial()
    files = [r["file"] for r in snap["rows"]]
    assert len(files) == count + 1 and files[-1].startswith("Copy-")
    assert snap["rows"][0]["family"] == "Saved before"


def test_help_opens_only_the_documentation(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    api = Api()
    assert api.open_link("https://github.com/ftCLI/FontNamingAssistant") == {"ok": True}
    for url in ("https://example.com", "http://github.com/ftCLI/", "file:///etc/passwd"):
        with pytest.raises(ValueError, match="documentation"):
            api.open_link(url)
    assert opened == ["https://github.com/ftCLI/FontNamingAssistant"]


def test_own_words_are_for_the_chosen_rows_only(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    initial = api.initial()
    assert initial is not None
    mapping = initial["mapping"]
    api.edit([1, 2], "family", "Test Sans")
    snap = api.edit_words([2], "weight", 720, "Fat", "Fattish")
    row = snap["rows"][2]
    assert (row["weight"], row["weightText"]) == (720, "720 · Fattish (Fat)")
    assert (row["new"], row["own"]) == ("Test Sans Fattish", ["weight"])
    assert snap["mapping"] == mapping
    assert snap["rows"][1]["own"] == []
    # Another class with its words of the mapping: a value like the others again.
    assert api.edit([2], "weight", 700)["rows"][2]["own"] == []
    # The words of a class that the mapping has.
    snap = api.edit_words([2], "width", 8, "Ex", "Extra")
    assert snap["rows"][2]["new"] == "Test Sans Extra Bold"
    assert snap["rows"][2]["own"] == ["width"]
    snap = api.edit_words([1], "slope", "oblique", "Sl", "Slanted")
    assert (snap["rows"][1]["slope"], snap["rows"][1]["slopeText"]) == ("oblique", "Slanted (Sl)")
    snap = api.edit_words([1], "optical", None, "Mic", "Micro")
    assert snap["rows"][1]["own"] == ["slope", "optical"]
    assert snap["undo"] == "Optical size of 1 font"
    assert api.travel()["rows"][1]["own"] == ["slope"]
    # They are in the project, opened again.
    again = Api(str(fonts_folder)).initial()
    assert again is not None and again["rows"][2]["own"] == ["width"]


@pytest.mark.parametrize(
    ("field", "value", "short", "long"),
    [
        ("weight", 1001, "A", "Aa"),
        ("weight", None, "A", "Aa"),
        ("width", 0, "A", "Aa"),
        ("slope", "upright", "A", "Aa"),
        ("weight", 500, "", "Aa"),
        ("colour", 1, "A", "Aa"),
    ],
)
def test_own_words_that_cannot_be(
    fonts_folder: Path, field: str, value: int | str | None, short: str, long: str
) -> None:
    api = Api(str(fonts_folder))
    before = api.initial()
    assert before is not None
    with pytest.raises(ValueError):
        api.edit_words([0], field, value, short, long)
    after = api.snapshot()
    assert after is not None and after["rows"] == before["rows"]


def test_proposed_words_are_added_together(tmp_path: Path) -> None:
    folder = tmp_path / "fonts"
    folder.mkdir()
    for size in ("100", "150"):
        font = TTFont(Path(__file__).parent / "fixtures" / "fonts" / "IBMPlexSans-Bold.ttf")
        name = font["name"]
        for name_id in (16, 17):
            name.removeNames(nameID=name_id)
        name.setName(f"Test Sans {size}", 1, 3, 1, 0x409)
        name.setName(f"TestSans{size}-Bold", 6, 3, 1, 0x409)
        font.save(folder / f"TestSans{size}-Bold.ttf")
    api = Api(str(folder))
    snap = api.initial()
    assert snap is not None
    keys = [p["key"] for p in snap["family_names"]["proposals"]]
    assert keys == ["optical:0:100", "optical:0:150"]
    snap = api.accept_family_proposals(keys)
    assert snap["undo"] == "Add 2 words to the styles mapping"
    assert snap["family_names"]["proposals"] == []
    snap = api.apply_family_names([s["key"] for s in snap["family_names"]["suggestions"]])
    assert [(r["family"], r["optical"]) for r in snap["rows"]] == [
        ("Test Sans", "100"),
        ("Test Sans", "150"),
    ]
    assert snap["super_family"]["fonts"] == 2
    with pytest.raises(ValueError):
        api.accept_family_proposals(keys)
