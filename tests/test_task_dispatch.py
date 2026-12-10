from concurrent.futures import Future
from pathlib import Path

from app.models import ProcessingOptions
from app import task_dispatch


class ImmediateExecutor:
    def __init__(self) -> None:
        self.calls = []

    def submit(self, function, *args):
        self.calls.append((function, args))
        future = Future()
        future.set_result(None)
        return future


def test_local_dispatch_uses_provided_executor(monkeypatch) -> None:
    monkeypatch.setattr(task_dispatch, "JOB_EXECUTION_BACKEND", "local")
    executor = ImmediateExecutor()
    run_local = lambda *args: None

    backend = task_dispatch.dispatch_processing_job(
        executor,
        run_local,
        "job123",
        Path("/tmp/drawing.png"),
        "drawing.png",
        ProcessingOptions(),
        [1],
    )

    assert backend == "local"
    assert executor.calls[0][0] is run_local
    assert executor.calls[0][1][0] == "job123"
