import json
from pathlib import Path

import pytest

from font_naming_assistant.api import Api, display_file_name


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
    assert snap["dirty"] is False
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


def test_edits_mark_the_project_dirty_and_change_the_names(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    snap = api.edit([1, 2], "family", "Test Sans")
    assert {r["family"] for r in snap["rows"][1:]} == {"Test Sans"}
    assert snap["dirty"] is True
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


def test_collisions_are_marked(fonts_folder: Path) -> None:
    api = Api(str(fonts_folder))
    api.initial()
    api.edit([0, 1, 2], "family", "Same")
    snap = api.edit([0, 1, 2], "slope", "upright")
    snap = api.edit([0, 1, 2], "weight", 400)
    assert snap["collisions"]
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
    assert snap["dirty"] is False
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
