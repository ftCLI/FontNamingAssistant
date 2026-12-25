"""The files renamed to match the PostScript name of their fonts: which ones, and to what."""

import re
from dataclasses import dataclass
from pathlib import Path

from font_naming_assistant.project.apply import copy_folder
from font_naming_assistant.project.state import NamesCache, ProjectState

#: The extension of a font by the first bytes of its file.
EXTENSIONS = {
    b"OTTO": ".otf",
    b"wOFF": ".woff",
    b"wOF2": ".woff2",
    b"\0\1\0\0": ".ttf",
    b"true": ".ttf",
}
#: What a file name can't have, or be, on Windows (the other systems allow more).
_NOT_IN_A_FILE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]|[. ]$')
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.IGNORECASE)


@dataclass
class Rename:
    """A font whose file doesn't have the name of its PostScript name."""

    #: The index of its row.
    row: int
    file: Path
    #: The folder of the file, or of its copy.
    folder: Path
    #: The name it gets; empty when the font has none to give.
    name: str
    #: Why it keeps its name.
    problem: str = ""

    @property
    def target(self) -> Path:
        return self.folder / self.name


def extension_of(file: Path) -> str | None:
    """
    The extension of a font by what it is (the one it has, if it is that in any case); ``None``
    for a file that is not a font or can't be read.
    """
    try:
        with file.open("rb") as f:
            extension = EXTENSIONS.get(f.read(4))
    except OSError:
        return None
    return file.suffix if extension == file.suffix.lower() else extension


def _name_problem(name: str) -> str:
    if not name:
        return "The font has no PostScript name"
    if _NOT_IN_A_FILE_NAME.search(name) or _RESERVED.match(name):
        return f"A file can't be named {name}"
    return ""


def plan_renames(
    state: ProjectState,
    names: NamesCache,
    ids: list[int] | None = None,
    output_dir: Path | None = None,
) -> list[Rename]:
    """
    The files that get another name when the checked rows (with ``ids``, only those among them) are
    written: the PostScript name the font has after writing, with the extension of its kind. With
    ``output_dir`` the names are those of the copies.

    A file whose new name is taken keeps its own (``problem``): by another font of the batch, or by
    a file that stays where it is. Names that differ only by case are the same, as on Windows and
    macOS.
    """
    chosen = None if ids is None else set(ids)
    renames: list[Rename] = []
    for i, row in enumerate(state.rows):
        if not row.selected or (chosen is not None and i not in chosen):
            continue
        file = state.project.font_file(row).resolve()
        extension = extension_of(file)
        if extension is None:
            continue
        folder = file.parent
        if output_dir is not None:
            folder = copy_folder(file, state.project.root, output_dir)
        postscript = names.names(state, row).postscript
        problem = _name_problem(postscript)
        name = "" if problem else postscript + extension
        if name != file.name:
            renames.append(Rename(i, file, folder, name, problem))

    there = _files_there(state, renames, in_place=output_dir is None)
    while _find_taken(renames, there, in_place=output_dir is None):
        pass
    return renames


def _files_there(
    state: ProjectState, renames: list[Rename], in_place: bool
) -> dict[Path, dict[str, set[str]]]:
    """
    The files of each folder that can't be replaced, by their name without case. In the folder of
    the copies they are the fonts of the project: a copy replaces any other file, as it always did.
    """
    fonts = {state.project.font_file(row).resolve() for row in state.rows}
    there: dict[Path, dict[str, set[str]]] = {}
    for folder in {r.folder for r in renames}:
        files = there[folder] = {}
        if not folder.is_dir():
            continue
        for path in folder.iterdir():
            if in_place or path.resolve() in fonts:
                files.setdefault(path.name.casefold(), set()).add(path.name)
    return there


def _find_taken(
    renames: list[Rename], there: dict[Path, dict[str, set[str]]], in_place: bool
) -> bool:
    """Mark the renames whose name is taken; whether there were any (others can follow)."""
    going = [r for r in renames if not r.problem]
    leaving = {r.file for r in going} if in_place else set()
    wanted: dict[tuple[Path, str], list[Rename]] = {}
    for r in going:
        wanted.setdefault((r.folder, r.name.casefold()), []).append(r)
    found = False
    for r in going:
        others = [o for o in wanted[r.folder, r.name.casefold()] if o is not r]
        staying = [
            name
            for name in there[r.folder].get(r.name.casefold(), ())
            if (r.folder / name) != r.file and (r.folder / name) not in leaving
        ]
        if others:
            r.problem = f"{others[0].file.name} would be named {others[0].name} too"
        elif staying:
            r.problem = f"There is already a file named {staying[0]}"
        found = found or bool(r.problem)
    return found
