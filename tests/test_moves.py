"""Renaming several files at once (``moves.py``)."""

from pathlib import Path

import pytest

from font_naming_assistant.moves import move_all


def _files(folder: Path, names: str) -> None:
    for name in names.split():
        (folder / name).write_text(name)


def _content(folder: Path) -> dict[str, str]:
    return {p.name: p.read_text() for p in folder.iterdir()}


def _move(folder: Path, **moves: str) -> dict[str, str]:
    failed = move_all({folder / a: folder / b for a, b in moves.items()})
    return {p.name: reason for p, reason in failed.items()}


def test_a_name_that_another_file_leaves(tmp_path: Path) -> None:
    _files(tmp_path, "a b")
    assert _move(tmp_path, a="b", b="c") == {}
    assert _content(tmp_path) == {"b": "a", "c": "b"}


def test_files_that_swap_their_names(tmp_path: Path) -> None:
    _files(tmp_path, "a b c d e")
    assert _move(tmp_path, a="b", b="a", c="d", d="e", e="c") == {}
    assert _content(tmp_path) == {"b": "a", "a": "b", "d": "c", "e": "d", "c": "e"}


def test_no_file_is_replaced(tmp_path: Path) -> None:
    _files(tmp_path, "a b c")
    # "b" can't take the name of "c", so "a" can't take the name of "b".
    assert _move(tmp_path, a="b", b="c") == {
        "a": "b is there already",
        "b": "c is there already",
    }
    assert _content(tmp_path) == {"a": "a", "b": "b", "c": "c"}


def test_only_the_case_changes(tmp_path: Path) -> None:
    _files(tmp_path, "font")
    assert _move(tmp_path, font="Font") == {}
    assert _content(tmp_path) == {"Font": "font"}


def test_a_file_that_cannot_be_renamed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _files(tmp_path, "a b c")
    rename = Path.rename

    def refuse(self: Path, target: Path) -> Path:
        if self.name == "b":
            raise PermissionError(13, "Permission denied")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", refuse)
    # The cycle can't be closed: "a", that had stepped aside, has its name again.
    assert set(_move(tmp_path, a="b", b="a", c="d")) == {"a", "b"}
    assert _content(tmp_path) == {"a": "a", "b": "b", "d": "c"}
