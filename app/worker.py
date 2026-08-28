"""Background worker so unpack/pack/merge never freeze the UI."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Qt, Signal


class TaskWorker(QObject):
    line = Signal(str)
    ok = Signal(object)
    fail = Signal(str)

    def __init__(self, fn: Callable[..., Any], *args, **kwargs):
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        try:
            def emit(msg: str) -> None:
                self.line.emit(msg)

            result = self._fn(*self._args, on_line=emit, **self._kwargs)
            self.ok.emit(result)
        except Exception as exc:  # noqa: BLE001
            self.fail.emit(str(exc))


class TaskBridge(QObject):
    """Lives on the GUI thread so Python lambdas actually run after the worker finishes."""

    line = Signal(str)
    ok = Signal(object)
    fail = Signal(str)


def start_task(parent, fn, *args, on_line=None, on_ok=None, on_fail=None, **kwargs) -> QThread:
    thread = QThread(parent)
    worker = TaskWorker(fn, *args, **kwargs)
    worker.moveToThread(thread)
    bridge = TaskBridge(parent)

    queued = Qt.ConnectionType.QueuedConnection
    worker.line.connect(bridge.line, queued)
    worker.ok.connect(bridge.ok, queued)
    worker.fail.connect(bridge.fail, queued)

    if on_line:
        bridge.line.connect(on_line)
    if on_ok:
        bridge.ok.connect(on_ok)
    if on_fail:
        bridge.fail.connect(on_fail)

    def _cleanup(*_args) -> None:
        thread.quit()
        thread.wait(3000)

    bridge.ok.connect(_cleanup)
    bridge.fail.connect(_cleanup)
    thread.started.connect(worker.run)
    thread.start()
    parent._alive_tasks = getattr(parent, "_alive_tasks", [])
    parent._alive_tasks.append((thread, worker, bridge))
    return thread
