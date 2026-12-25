"""The files renamed to match the PostScript name of their fonts, when they are written."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from foundrytools_cli.lib.core.font import Font

from font_naming_assistant.api import Api

FIXTURES = Path(__file__).parent / "fixtures" / "fonts"
BOLD, REGULAR, ITALIC = "IBMPlexSans-Bold.ttf", "SourceSans3-Regular.otf", "SourceSans3-It.otf"


def _folder(tmp_path: Path, **fonts: str) -> Path:
    """A folder with fonts under other names: ``_folder(tmp_path, a=BOLD)`` has a.ttf."""
    folder = tmp_path / "fonts"
    folder.mkdir()
    for name, font in fonts.items():
        shutil.copy(FIXTURES / font, folder / (name + Path(font).suffix))
    return folder


def _open(folder: Path) -> Api:
    api = Api(str(folder))
    api.initial()
    return api


def _fonts(folder: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _row(api: Api, file: str) -> int:
    snap = api.snapshot()
    assert snap is not None
    return next(r["id"] for r in snap["rows"] if r["file"] == file)


def _files(snap: dict[str, Any] | None) -> list[str]:
    assert snap is not None
    return sorted(r["file"] for r in snap["rows"])


def _saved(folder: Path) -> list[str]:
    data = json.loads((folder / "ftCLI_files" / "fonts_data.json").read_text("utf-8"))
    return sorted(row["file_name"] for row in data["fonts"])


def _problems(api: Api, *args: Any) -> dict[str, tuple[str, str]]:
    return {r["file"]: (r["name"], r["problem"]) for r in api.file_names(*args)}


def test_write_renames_and_undo_gives_the_names_back(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR, c=ITALIC)
    original = _fonts(folder)
    api = _open(folder)
    api.edit([0, 1, 2], "family", "Acme")
    new = ["Acme-Bold.ttf", "Acme-Italic.otf", "Acme-Regular.otf"]
    assert _problems(api) == {
        "a.ttf": (new[0], ""),
        "b.otf": (new[2], ""),
        "c.otf": (new[1], ""),
    }

    result = api.write(rename=True)
    written = _fonts(folder)
    assert sorted(written) == new == _files(result["snapshot"]) == _saved(folder)
    assert result["report"]["renamed"] == 3 and result["report"]["undoable"]
    assert result["snapshot"]["undo"] == "Write to 3 fonts, rename 3 files"
    assert api.file_names() == []
    with Font(folder / new[0]) as font:
        assert font.t_name.get_debug_name(6) == "Acme-Bold"

    snap = api.travel(True)
    assert _fonts(folder) == original
    assert _files(snap) == sorted(original) == _saved(folder)
    # The changes made before the write are there again, on the files as they were.
    assert snap["undo"] == "Family of 3 fonts"
    assert _files(api.travel(True)) == sorted(original)
    assert _files(api.travel(False)) == sorted(original)

    api.travel(False)
    assert _fonts(folder) == written
    assert _files(api.snapshot()) == new == _saved(folder)


def test_a_font_that_does_not_change_is_renamed_not_written(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    api = _open(folder)
    api.write()
    written = _fonts(folder)
    result = api.write(rename=True)
    assert (result["report"]["written"], result["report"]["renamed"]) == (0, 2)
    assert result["snapshot"]["undo"] == "Rename 2 files"
    assert _fonts(folder) == {
        "IBMPlexSans-Bold.ttf": written["a.ttf"],
        "SourceSans3-Regular.otf": written["b.otf"],
    }
    api.travel(True)
    assert _fonts(folder) == written


def test_skipped_and_not_selected_fonts_keep_their_files(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR, c=ITALIC)
    api = _open(folder)
    api.set_checked([0], False)
    assert list(_problems(api, None, [0, 1])) == ["b.otf"]
    api.write(None, [0, 1], rename=True)
    assert sorted(_fonts(folder)) == ["SourceSans3-Regular.otf", "a.ttf", "c.otf"]


def test_fonts_that_swap_their_names(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=REGULAR, b=ITALIC)
    (folder / "a.otf").rename(folder / "SourceSans3-Italic.otf")
    (folder / "b.otf").rename(folder / "SourceSans3-Regular.otf")
    original = _fonts(folder)
    api = _open(folder)
    assert all(not problem for _, problem in _problems(api).values())
    api.write(rename=True)
    with Font(folder / "SourceSans3-Italic.otf") as font:
        assert font.flags.is_italic
    api.travel(True)
    assert _fonts(folder) == original


def test_a_name_taken_by_a_file_that_stays(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD)
    # The same name but for the case, on every system.
    other = folder / "ibmplexsans-bold.TTF"
    other.write_bytes(b"not a font")
    api = _open(folder)
    reason = f"There is already a file named {other.name}"
    assert _problems(api) == {"a.ttf": (BOLD, reason)}
    result = api.write(rename=True)
    # The font is written, its file keeps its name and the report says why.
    assert (result["report"]["written"], result["report"]["renamed"]) == (1, 0)
    assert result["report"]["fonts"][0]["name_problem"] == reason
    assert sorted(_fonts(folder)) == ["a.ttf", other.name]
    assert other.read_bytes() == b"not a font"


def test_without_a_postscript_name_to_write(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    with Font(folder / "a.ttf") as font:
        font.t_name.remove_names([6])
        font.save(folder / "a.ttf")
    api = _open(folder)
    options = api.snapshot()["options"]  # type: ignore[index]
    api.set_options({**options, "exclude_name_ids": [6]})
    # Excluded, the name is the one the font has.
    assert _problems(api) == {
        "a.ttf": ("", "The font has no PostScript name"),
        "b.otf": (REGULAR, ""),
    }


def test_two_fonts_with_one_name_keep_their_files(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=REGULAR, b=REGULAR)
    api = _open(folder)
    api.edit([1], "weight", 700)
    options = api.snapshot()["options"]  # type: ignore[index]
    api.set_options({**options, "exclude_name_ids": [6]})
    assert _problems(api) == {
        "a.otf": (REGULAR, f"b.otf would be named {REGULAR} too"),
        "b.otf": (REGULAR, f"a.otf would be named {REGULAR} too"),
    }
    api.write(rename=True)
    assert sorted(_fonts(folder)) == ["a.otf", "b.otf"]


def test_the_extension_is_that_of_the_font(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=REGULAR, b=BOLD)
    (folder / "a.otf").rename(folder / "a.ttf")
    (folder / "b.ttf").rename(folder / "b.TTF")
    api = _open(folder)
    api.edit([0, 1], "family", "Acme")
    # Not renamed, a font is written over its own file, whatever its extension.
    api.write()
    assert sorted(_fonts(folder)) == ["a.ttf", "b.TTF"]
    with Font(folder / "a.ttf") as font:
        assert font.t_name.get_debug_name(6) == "Acme-Regular"
    api.write(rename=True)
    assert sorted(_fonts(folder)) == ["Acme-Bold.TTF", "Acme-Regular.otf"]


def test_copies_get_the_names(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    api = _open(folder)
    api.write(None, [_row(api, "b.otf")])
    original = _fonts(folder)
    out = tmp_path / "out"
    result = api.write(str(out), rename=True)
    # Also the font that doesn't change, as it is.
    assert sorted(_fonts(out)) == [BOLD, REGULAR]
    assert (out / REGULAR).read_bytes() == original["b.otf"]
    assert result["report"]["renamed"] == 2 and not result["report"]["undoable"]
    assert _fonts(folder) == original and _files(result["snapshot"]) == ["a.ttf", "b.otf"]
    # Again: the copies are replaced, not numbered.
    api.write(str(out), rename=True)
    assert sorted(_fonts(out)) == [BOLD, REGULAR]


def test_a_copy_never_replaces_a_font_of_the_folder(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    (folder / "b.otf").rename(folder / BOLD)
    api = _open(folder)
    api.set_checked([_row(api, BOLD)], False)
    original = _fonts(folder)
    assert "already" in _problems(api, str(folder))["a.ttf"][1]
    api.write(str(folder), rename=True)
    assert _fonts(folder)[BOLD] == original[BOLD]


def test_revert_follows_the_files(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    _open(folder).edit([0], "family", "Before")
    api = _open(folder)
    api.edit([0], "family", "First")
    api.write(rename=True)
    api.edit([0], "family", "Second")
    api.write(rename=True)
    assert "Second-Bold.ttf" in _fonts(folder)
    for _ in range(2):
        snap = api.revert()
        assert _files(snap) == ["Second-Bold.ttf", REGULAR] == _saved(folder)
        assert snap["rows"][_row(api, "Second-Bold.ttf")]["family"] == "Before"


def test_undo_is_refused_when_the_old_name_is_taken(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    api = _open(folder)
    api.write(rename=True)
    (folder / "a.ttf").write_bytes(b"new")
    now = _fonts(folder)
    with pytest.raises(RuntimeError, match=r"Another file is now named a\.ttf"):
        api.travel(True)
    assert _fonts(folder) == now and _files(api.snapshot()) == [BOLD, REGULAR]


def test_the_files_are_as_they_were_when_undo_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _folder(tmp_path, a=BOLD, b=REGULAR)
    api = _open(folder)
    api.write(rename=True)
    now = _fonts(folder)
    rename = Path.rename

    def refuse(self: Path, target: Path) -> Path:
        if self.name == REGULAR:
            raise PermissionError(13, "Permission denied")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", refuse)
    with pytest.raises(RuntimeError, match="can't be renamed: Permission denied"):
        api.travel(True)
    assert _fonts(folder) == now
    monkeypatch.undo()
    assert _files(api.travel(True)) == ["a.ttf", "b.otf"]


def test_a_change_of_case_is_a_rename(tmp_path: Path) -> None:
    folder = _folder(tmp_path, a=BOLD)
    api = _open(folder)
    name = api.file_names()[0]["name"]
    (folder / "a.ttf").rename(folder / name.lower())
    api = _open(folder)
    assert api.write(None, None, True, False, True)["report"]["renamed"] == 1
    assert list(_fonts(folder)) == _files(api.snapshot()) == [name]
    api.travel(True)
    assert list(_fonts(folder)) == _files(api.snapshot()) == [name.lower()]
    api.travel(False)
    api.revert()
    assert _files(api.snapshot()) == [name]
