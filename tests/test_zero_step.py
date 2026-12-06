# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""No DoStep of size 0 after a rollback.

FMI 3.0.2 requires communicationStepSize > 0, and lets lastSuccessfulTime
equal the communication point. Then the adjusted step t* - t_n is 0, and
neither MultiSimulation.do_step_with_rollback nor the single-instance example
examples/rollback_simulation.py may call DoStep with it.
"""

import subprocess
import sys
from pathlib import Path

from kirimasim_fmi import FmuInstance, MultiSimulation
from kirimasim_fmi.mock import MockFmi3RemoteServicer


class RecordingServicer(MockFmi3RemoteServicer):
    """The mock, recording every DoStep it receives"""

    def __init__(self, **options):
        super().__init__(**options)
        self.steps = []

    def DoStep(self, request, context):
        self.steps.append((request.current_communication_point, request.communication_step_size,
                           request.early_return_allowed))
        return super().DoStep(request, context)


def zero_step_servicer():
    # An event at the start time, reported at the first communication point,
    # and one at the communication point 1.0, reported at the end of a step.
    return RecordingServicer(enable_events=True, event_times=[0.0, 1.0], event_at_current_point=True)


def test_mock_reports_an_event_at_the_communication_point(start_mock):
    address, _ = start_mock(zero_step_servicer())
    with FmuInstance(server_address=address) as fmu:
        fmu.instantiate_co_simulation()
        _, event, _, early, last = fmu.do_step(0.0, 0.5, early_return_allowed=True)
        assert (event, early, last) == (True, True, 0.0)
        # Reported once: the next step from the same point runs to its end.
        _, event, _, early, last = fmu.do_step(0.0, 0.5, early_return_allowed=True)
        assert (event, early, last) == (False, False, 0.5)


def test_no_step_of_size_zero_after_a_rollback(start_mock):
    address, servicer = start_mock(zero_step_servicer())
    sim = MultiSimulation(max_workers=2)
    for i in range(2):
        sim.add_fmu(f"FMU_{i}", FmuInstance(server_address=address, instance_name=f"fmu_{i}", logging_on=False))
    sim.initialize_all(start_time=0.0, stop_time=2.0)

    history = []
    while sim.current_time < 2.0:
        before = sim.current_time
        results, had_rollback = sim.do_step_with_rollback(0.5)
        history.append((before, sim.current_time, had_rollback, len(results)))

    assert all(size > 0.0 for _, size, _ in servicer.steps), servicer.steps
    assert history == [
        (0.0, 0.0, True, 0),   # the event at 0.0: rolled back, nothing to re-execute
        (0.0, 0.5, False, 2),
        (0.5, 1.0, True, 2),   # the event at 1.0: rolled back and re-executed with H' = 0.5
        (1.0, 1.5, False, 2),
        (1.5, 2.0, False, 2),
    ]
    for fmu in sim.fmus.values():
        assert fmu.get_real([0]) == [2.0]
    sim.terminate_all()
    sim.cleanup_all()


def test_rollback_example_makes_no_step_of_size_zero(start_mock):
    address, servicer = start_mock(zero_step_servicer())
    example = Path(__file__).resolve().parent.parent / "examples" / "rollback_simulation.py"
    run = subprocess.run([sys.executable, str(example), "--address", address],
                         capture_output=True, text=True, timeout=120)
    log = run.stdout + run.stderr
    assert run.returncode == 0, log
    assert all(size > 0.0 for _, size, _ in servicer.steps), servicer.steps
    # Rolled back at both events; repeated only at 1.0, with H' = 0.5.
    assert servicer.steps[:5] == [
        (0.0, 0.5, True),    # the event at 0.0: rolled back, nothing to repeat
        (0.0, 0.5, True),
        (0.5, 0.5, True),    # the event at 1.0
        (0.5, 0.5, False),   # repeated with H' = 0.5
        (1.0, 0.5, True),
    ]
    assert "Event at the communication point: no step to repeat" in log
    assert "Rollbacks: 2" in log and "Final time: 10.000" in log
    assert "ERROR" not in log, log
