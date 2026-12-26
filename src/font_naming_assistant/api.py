"""
The Python side of the interface: every public method of :class:`Api` can be called from the
page (``window.pywebview.api.<name>(...)`` in the app window, ``POST /api/<name>`` in browser
mode) and returns plain JSON data.

The page never keeps a state of its own: after each change it gets a new :meth:`Api.snapshot`.
"""

import contextlib
import copy
import threading
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from foundrytools_cli.lib.assistant.fonts_data import (
    SOURCE_FAMILY_SUBFAMILY,
    SOURCE_FILE_NAME,
    SOURCES,
    FontRow,
    FontsDataError,
    relative_file_name,
    resolve_file_name,
    row_from_font,
)
from foundrytools_cli.lib.assistant.naming import (
    NAME_IDS,
    SHORTEN_OPTICAL_IDS,
    SHORTEN_SLOPE_IDS,
    SHORTEN_WEIGHT_IDS,
    SHORTEN_WIDTH_IDS,
    NamingOptions,
)
from foundrytools_cli.lib.assistant.session import options_from_dict, options_to_dict
from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping, StyleWords
from foundrytools_cli.lib.batch import FontStatus, SaveOptions
from foundrytools_cli.lib.core.font import Font

from font_naming_assistant import history
from font_naming_assistant.moves import move_all
from font_naming_assistant.project import edits, family_names, other_names
from font_naming_assistant.project.apply import (
    CollisionError,
    apply_rows,
    find_collisions,
    find_similar_names,
)
from font_naming_assistant.project.details import font_details
from font_naming_assistant.project.file_names import plan_renames
from font_naming_assistant.project.state import (
    NamesCache,
    ProjectState,
    RowNames,
    Source,
    colliding_rows,
    default_options,
    open_project,
    preview_lines,
    similar_rows,
)
from font_naming_assistant.project.values import FontValues

Json = dict[str, Any]

#: The files that can be fonts of the folder.
FONT_SUFFIXES = {".ttf", ".otf", ".woff", ".woff2"}

#: What the style is detected from: the family and the style of the columns, by those
#: names (the best ones of the font: name IDs 21 and 22, or 16 and 17, or 1 and 2).
RECALC_SOURCES = {**SOURCES, SOURCE_FAMILY_SUBFAMILY: "Family + style"}
#: What the page says about where the rows come from.
SOURCE_TEXT = {
    Source.SCANNED: "New project: read from the fonts, nothing saved yet",
    Source.SAVED: "Project in ftCLI_files",
    Source.LEGACY: "Project from fonts_data.csv: it is saved as JSON",
}


#: The kinds of entries of the styles mapping, as the page names them.
MAPPING_KINDS = ("weights", "widths", "slopes", "optical")
#: The usWeightClass and usWidthClass ranges.
CLASS_RANGES = {"weights": (1, 1000), "widths": (1, 9)}
#: The option of the word left out of the names, for the kinds of the mapping that have one,
#: and the fields of a row that hold the class (none for optical sizes) and the two words.
ELIDABLE = {
    "weights": ("weight_elidable", "us_weight_class", "wgt", "weight"),
    "widths": ("width_elidable", "us_width_class", "wdt", "width"),
    "optical": ("optical_elidable", "", "opt", "optical"),
}


def words_from(short: str, long: str) -> StyleWords:
    """A (short, long) pair, ordered by length as the styles mapping keeps it."""
    short, long = str(short).strip(), str(long).strip()
    if not short or not long:
        raise ValueError("Both words are needed.")
    first, second = sorted((short, long), key=len)
    return first, second


def _words_by_key(mapping: StylesMapping, kind: str) -> dict[int, StyleWords]:
    """The entries of a kind, by class (weights, widths) or by order from 1 (optical sizes)."""
    if kind == "optical":
        return {i + 1: words for i, words in enumerate(mapping.optical_sizes)}
    return dict(getattr(mapping, kind))


def follow_elidable(state: ProjectState, kind: str, before: dict[int, StyleWords]) -> None:
    """
    The word left out of the names (Regular, Normal, an optical size) renamed in the mapping: the
    option takes the new word, and the rows that have the old one in that class get the new words,
    so that it is still left out of their names. The other words reach the rows on Detect style
    from.
    """
    if kind not in ELIDABLE:
        return
    option, class_field, short_field, long_field = ELIDABLE[kind]
    elidable = getattr(state.options, option).lower()
    after = _words_by_key(state.mapping, kind)
    for key, (old_short, old_long) in before.items():
        if old_long.lower() != elidable or key not in after or after[key] == (old_short, old_long):
            continue
        new_short, new_long = after[key]
        setattr(state.options, option, new_long)
        for row in state.rows:
            if class_field and getattr(row, class_field) != key:
                continue
            if getattr(row, long_field).lower() == old_long.lower():
                setattr(row, short_field, new_short)
                setattr(row, long_field, new_long)
        return


def mapping_to_json(mapping: StylesMapping) -> Json:
    return {
        "weights": [[k, *v] for k, v in sorted(mapping.weights.items())],
        "widths": [[k, *v] for k, v in sorted(mapping.widths.items())],
        "slopes": [["italic", *mapping.italic], ["oblique", *mapping.oblique]],
        "optical": [[i + 1, *v] for i, v in enumerate(mapping.optical_sizes)],
    }


def _fonts(count: int) -> str:
    return f"{count} font" if count == 1 else f"{count} fonts"


#: The fields of the rows as Undo names them.
FIELD_TITLES = {
    "family": "Family",
    "width": "Width",
    "weight": "Weight",
    "slope": "Slope",
    "optical": "Optical size",
}
#: The kinds of the styles mapping as Undo names them.
KIND_TITLES = {
    "weights": "weights",
    "widths": "widths",
    "slopes": "slopes",
    "optical": "optical sizes",
}


def _words(short: str, long: str) -> str:
    return long if not short or short == long else f"{long} ({short})"


def plain_warning(text: str) -> str:
    """The warnings of ``commit_row`` without the names of the CLI (fonts data, --linked-styles)."""
    if text.startswith("is_bold is ") and "bold flag set" in text:
        return (
            "The bold flag was not set in the font: set, as the bold weight of the linked styles."
        )
    if text.startswith("is_bold is ") and "bold flag cleared" in text:
        return (
            "The bold flag was set in the font: cleared, as only the bold weight of the "
            "linked styles has it."
        )
    return text


def display_file_name(file_name: str) -> str:
    """
    The file as the table shows it: relative to the fonts folder, as the fonts data stores it.
    A path the fonts data keeps absolute shows only the file name (the full path is a tooltip).
    """
    if PureWindowsPath(file_name).is_absolute() or PurePosixPath(file_name).is_absolute():
        return PureWindowsPath(file_name).name
    return file_name


#: How many steps Undo keeps.
HISTORY_LIMIT = 100


@dataclass
class Step:
    """A step of Undo or Redo: what the change did, and the project as it was on its other side."""

    title: str
    rows: list[FontRow]
    mapping: StylesMapping
    options: NamingOptions
    #: The changes to the other names.
    other: dict[str, other_names.Edits]

    @property
    def project(self) -> tuple[Any, ...]:
        return self.rows, self.mapping, self.options, self.other


@dataclass
class BeforeWrite:
    """What a write over the fonts ends, and Undo brings back with them."""

    undo: list[Step]
    #: The changes to the other names of the fonts written.
    other: dict[str, other_names.Edits]


#: Where the Help menu may go: the pages of the project and the documentation of ftcli.
HELP_LINKS = ("https://github.com/ftCLI/", "https://foundrytools-cli.readthedocs.io/")


class Api:
    """The project open in the window, and the actions on it."""

    def __init__(
        self,
        folder: str | None = None,
        recursive: bool = False,
        folder_dialog: Callable[[], str | None] | None = None,
    ) -> None:
        self._initial = folder
        self._recursive = recursive
        self._state: ProjectState | None = None
        self._names = NamesCache()
        #: Whether the project was saved since it was opened (Revert restores the files).
        self._saved_since_open = False
        #: Why the last automatic save failed, if it did.
        self._save_error = ""
        #: The project files as they were when the folder was opened (None: missing).
        self._opened_files: dict[Path, bytes | None] = {}
        self._opened: tuple[str, bool] | None = None
        #: The fonts renamed since the folder was opened: the file they had then, and now.
        self._renamed: dict[Path, Path] = {}
        #: Whether the family names suggestions were dismissed for the open folder.
        self._family_dismissed = False
        self._lock = threading.Lock()
        #: Shows the native folder dialog (the app window only). Private names are not
        #: exposed to the page.
        self._folder_dialog = folder_dialog
        #: Undo and Redo: every change to the rows, the styles mapping and the options.
        self._undo: list[Step] = []
        self._redo: list[Step] = []
        #: The writes over the fonts, which Undo takes back when no change is left to.
        self._writes = history.WriteHistory()

    # Folder ----------------------------------------------------------------------------------

    def initial(self) -> Json | None:
        """The project given on the command line, if any."""
        return self.open(self._initial, self._recursive) if self._initial else None

    def pick_folder(self, recursive: bool = False) -> Json | None:
        """Ask for a fonts folder and open it; ``None`` when the dialog is cancelled."""
        if self._folder_dialog is None:
            return None
        folder = self._folder_dialog()
        return self.open(folder, recursive) if folder else None

    def open(self, folder: str, recursive: bool = False) -> Json:
        """Open the project of a fonts folder (nothing is written)."""
        with self._lock:
            self._open(folder, recursive)
            return self._snapshot()

    def _open(self, folder: str, recursive: bool) -> None:
        self._state = open_project(Path(folder), recursive=recursive)
        self._names.clear()
        self._saved_since_open = False
        self._save_error = ""
        self._family_dismissed = False
        self._undo.clear()
        self._redo.clear()
        self._writes = history.WriteHistory()
        self._opened = (folder, recursive)
        self._renamed = {}
        self._opened_files = {
            file: file.read_bytes() if file.is_file() else None
            for file in self._project_files(self._state)
        }
        # Saved rows don't know the fonts added to the folder since (a conversion, a copy):
        # they get their rows, as scanning would give them. The project is saved on the next change.
        if self._state.source != Source.SCANNED:
            self._add_rows(self._folder_fonts(Path(folder), recursive))

    def _add_rows(self, paths: list[Path]) -> int:
        """A row, at the end, for each static font of ``paths`` that has none yet."""
        state = self._require()
        listed = {state.project.font_file(row).resolve() for row in state.rows}
        added: list[FontRow] = []
        for path in sorted(paths):
            if path.resolve() in listed:
                continue
            try:
                with Font(path) as font:
                    if font.is_variable:
                        continue
                    added.append(row_from_font(font, state.mapping, state.project.root))
            except Exception as e:  # noqa: BLE001 - a font that can't be read is reported
                state.errors.append(f"{path}: {e}")
        state.rows.extend(added)
        return len(added)

    @staticmethod
    def _folder_fonts(folder: Path, recursive: bool) -> list[Path]:
        found = folder.rglob("*") if recursive else folder.glob("*")
        return [p for p in found if p.is_file() and p.suffix.lower() in FONT_SUFFIXES]

    @staticmethod
    def _project_files(state: ProjectState) -> list[Path]:
        project = state.project
        return [
            project.styles_mapping_file,
            project.fonts_data_file,
            project.options_file,
            state.other_names_file.path,
        ]

    def close(self) -> None:
        """Close the open folder, back to the start. The changes are already saved."""
        with self._lock:
            self._state = None
            self._names.clear()
            self._writes = history.WriteHistory()
            self._opened = None
            self._opened_files = {}
            self._renamed = {}

    def revert(self) -> Json:
        """
        Put the project files back as they were when the folder was opened (removing the ones
        that did not exist), and read the project again. The fonts are not touched: the ones renamed
        since then keep their new files, and their rows follow them.
        """
        with self._lock:
            state = self._require()
            if self._opened is None:
                raise RuntimeError("No fonts folder is open.")
            for file, content in self._opened_files.items():
                if content is None:
                    file.unlink(missing_ok=True)
                else:
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(content)
            project_dir = state.project.project_dir
            if project_dir.is_dir() and not any(project_dir.iterdir()):
                project_dir.rmdir()
            self._follow_renamed(state)
            self._open(*self._opened)
            return self._snapshot()

    def _follow_renamed(self, state: ProjectState) -> None:
        """The project files just put back name the fonts as they were: the new files, instead."""
        project = state.project
        if not self._renamed:
            return
        file = state.other_names_file
        with contextlib.suppress(ValueError):
            file.save(_rename_edits(file.load(), self._renamed, project.root))
        if not project.fonts_data_source.exists():
            return
        try:
            rows = project.load_rows()
        except FontsDataError:
            # Unreadable when it was opened too: opening it says so.
            return
        if _rename_rows(rows, self._renamed, project.root):
            project.save_rows(rows)

    def _fonts_renamed(self, moves: dict[Path, Path]) -> None:
        """Fonts have new files: their rows follow them, and the project is saved at once."""
        if not moves:
            return
        state = self._require()
        _rename_rows(state.rows, moves, state.project.root)
        state.other = _rename_edits(state.other, moves, state.project.root)
        opened = {now: first for first, now in self._renamed.items()}
        first_files = {opened.get(source, source): target for source, target in moves.items()}
        self._renamed = {
            first: now
            for first, now in {**self._renamed, **first_files}.items()
            if str(first) != str(now)
        }
        self._changed()

    # State -----------------------------------------------------------------------------------

    def snapshot(self) -> Json | None:
        with self._lock:
            return self._snapshot() if self._state is not None else None

    def _require(self) -> ProjectState:
        if self._state is None:
            raise RuntimeError("No fonts folder is open.")
        return self._state

    def _snapshot(self) -> Json:
        state = self._require()
        names = [self._names.names(state, row) for row in state.rows]
        collisions = colliding_rows(state.rows, names)
        similar = similar_rows(state.rows, names)
        mapping = state.mapping
        super_family, super_family_possible = self._names.super_family_effect(state)
        return {
            "folder": str(state.project.root),
            "source": SOURCE_TEXT[state.source],
            "revertable": self._saved_since_open,
            # With no change to take back, Undo takes back the last write over the fonts.
            "undo": self._undo[-1].title if self._undo else self._writes.undo_title,
            "redo": self._redo[-1].title if self._redo else self._writes.redo_title,
            "save_error": self._save_error,
            "rows": [
                self._row(i, row, row_names, i in collisions, i in similar, mapping)
                for i, (row, row_names) in enumerate(zip(state.rows, names, strict=True))
            ],
            "collisions": find_collisions(state),
            "similar": find_similar_names(state),
            "errors": list(state.errors),
            "family_names": self._family_names(state, names),
            "uses_optical": any(row.optical or row.opt for row in state.rows),
            "super_family": {"fonts": super_family, "possible": super_family_possible},
            "mapping": mapping_to_json(mapping),
            "options": options_to_dict(state.options),
            "default_options": options_to_dict(default_options()),
            "name_ids": {
                "all": list(NAME_IDS),
                "shorten_width": list(SHORTEN_WIDTH_IDS),
                "shorten_weight": list(SHORTEN_WEIGHT_IDS),
                "shorten_slope": list(SHORTEN_SLOPE_IDS),
                "shorten_optical": list(SHORTEN_OPTICAL_IDS),
            },
            "choices": {
                "width": [[v, f"{v} · {_words(*w)}"] for v, w in sorted(mapping.widths.items())],
                "weight": [[v, f"{v} · {_words(*w)}"] for v, w in sorted(mapping.weights.items())],
                "slope": [[k, v] for k, v in edits.SLOPES.items()],
                "optical": [["", "None"]]
                + [[long, _words(short, long)] for short, long in mapping.optical_sizes],
                "recalc": [[k, v] for k, v in RECALC_SOURCES.items()],
            },
        }

    @staticmethod
    def _row(
        index: int,
        row: FontRow,
        names: RowNames,
        collision: bool,
        similar: bool,
        mapping: StylesMapping,
    ) -> Json:
        return {
            "id": index,
            "file": display_file_name(row.file_name),
            "path": row.file_name,
            "family": row.family_name,
            "width": row.us_width_class,
            "widthText": f"{row.us_width_class} · {_words(row.wdt, row.width)}",
            "weight": row.us_weight_class,
            "weightText": f"{row.us_weight_class} · {_words(row.wgt, row.weight)}",
            "slope": edits.slope_of(row),
            "slopeText": _words(row.slp, row.slope),
            "optical": row.optical,
            "opticalText": _words(row.opt, row.optical),
            "words": {
                "width": [row.wdt, row.width],
                "weight": [row.wgt, row.weight],
                "slope": [row.slp, row.slope],
                "optical": [row.opt, row.optical],
            },
            "own": edits.fields_with_own_words(row, mapping),
            "checked": row.selected,
            "old": names.current,
            "new": names.new,
            "ps": names.postscript,
            "psOld": names.current_postscript,
            "changed": names.changed,
            "changes": names.changes,
            "other": names.other,
            "warnings": names.warnings,
            "collision": collision,
            "similar": similar,
        }

    # Style words in the family names (experimental) ------------------------------------------

    def _family_analysis(self, state: ProjectState) -> family_names.Analysis:
        postscript = [self._names.current_name(state, row, 6) for row in state.rows]
        return family_names.analyze(state.rows, postscript, state.mapping)

    def _family_names(self, state: ProjectState, names: list[RowNames]) -> Json:
        analysis = self._family_analysis(state)
        suggestions = []
        for suggestion in analysis.suggestions:
            first = suggestion.rows[0]
            after = copy.deepcopy(state.rows[first])
            family_names.apply_change(after, analysis.changes[first], state.mapping)
            suggestions.append(
                {
                    "key": suggestion.key,
                    "old": suggestion.old,
                    "new": suggestion.new,
                    "rows": suggestion.rows,
                    "reasons": suggestion.reasons,
                    "example": {
                        "file": display_file_name(state.rows[first].file_name),
                        "before": names[first].new,
                        "after": self._names.names(state, after).new,
                    },
                }
            )
        return {
            "dismissed": self._family_dismissed,
            "suggestions": suggestions,
            "proposals": [
                {
                    "key": p.key,
                    "word": p.word,
                    "kind": p.kind,
                    "value": p.value,
                    "replaces": p.replaces,
                    "families": p.families,
                    "rows": p.rows,
                }
                for p in analysis.proposals
            ],
            "kept": analysis.kept,
        }

    def apply_family_names(self, keys: list[str]) -> Json:
        """Apply the family names suggestions with these keys (the others are left)."""
        with self._lock:
            state = self._require()
            before = self._copy()
            analysis = self._family_analysis(state)
            chosen = set(keys)
            for suggestion in analysis.suggestions:
                if suggestion.key in chosen:
                    for i in suggestion.rows:
                        family_names.apply_change(state.rows[i], analysis.changes[i], state.mapping)
            self._changed(before, "Clean family names")
            return self._snapshot()

    def accept_family_proposals(self, keys: list[str]) -> Json:
        """Put proposed words in the styles mapping, in one step; their rows get them."""
        with self._lock:
            state = self._require()
            before = self._copy()
            chosen = set(keys)
            proposals = [p for p in self._family_analysis(state).proposals if p.key in chosen]
            if not proposals:
                raise ValueError("This proposal no longer applies.")
            for proposal in proposals:
                family_names.accept_proposal(proposal, state.rows, state.mapping)
            what = f"“{proposals[0].word}”" if len(proposals) == 1 else f"{len(proposals)} words"
            self._changed(before, f"Add {what} to the styles mapping")
            return self._snapshot()

    def dismiss_family_names(self, value: bool = True) -> Json:
        """Hide (or show again) the family names suggestions until the folder is opened again."""
        with self._lock:
            self._require()
            self._family_dismissed = bool(value)
            return self._snapshot()

    # Edits -----------------------------------------------------------------------------------

    def set_checked(self, ids: list[int], value: bool) -> Json:
        """Check or uncheck rows (only the checked rows are written)."""
        with self._lock:
            state = self._require()
            before = self._copy()
            for i in ids:
                state.rows[i].selected = bool(value)
            self._changed(
                before, f"{'Write again' if value else 'Don’t write'}: {_fonts(len(ids))}"
            )
            return self._snapshot()

    def edit(self, ids: list[int], field: str, value: Any) -> Json:
        """Set the family, width, weight, slope or optical size of rows."""
        with self._lock:
            state = self._require()
            before = self._copy()
            for i in ids:
                row = state.rows[i]
                if field == "family":
                    if str(value).strip():
                        edits.set_family(row, str(value))
                elif field == "width":
                    edits.set_width(row, int(value), state.mapping)
                elif field == "weight":
                    edits.set_weight(row, int(value), state.mapping)
                elif field == "slope":
                    edits.set_slope(row, str(value), state.mapping)
                elif field == "optical":
                    edits.set_optical(row, str(value), state.mapping)
                else:
                    raise ValueError(f"Unknown field: {field}")
            self._changed(before, f"{FIELD_TITLES[field]} of {_fonts(len(ids))}")
            return self._snapshot()

    def edit_words(self, ids: list[int], field: str, value: Any, short: str, long: str) -> Json:
        """Set a value the styles mapping doesn't have, with its words, for some rows only."""
        words = words_from(short, long)
        with self._lock:
            state = self._require()
            before = self._copy()
            for i in ids:
                edits.set_words(state.rows[i], field, words, value)
            self._changed(before, f"{FIELD_TITLES[field]} of {_fonts(len(ids))}")
            return self._snapshot()

    def preview(self, row_id: int) -> Json:
        """What writing a row would write to its font, next to what the font has now."""
        with self._lock:
            state = self._require()
            if not 0 <= row_id < len(state.rows):
                raise ValueError(f"No row {row_id}.")
            lines, warnings = preview_lines(state, state.rows[row_id])
            return {
                "lines": [
                    {
                        "label": line.label,
                        "old": line.current,
                        "new": line.new,
                        "changed": line.changed,
                    }
                    for line in lines
                ],
                "warnings": warnings,
            }

    def details(self, row_id: int) -> Json:
        """The name records, CFF names, classes and flags of a font, now and after writing."""
        with self._lock:
            state = self._require()
            if not 0 <= row_id < len(state.rows):
                raise ValueError(f"No row {row_id}.")
            row = state.rows[row_id]
            try:
                details = font_details(state, row)
            except Exception as e:  # noqa: BLE001 - shown in the panel
                return {"file": display_file_name(row.file_name), "error": str(e)}
            return {
                "file": display_file_name(details.file),
                "summary": details.summary,
                "sections": [
                    {
                        "title": section.title,
                        "note": section.note,
                        "compact": section.compact,
                        "lines": [
                            {
                                "label": line.label,
                                "old": line.old,
                                "new": line.new,
                                "changed": line.changed,
                                "other_platform": line.other_platform,
                                "field": line.field,
                            }
                            for line in section.lines
                        ],
                    }
                    for section in details.sections
                ],
                "warnings": [plain_warning(w) for w in details.warnings],
            }

    def recalc(self, ids: list[int], source: int = SOURCE_FILE_NAME) -> Json:
        """Detect the style of rows in the file name or in a name of the font."""
        with self._lock:
            state = self._require()
            before = self._copy()
            keep = [row.selected for row in state.rows]
            chosen = set(ids)
            for i, row in enumerate(state.rows):
                row.selected = i in chosen
            try:
                state.project.recalc_rows(
                    state.rows,
                    int(source),
                    state.mapping,
                    on_error=lambda f, e: state.errors.append(f"{f}: {e}"),
                )
            finally:
                for row, checked in zip(state.rows, keep, strict=True):
                    row.selected = checked
            self._changed(before, f"Detect the style of {_fonts(len(chosen))}")
            return self._snapshot()

    def rebuild(self) -> Json:
        """Build all the rows again from the fonts; the changes to the rows are lost."""
        with self._lock:
            state = self._require()
            before = self._copy()
            state.rows[:] = state.project.scan_rows(
                state.mapping, on_error=lambda f, e: state.errors.append(f"{f}: {e}")
            )
            self._names.clear()
            self._changed(before, "Read the fonts again")
            return self._snapshot()

    def save(self) -> Json:
        """
        Write ``styles_mapping.json``, ``fonts_data.json`` and, when the options are not the
        defaults or the file exists, ``assistant_options.json``.
        """
        with self._lock:
            self._save()
            return self._snapshot()

    def _save(self) -> None:
        state = self._require()
        project = state.project
        project.save_styles_mapping(state.mapping)
        project.save_rows(state.rows)
        if state.options != default_options() or project.options_file.exists():
            project.save_options(state.options)
        state.other_names_file.save(state.other)
        state.has_mapping_file = True
        state.source = Source.SAVED
        self._saved_since_open = True
        self._save_error = ""

    def _copy(self, title: str = "") -> Step:
        """The project as it is now: rows, styles mapping, options and other names."""
        state = self._require()
        return Step(
            title,
            copy.deepcopy(state.rows),
            copy.deepcopy(state.mapping),
            copy.deepcopy(state.options),
            copy.deepcopy(state.other),
        )

    def _put(self, step: Step) -> None:
        """Put the project back as a step keeps it."""
        state = self._require()
        state.rows[:] = copy.deepcopy(step.rows)
        state.mapping = copy.deepcopy(step.mapping)
        state.options = copy.deepcopy(step.options)
        state.other = copy.deepcopy(step.other)
        self._names.clear()

    def _changed(self, before: Step | None = None, title: str = "") -> None:
        """
        Every change is saved at once: a failure is shown, the change is kept in memory. With
        ``before`` (the project before the change) the change is a step of Undo, unless it
        changed nothing.
        """
        if before is not None and before.project != self._copy().project:
            before.title = title
            self._undo.append(before)
            del self._undo[:-HISTORY_LIMIT]
            self._redo.clear()
        try:
            self._save()
        except OSError as e:
            self._save_error = f"The project could not be saved: {e}"

    def travel(self, back: bool = True) -> Json:
        """
        Undo (``back``) or Redo the last change to the rows, styles mapping or options. With no
        change left, the last write over the fonts: the fonts get the bytes they had before it
        (or after it), and the changes made before the write can be taken back again.
        """
        with self._lock:
            source, target = (self._undo, self._redo) if back else (self._redo, self._undo)
            if not source:
                written = self._writes.travel(back)
                if written is None:
                    raise ValueError(f"Nothing to {'undo' if back else 'redo'}.")
                # The names of the fonts are read again: the rows keep the new ones, which wait
                # again. Made again, the write ends the steps as it did.
                self._names.clear()
                extra: BeforeWrite = written.extra
                if not back:
                    self._drop_written(extra.other)
                self._fonts_renamed(
                    {
                        (font.path_after if back else font.path): (
                            font.path if back else font.path_after
                        )
                        for font in written.fonts
                        if font.renamed is not None
                    }
                )
                if back:
                    # The other names written wait again; a change made since stays.
                    state = self._require()
                    state.other = {**copy.deepcopy(extra.other), **state.other}
                self._undo[:] = extra.undo if back else []
                self._redo.clear()
                self._changed()
                return self._snapshot()
            step = source.pop()
            target.append(self._copy(step.title))
            self._put(step)
            self._changed()
            return self._snapshot()

    def _drop_written(self, written: dict[str, other_names.Edits]) -> None:
        """The other names just written no longer wait; those changed since do."""
        other = self._require().other
        for file, edits_written in written.items():
            if other.get(file) == edits_written:
                del other[file]

    # Other names -------------------------------------------------------------------------------

    def other_names(self, ids: list[int]) -> list[Json]:
        """
        The names that are not built from the family and the style, for some fonts: the values
        each has after writing with how many fonts have them, and how many fonts change.
        """
        with self._lock:
            state = self._require()
            fonts = []
            for i in ids:
                values = self._names.values(state, state.rows[i])
                after = other_names.values_with(values, state.edits_of(state.rows[i]))
                fonts.append((values, after))
            result = []
            for name in other_names.NAMES:
                having = [(v, after) for v, after in fonts if other_names.can_have(v, name)]
                if not having:
                    continue
                counts = Counter(other_names.shown(after, name) for _, after in having)
                languages: set[str] = set()
                for values, _ in having:
                    languages |= other_names.languages(values, name)
                result.append(
                    {
                        "key": name.key,
                        "label": name.label,
                        "field": name.field,
                        "group": name.group,
                        "lines": name.lines,
                        "url": name.url,
                        "cff": name.cff,
                        "fonts": len(having),
                        "values": [[value, count] for value, count in counts.most_common()],
                        "changed": sum(other_names.changes(v, a, name) for v, a in having),
                        "languages": len(languages),
                        "loses_mac": sum(other_names.loses_mac(v, a, name) for v, a in having),
                    }
                )
            return result

    def _edit_other(self, ids: list[int], title: str, edit: Callable[[Any, Any], object]) -> Json:
        """Change the other names of some fonts, each by its values and its edits: one step."""
        state = self._require()
        before = self._copy()
        count = 0
        # On copies: a value refused leaves every font as it was.
        after: dict[str, other_names.Edits] = {}
        for i in ids:
            row = state.rows[i]
            old = state.edits_of(row)
            new = dict(old)
            edit(self._names.values(state, row), new)
            after[row.file_name] = new
            count += new != old
        state.other = {f: e for f, e in {**state.other, **after}.items() if e}
        self._changed(before, title.format(_fonts(count)))
        # Long texts are cut in the rows: the page can't tell by itself how many fonts changed.
        return {**self._snapshot(), "edited": count}

    def set_other_name(self, ids: list[int], key: str, value: str | None) -> Json:
        """Give some fonts a text for a name; empty, the name is deleted in every language."""
        name = _other_name(key)
        text = value if value and value.strip() else None
        with self._lock:
            return self._edit_other(
                ids,
                f"{name.label} of {{}}",
                lambda values, waiting: other_names.set_value(values, waiting, name, text),
            )

    def take_back_other_name(self, ids: list[int], key: str) -> Json:
        """A name goes back to what the fonts have."""
        name = _other_name(key)
        with self._lock:
            return self._edit_other(
                ids,
                f"Take back {name.label} of {{}}",
                lambda _, waiting: other_names.take_back(waiting, name),
            )

    def delete_other_names(self, ids: list[int], keys: list[str]) -> Json:
        """Delete some names, in every language."""
        names = [_other_name(key) for key in keys]

        def delete(values: FontValues, waiting: other_names.Edits) -> None:
            for name in names:
                other_names.set_value(values, waiting, name, None)

        with self._lock:
            return self._edit_other(ids, "Delete names of {}", delete)

    def strip_other_names(self, ids: list[int]) -> Json:
        """Take away the spaces at the start and at the end of the names, in every language."""
        with self._lock:
            return self._edit_other(
                ids,
                "Strip spaces in {}",
                lambda values, waiting: other_names.change_texts(
                    values, waiting, other_names.NAMES, str.strip
                ),
            )

    def replace_other_names(self, ids: list[int], keys: list[str], find: str, replace: str) -> Json:
        """Replace a text in some names, in every language."""
        names = [_other_name(key) for key in keys]
        if not find:
            raise ValueError("Type the text to find.")
        with self._lock:
            return self._edit_other(
                ids,
                "Find and replace in {}",
                lambda values, waiting: other_names.change_texts(
                    values, waiting, names, lambda text: text.replace(find, replace)
                ),
            )

    def preview_replace(self, ids: list[int], keys: list[str], find: str, replace: str) -> Json:
        """What :meth:`replace_other_names` would do: the fonts it changes, and each text."""
        names = [_other_name(key) for key in keys]
        with self._lock:
            state = self._require()
            fonts = 0
            texts: dict[other_names.TextChange, int] = {}
            for i in ids if find else []:
                row = state.rows[i]
                found = other_names.change_texts(
                    self._names.values(state, row),
                    dict(state.edits_of(row)),
                    names,
                    lambda text: text.replace(find, replace),
                )
                fonts += any(not change.problem for change in found)
                # Once per font, also when several records have the text.
                for change in dict.fromkeys(found):
                    texts[change] = texts.get(change, 0) + 1
            return {
                "fonts": fonts,
                "texts": [
                    {
                        "label": change.name.label,
                        "old": change.old,
                        "new": change.new,
                        "problem": change.problem,
                        "fonts": count,
                    }
                    for change, count in texts.items()
                ],
            }

    # Styles mapping and options ----------------------------------------------------------------

    def set_mapping(self, kind: str, entries: list[list[Any]]) -> Json:
        """
        Replace one kind of entries of the styles mapping: ``[class, short, long]`` for weights
        and widths, ``[slope, short, long]`` for slopes, ``[order, short, long]`` for optical
        sizes. The rows are not changed, Detect style from applies the new words; but the word left
        out of the names follows at once (:func:`follow_elidable`).
        """
        with self._lock:
            state = self._require()
            step = self._copy()
            mapping = state.mapping
            before = _words_by_key(mapping, kind) if kind in ELIDABLE else {}
            if kind in CLASS_RANGES:
                low, high = CLASS_RANGES[kind]
                values: dict[int, StyleWords] = {}
                for value, short, long in entries:
                    number = int(value)
                    if not low <= number <= high:
                        raise ValueError(f"The class {number} is not between {low} and {high}.")
                    if number in values:
                        raise ValueError(f"The class {number} is there twice.")
                    values[number] = words_from(short, long)
                if not values:
                    raise ValueError("At least one class is needed.")
                setattr(mapping, kind, values)
            elif kind == "slopes":
                for slope, short, long in entries:
                    if slope not in ("italic", "oblique"):
                        raise ValueError(f"Unknown slope: {slope}")
                    setattr(mapping, slope, words_from(short, long))
            elif kind == "optical":
                mapping.optical_sizes = [words_from(short, long) for _, short, long in entries]
            else:
                raise ValueError(f"Unknown kind: {kind}")
            follow_elidable(state, kind, before)
            self._changed(step, f"Styles mapping: {KIND_TITLES[kind]}")
            return self._snapshot()

    def reset_mapping(self, kind: str) -> Json:
        """Restore the default entries of one kind of the styles mapping."""
        default = StylesMapping()
        with self._lock:
            state = self._require()
            step = self._copy()
            mapping = state.mapping
            before = _words_by_key(mapping, kind) if kind in ELIDABLE else {}
            if kind == "weights":
                mapping.reset_weights()
            elif kind == "widths":
                mapping.reset_widths()
            elif kind == "slopes":
                mapping.italic, mapping.oblique = default.italic, default.oblique
            elif kind == "optical":
                mapping.reset_optical_sizes()
            else:
                raise ValueError(f"Unknown kind: {kind}")
            follow_elidable(state, kind, before)
            self._changed(step, f"Default {KIND_TITLES[kind]} of the styles mapping")
            return self._snapshot()

    def set_options(self, values: Json) -> Json:
        """Replace the naming options with the values of the page (the keys of the JSON file)."""
        options = options_from_dict(values)
        if options.linked_styles is not None:
            regular, bold = options.linked_styles
            if regular == bold:
                raise ValueError("The regular and the bold weight must differ.")
            options.linked_styles = (min(regular, bold), max(regular, bold))
        for name in ("width_elidable", "weight_elidable", "optical_elidable"):
            setattr(options, name, getattr(options, name).strip())
        with self._lock:
            before = self._copy()
            self._require().options = options
            self._changed(before, "Naming options")
            return self._snapshot()

    def reset_options(self) -> Json:
        with self._lock:
            before = self._copy()
            self._require().options = default_options()
            self._changed(before, "Default naming options")
            return self._snapshot()

    # Help ------------------------------------------------------------------------------------

    def open_link(self, url: str) -> Json:
        """Open a page of the documentation (the Help menu) in the browser of the system."""
        if not url.startswith(HELP_LINKS):
            raise ValueError("Not a page of the documentation")
        import webbrowser

        webbrowser.open(url)
        return {"ok": True}

    # Writing ---------------------------------------------------------------------------------

    def pick_output_folder(self) -> str | None:
        """Ask for the folder of the written copies; ``None`` when cancelled or not available."""
        return self._folder_dialog() if self._folder_dialog is not None else None

    def file_names(self, output_dir: str | None = None, ids: list[int] | None = None) -> list[Json]:
        """
        The files that writing would rename to match the PostScript name of their fonts, with the
        same choices as :meth:`write`: the name now, the new one, and why a file keeps its name.
        """
        with self._lock:
            folder = Path(output_dir).expanduser() if output_dir else None
            return [
                {"id": r.row, "file": r.file.name, "name": r.name, "problem": r.problem}
                for r in plan_renames(self._require(), self._names, ids, folder)
            ]

    def write(
        self,
        output_dir: str | None = None,
        ids: list[int] | None = None,
        reorder_tables: bool = True,
        stamp: bool = False,
        rename: bool = False,
    ) -> Json:
        """
        Save the project, then write the checked rows to their fonts (over the originals, or as
        copies in ``output_dir``); with ``ids``, only the checked rows among them. A font that
        would not change is left as it is. With ``reorder_tables``, the tables are saved in the
        order the OpenType specification recommends; with ``stamp``, the written fonts get the
        current time as ``head.modified``. With ``rename``, the files get the PostScript name of
        their fonts, also those of the fonts that would not change; a file whose new name is taken
        keeps its own.
        """
        self.save()
        with self._lock:
            state = self._require()
            options = SaveOptions(
                output_dir=Path(output_dir).expanduser() if output_dir else None,
                overwrite=True,
                reorder_tables=reorder_tables,
            )
            keep = [row.selected for row in state.rows]
            if ids is not None:
                chosen = set(ids)
                for i, row in enumerate(state.rows):
                    row.selected = row.selected and i in chosen
            renames = plan_renames(state, self._names, ids, options.output_dir) if rename else []
            problems = {r.file: r.problem for r in renames if r.problem}
            copy_names = (
                {r.file: r.name for r in renames if not r.problem} if options.output_dir else {}
            )
            # Written over the fonts, it is a step of Undo: the files as they were.
            before: dict[Path, bytes] = {}

            def keep_file(done: int, total: int, file: Path) -> None:
                # The font before this one was left as it was: nothing to keep of it.
                for last in list(before)[-1:]:
                    if _bytes_of(last) == before[last]:
                        del before[last]
                data = _bytes_of(file)
                if data is not None:
                    before[file] = data

            try:
                report = apply_rows(
                    state,
                    options,
                    None if options.output_dir else keep_file,
                    stamp,
                    copy_names,
                )
            except CollisionError as e:
                raise ValueError("Nothing was written: " + "; ".join(e.collisions)) from e
            finally:
                for row, checked in zip(state.rows, keep, strict=True):
                    row.selected = checked
            written = None
            renamed: dict[Path, Path] = {}
            if options.output_dir is None:
                before = {
                    f.file: before[f.file] for f in report.fonts if f.status is FontStatus.SAVED
                }
                count = len(before)
                # Renamed last, and never a font that could not be written.
                failed = {f.file for f in report.fonts if f.status is FontStatus.FAILED}
                moves = {
                    r.file: r.target for r in renames if not r.problem and r.file not in failed
                }
                for file in moves:
                    if file not in before and (data := _bytes_of(file)) is not None:
                        before[file] = data
                not_moved = move_all(moves)
                problems.update(not_moved)
                renamed = {f: target for f, target in moves.items() if f not in not_moved}
                # The fonts written over have the names now: Undo stops here, as in Fonts.
                done = {f.file for f in report.fonts if f.status is not FontStatus.FAILED}
                other = {
                    row.file_name: state.other[row.file_name]
                    for row in state.rows
                    if row.file_name in state.other
                    and state.project.font_file(row).resolve() in done
                }
                written = self._writes.record(
                    _write_title(count, len(renamed)),
                    before,
                    BeforeWrite(list(self._undo), other),
                    renamed,
                )
                self._drop_written(other)
                if written is not None:
                    self._undo.clear()
                    self._redo.clear()
            self._names.clear()
            self._fonts_renamed(renamed)
            if options.output_dir is None:
                self._changed()
            result = {
                "written": report.count(FontStatus.SAVED),
                "renamed": sum(
                    f.file in renamed or (f.file in copy_names and f.status is FontStatus.SAVED)
                    for f in report.fonts
                ),
                "unchanged": report.count(FontStatus.UNCHANGED),
                "failed": report.count(FontStatus.FAILED),
                "missing": report.missing,
                # Whether Undo takes this write back: it was over the fonts.
                "undoable": written is not None,
                "fonts": [
                    {
                        "file": font.file.name,
                        "status": font.status.name.lower(),
                        "out_file": str(renamed.get(font.file) or font.out_file or ""),
                        # Why the file kept its name, when it was to be renamed.
                        "name_problem": problems.get(font.file, ""),
                        "warnings": [plain_warning(w) for w in font.warnings],
                        "error": font.error,
                    }
                    for font in report.fonts
                ],
            }
            return {"report": result, "snapshot": self._snapshot()}


def _write_title(written: int, renamed: int) -> str:
    """What Undo says it takes back: "Write to 3 fonts, rename 2 files"."""
    parts = [f"Write to {_fonts(written)}"] if written else []
    if renamed:
        parts.append(f"rename {renamed} file{'' if renamed == 1 else 's'}")
    title = ", ".join(parts)
    return title[:1].upper() + title[1:]


def _rename_rows(rows: list[FontRow], moves: dict[Path, Path], root: Path) -> bool:
    """Give the rows of the fonts moved their new files; whether there were any."""
    changed = False
    for row in rows:
        target = moves.get(resolve_file_name(row.file_name, root).resolve())
        if target is not None:
            row.file_name = relative_file_name(target, root)
            changed = True
    return changed


def _rename_edits(
    other: dict[str, other_names.Edits], moves: dict[Path, Path], root: Path
) -> dict[str, other_names.Edits]:
    """The changes to the other names, by the new files of the fonts moved."""
    renamed = {}
    for file, waiting in other.items():
        target = moves.get(resolve_file_name(file, root).resolve())
        renamed[file if target is None else relative_file_name(target, root)] = waiting
    return renamed


def _other_name(key: str) -> other_names.OtherName:
    if key not in other_names.BY_KEY:
        raise ValueError(f"Unknown name: {key}")
    return other_names.BY_KEY[key]


def _bytes_of(path: Path) -> bytes | None:
    """The file of a font before it is written over, for Undo; ``None`` when it can't be read."""
    try:
        return path.read_bytes()
    except OSError:
        return None
