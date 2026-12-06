# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""No step past the stop time.

FMI 3.0.2 (fmi3EnterInitializationMode): when the stop time is defined, an
FMU returns fmi3Error if the importer computes past it. Adding a step of 0.1
to the time a hundred times gives 9.99999999999998, below 10, so a loop
that adds up its steps makes a 101st step, to about 10.1. The examples and
the GUI must end their last step at the stop time instead.
"""

import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

from kirimasim_fmi.mock import MockFmi3RemoteServicer

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class StepRecorder(MockFmi3RemoteServicer):
    """The mock, recording the (t, h) of every DoStep, by instance"""

    def __init__(self, **options):
        super().__init__(**options)
        self.steps = defaultdict(list)

    def DoStep(self, request, context):
        self.steps[request.instance_id].append(
            (request.current_communication_point, request.communication_step_size))
        return super().DoStep(request, context)


def check_steps(steps, start, stop, count):
    """count steps of one instance, contiguous, from start to stop and not past it"""
    assert len(steps) == count, steps[-3:]
    assert steps[0][0] == start
    assert all(h > 0.0 for _, h in steps)
    assert max(t + h for t, h in steps) <= stop
    last_t, last_h = steps[-1]
    assert last_t + last_h == stop


# (script, arguments, start, stop, steps per run, runs per instance)
CASES = [
    ("simple_simulation.py", [], 0.0, 10.0, 100, 1),
    ("simple_simulation.py", ["--context"], 0.0, 5.0, 50, 1),
    # Run in parallel, then reset and run one by one.
    ("parallel_simulation.py", [], 0.0, 5.0, 50, 2),
]


@pytest.mark.parametrize("script,arguments,start,stop,count,runs", CASES,
                         ids=[" ".join([c[0], *c[1]]) for c in CASES])
def test_example_does_not_step_past_the_stop_time(start_mock, script, arguments, start, stop, count, runs):
    address, recorder = start_mock(StepRecorder())
    run = subprocess.run([sys.executable, str(EXAMPLES / script), "--address", address, *arguments],
                         capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    assert recorder.steps
    for steps in recorder.steps.values():
        assert len(steps) == count * runs
        for i in range(runs):
            check_steps(steps[i * count:(i + 1) * count], start, stop, count)
