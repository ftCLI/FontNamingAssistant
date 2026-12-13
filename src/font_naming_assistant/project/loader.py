"""Reads a project in a worker thread, so the window stays responsive while fonts are read."""

from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, SignalInstance

from font_naming_assistant.project.state import ProjectState, open_project


class _Signals(QObject):
    progress = Signal(str)
    loaded = Signal(object)  # ProjectState
    failed = Signal(str)


class _LoadTask(QRunnable):
    def __init__(self, folder: Path, recursive: bool, signals: _Signals) -> None:
        super().__init__()
        self.folder = folder
        self.recursive = recursive
        self.signals = signals

    def run(self) -> None:
        try:
            state = open_project(self.folder, self.recursive, self.signals.progress.emit)
        except Exception as e:  # noqa: BLE001 - reported to the user
            self.signals.failed.emit(f"Cannot open {self.folder}: {e}")
        else:
            self.signals.loaded.emit(state)


class ProjectLoader(QObject):
    """Starts a read and reports it; a newer read makes the result of an older one ignored."""

    progress = Signal(str)
    loaded = Signal(object)  # ProjectState
    failed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._generation = 0
        self._busy = False

    @property
    def busy(self) -> bool:
        return self._busy

    def load(self, folder: Path, recursive: bool = False) -> None:
        self._generation += 1
        generation = self._generation
        self._busy = True
        signals = _Signals(self)
        signals.progress.connect(lambda text: self._forward(generation, self.progress, text))
        signals.loaded.connect(lambda state: self._finish(generation, self.loaded, state))
        signals.failed.connect(lambda text: self._finish(generation, self.failed, text))
        QThreadPool.globalInstance().start(_LoadTask(folder, recursive, signals))

    def _forward(self, generation: int, signal: SignalInstance, value: object) -> None:
        if generation == self._generation:
            signal.emit(value)

    def _finish(self, generation: int, signal: SignalInstance, value: ProjectState | str) -> None:
        if generation == self._generation:
            self._busy = False
            signal.emit(value)
