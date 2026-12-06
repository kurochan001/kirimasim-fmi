# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The GUI imports, builds its window and runs a simulation, without a display.

Needs the gui extra; skipped without it.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("matplotlib")

from PySide6.QtWidgets import QApplication  # noqa: E402

from kirimasim_fmi.gui import app  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_window_builds(qapp):
    window = app.FmiMainWindow()
    assert window.windowTitle() == "⚡ FMI 3.0 Co-Simulation Studio"
    assert window.server_input.text() == "localhost:50051"
    assert window.start_button.isEnabled() and not window.stop_button.isEnabled()
    window.close()


def test_simulation_thread_runs(qapp, mock_address):
    thread = app.SimulationThread({
        "server_address": mock_address, "instance_name": "gui_test",
        "start_time": 0.0, "stop_time": 1.0, "step_size": 0.25, "tolerance": 1e-6,
    })
    progress, finished = [], []
    thread.progress_signal.connect(lambda t, variables: progress.append((t, variables)))
    thread.finished_signal.connect(lambda ok, message: finished.append(ok))
    thread.run()  # in this thread, so the signals are delivered at once
    assert finished == [True]
    # The mock asks to terminate in the step that reaches the stop time, and
    # the GUI shows that step before it leaves the loop.
    assert [t for t, _ in progress] == [0.25, 0.5, 0.75, 1.0]
    assert progress[-1][1] == {"Real[0]": 1.0, "Real[1]": 1.0, "Int32[10]": 4, "Boolean[20]": True}
