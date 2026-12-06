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
from kirimasim_fmi.mock import MockFmi3RemoteServicer  # noqa: E402
from kirimasim_fmi.proto import fmi3_remote_pb2 as pb  # noqa: E402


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


class StepRecorder(MockFmi3RemoteServicer):
    """The mock, recording the (t, h) of every DoStep"""

    def __init__(self):
        super().__init__()
        self.steps = []

    def DoStep(self, request, context):
        self.steps.append((request.current_communication_point, request.communication_step_size))
        return super().DoStep(request, context)


def run_thread(address, start, stop, step):
    """Run a SimulationThread in this thread; returns (times, percentages, finished)"""
    thread = app.SimulationThread({
        "server_address": address, "instance_name": "gui_test",
        "start_time": start, "stop_time": stop, "step_size": step, "tolerance": 1e-6,
    })
    times, percentages, finished = [], [], []
    thread.progress_signal.connect(lambda t, variables: times.append(t))
    thread.progress_percent_signal.connect(percentages.append)
    thread.finished_signal.connect(lambda ok, message: finished.append((ok, message)))
    thread.run()
    return times, percentages, finished


# FMI 3.0.2: computing past a defined stop time is an error. A hundred
# additions of 0.1 give 9.99999999999998, so adding up the steps would make
# a 101st step; a step that does not divide the interval would end past it.
@pytest.mark.parametrize("start,stop,step,count,last_step", [
    (0.0, 10.0, 0.1, 100, None),
    (0.0, 1.0, 0.3, 4, 0.1),    # the last step is shortened to end at 1.0
    (0.0, 0.05, 0.1, 1, 0.05),  # shorter than one step: one step to the stop time
])
def test_simulation_thread_ends_at_the_stop_time(qapp, start_mock, start, stop, step, count, last_step):
    address, recorder = start_mock(StepRecorder())
    times, percentages, finished = run_thread(address, start, stop, step)
    assert [ok for ok, _ in finished] == [True], finished
    assert len(recorder.steps) == len(times) == count
    assert max(t + h for t, h in recorder.steps) <= stop
    assert recorder.steps[-1][0] + recorder.steps[-1][1] == times[-1] == stop
    if last_step is not None:
        assert recorder.steps[-1][1] == pytest.approx(last_step)
    assert max(percentages) == percentages[-1] == 100


def test_simulation_thread_refuses_a_step_of_zero(qapp, start_mock):
    address, recorder = start_mock(StepRecorder())
    times, _, finished = run_thread(address, 0.0, 1.0, 0.0)
    assert [ok for ok, _ in finished] == [False]
    assert "ステップサイズ" in finished[0][1]
    assert times == [] and recorder.steps == []
    assert recorder.instances == {}  # refused before anything was sent


def test_step_size_input_cannot_be_zero(qapp):
    window = app.FmiMainWindow()
    window.step_size_input.setValue(0.0)
    assert window.step_size_input.value() > 0.0
    window.close()


class SetupRecorder(MockFmi3RemoteServicer):
    """The mock, recording the (tolerance_defined, tolerance) of every SetupExperiment"""

    def __init__(self):
        super().__init__()
        self.tolerances = []

    def SetupExperiment(self, request, context):
        self.tolerances.append((request.tolerance_defined, request.tolerance))
        return super().SetupExperiment(request, context)


def test_window_sends_its_default_tolerance(qapp, start_mock):
    # A QDoubleSpinBox has two decimals until told otherwise, and rounds the
    # value it is given to them: 1e-6 set before the decimals becomes 0.0.
    address, recorder = start_mock(SetupRecorder())
    window = app.FmiMainWindow()
    assert window.tolerance_input.value() == pytest.approx(1e-6)
    window.server_input.setText(address)
    window.stop_time_input.setValue(1.0)
    window.start_simulation()
    thread = window.simulation_thread
    try:
        assert thread.wait(30000)
        assert recorder.tolerances == [(True, pytest.approx(1e-6))]
    finally:
        thread.stop()
        thread.wait()
        window.close()


class FailingStepServicer(MockFmi3RemoteServicer):
    """The mock, answering ERROR to the third DoStep"""

    def __init__(self):
        super().__init__()
        self.calls = 0

    def DoStep(self, request, context):
        self.calls += 1
        if self.calls == 3:
            return pb.DoStepResponse(base=pb.BaseResponse(status=pb.FMI3_STATUS_ERROR, status_msg="broken"))
        return super().DoStep(request, context)


def test_simulation_thread_frees_the_instance_after_an_error(qapp, start_mock):
    address, servicer = start_mock(FailingStepServicer())
    times, _, finished = run_thread(address, 0.0, 1.0, 0.25)
    assert [ok for ok, _ in finished] == [False]
    assert "broken" in finished[0][1]
    assert times == [0.25, 0.5]
    assert servicer.instances == {}  # freed, not left on the backend


def test_closing_the_window_stops_the_run(qapp, start_mock):
    # Without this, the thread keeps running after the window closes, and
    # Qt aborts the process when the running QThread is destroyed.
    address, servicer = start_mock()
    window = app.FmiMainWindow()
    window.server_input.setText(address)
    window.stop_time_input.setValue(10000.0)
    window.step_size_input.setValue(0.0001)  # 10^8 steps: runs until stopped
    window.start_simulation()
    thread = window.simulation_thread
    try:
        assert thread.isRunning()
        window.close()
        assert not thread.isRunning()
        assert servicer.instances == {}  # terminated and freed
    finally:
        thread.stop()
        thread.wait()


def test_display_defaults_do_not_override_the_user():
    environ = {"QT_SCALE_FACTOR": "2", "XCURSOR_SIZE": "48"}
    app.set_display_defaults(environ)
    assert environ["QT_SCALE_FACTOR"] == "2" and environ["XCURSOR_SIZE"] == "48"
    assert environ["QT_ENABLE_HIGHDPI_SCALING"] == "0" and environ["QT_FONT_DPI"] == "96"
    assert set(environ) == set(app.DISPLAY_DEFAULTS)
