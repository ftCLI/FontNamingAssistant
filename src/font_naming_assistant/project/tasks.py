"""Runs a function in a worker thread and reports the result in the GUI thread."""

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Task(QRunnable):
    def __init__(self, function: Callable[[], Any], signals: _Signals) -> None:
        super().__init__()
        self.function = function
        self.signals = signals

    def run(self) -> None:
        try:
            result = self.function()
        except Exception as e:  # noqa: BLE001 - reported to the user
            self.signals.failed.emit(str(e))
        else:
            self.signals.done.emit(result)


def run_in_thread(
    function: Callable[[], Any],
    on_done: Callable[[Any], None],
    on_failed: Callable[[str], None],
    parent: QObject,
) -> None:
    """Run ``function`` in the global thread pool; the callbacks run in ``parent``'s thread."""
    signals = _Signals(parent)
    signals.done.connect(on_done)
    signals.failed.connect(on_failed)
    signals.done.connect(signals.deleteLater)
    signals.failed.connect(signals.deleteLater)
    QThreadPool.globalInstance().start(_Task(function, signals))
