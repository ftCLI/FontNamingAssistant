"""
The Python side of the interface: every public method of :class:`Api` can be called from the
page (``window.pywebview.api.<name>(...)`` in the app window, ``POST /api/<name>`` in browser
mode) and returns plain JSON data.

The page never keeps a state of its own: after each change it gets a new :meth:`Api.snapshot`.
"""

import threading
from collections.abc import Callable
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from foundrytools_cli.lib.assistant.fonts_data import SOURCE_FILE_NAME, SOURCES, FontRow

from font_naming_assistant.project import edits
from font_naming_assistant.project.state import (
    NamesCache,
    ProjectState,
    RowNames,
    Source,
    colliding_rows,
    default_options,
    open_project,
)

Json = dict[str, Any]

#: What the page says about where the rows come from.
SOURCE_TEXT = {
    Source.SCANNED: "New project: read from the fonts, nothing saved yet",
    Source.SAVED: "Project in ftCLI_files",
    Source.LEGACY: "Project from fonts_data.csv: it is saved as JSON",
}


def _words(short: str, long: str) -> str:
    return long if not short or short == long else f"{long} ({short})"


def display_file_name(file_name: str) -> str:
    """
    The file as the table shows it: relative to the fonts folder, as the fonts data stores it.
    A path the fonts data keeps absolute shows only the file name (the full path is a tooltip).
    """
    if PureWindowsPath(file_name).is_absolute() or PurePosixPath(file_name).is_absolute():
        return PureWindowsPath(file_name).name
    return file_name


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
        self._dirty = False
        self._lock = threading.Lock()
        #: Shows the native folder dialog (the app window only). Private names are not
        #: exposed to the page.
        self._folder_dialog = folder_dialog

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
            self._state = open_project(Path(folder), recursive=recursive)
            self._names.clear()
            self._dirty = False
            return self._snapshot()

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
        mapping = state.mapping
        return {
            "folder": str(state.project.root),
            "source": SOURCE_TEXT[state.source],
            "dirty": self._dirty,
            "rows": [
                self._row(i, row, row_names, i in collisions)
                for i, (row, row_names) in enumerate(zip(state.rows, names, strict=True))
            ],
            "collisions": state.project.find_collisions(state.rows, state.options),
            "errors": list(state.errors),
            "uses_optical": any(row.optical or row.opt for row in state.rows),
            "choices": {
                "width": [[v, f"{v} · {_words(*w)}"] for v, w in sorted(mapping.widths.items())],
                "weight": [[v, f"{v} · {_words(*w)}"] for v, w in sorted(mapping.weights.items())],
                "slope": [[k, v] for k, v in edits.SLOPES.items()],
                "optical": [["", "None"]]
                + [[long, _words(short, long)] for short, long in mapping.optical_sizes],
                "recalc": [[k, v] for k, v in SOURCES.items()],
            },
        }

    @staticmethod
    def _row(index: int, row: FontRow, names: RowNames, collision: bool) -> Json:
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
            "checked": row.selected,
            "old": names.current,
            "new": names.new,
            "ps": names.postscript,
            "changed": names.changed,
            "changes": names.changes,
            "warnings": names.warnings,
            "collision": collision,
        }

    # Edits -----------------------------------------------------------------------------------

    def set_checked(self, ids: list[int], value: bool) -> Json:
        """Check or uncheck rows (only the checked rows are written)."""
        with self._lock:
            state = self._require()
            for i in ids:
                state.rows[i].selected = bool(value)
            self._dirty = True
            return self._snapshot()

    def edit(self, ids: list[int], field: str, value: Any) -> Json:
        """Set the family, width, weight, slope or optical size of rows."""
        with self._lock:
            state = self._require()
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
            self._dirty = True
            return self._snapshot()

    def recalc(self, ids: list[int], source: int = SOURCE_FILE_NAME) -> Json:
        """Rebuild the values of rows from the file name or a name of the font."""
        with self._lock:
            state = self._require()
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
            self._dirty = True
            return self._snapshot()

    def rebuild(self) -> Json:
        """Build all the rows again from the fonts; the changes to the rows are lost."""
        with self._lock:
            state = self._require()
            state.rows[:] = state.project.scan_rows(
                state.mapping, on_error=lambda f, e: state.errors.append(f"{f}: {e}")
            )
            self._names.clear()
            self._dirty = True
            return self._snapshot()

    def save(self) -> Json:
        """
        Write ``styles_mapping.json``, ``fonts_data.json`` and, when the options are not the
        defaults or the file exists, ``assistant_options.json``.
        """
        with self._lock:
            state = self._require()
            project = state.project
            project.save_styles_mapping(state.mapping)
            project.save_rows(state.rows)
            if state.options != default_options() or project.options_file.exists():
                project.save_options(state.options)
            state.has_mapping_file = True
            state.source = Source.SAVED
            self._dirty = False
            return self._snapshot()
