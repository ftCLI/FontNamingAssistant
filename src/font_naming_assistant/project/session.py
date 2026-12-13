"""The open project, its unsaved changes and saving."""

from pathlib import Path

from foundrytools_cli.lib.assistant.fonts_data import FontRow
from foundrytools_cli.lib.assistant.naming import NamingOptions
from PySide6.QtCore import QObject, Signal

from font_naming_assistant.project.state import ProjectState, Source


class ProjectSession(QObject):
    """
    Holds the state of the open project. Every change goes through :meth:`mark_changed`, which
    tells the pages to refresh; :meth:`save` writes the project files.
    """

    #: The rows, the styles mapping or the options changed.
    changed = Signal()
    #: Whether there are unsaved changes.
    dirty_changed = Signal(bool)
    #: A new project was loaded.
    state_replaced = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state: ProjectState | None = None
        self._dirty = False

    @property
    def state(self) -> ProjectState | None:
        return self._state

    @property
    def dirty(self) -> bool:
        return self._dirty

    def set_state(self, state: ProjectState | None) -> None:
        self._state = state
        self._set_dirty(False)
        self.state_replaced.emit()

    def mark_changed(self) -> None:
        self._set_dirty(True)
        self.changed.emit()

    def replace_rows(self, rows: list[FontRow]) -> None:
        if self._state is None:
            return
        self._state.rows[:] = rows
        self.mark_changed()

    def save(self) -> list[Path]:
        """
        Write ``styles_mapping.json``, ``fonts_data.json`` and, when the options are not the
        defaults or the file exists, ``assistant_options.json``. Returns the files written.
        """
        state = self._state
        if state is None:
            return []
        project = state.project
        project.save_styles_mapping(state.mapping)
        project.save_rows(state.rows)
        written = [project.styles_mapping_file, project.fonts_data_file]
        if state.options != NamingOptions() or project.options_file.exists():
            written.append(project.save_options(state.options))
        state.has_mapping_file = True
        state.source = Source.SAVED
        self._set_dirty(False)
        self.changed.emit()
        return written

    def _set_dirty(self, dirty: bool) -> None:
        if dirty != self._dirty:
            self._dirty = dirty
            self.dirty_changed.emit(dirty)
