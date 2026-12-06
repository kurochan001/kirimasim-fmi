# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Each example script, in each of its modes, runs to the end against the mock."""

import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

# (script, extra arguments, whether the mock needs events, text the log must contain)
CASES = [
    ("simple_simulation.py", [], False, "Simulation finished successfully!"),
    ("simple_simulation.py", ["--context"], False, "Context manager simulation completed!"),
    ("rollback_simulation.py", [], True, "Rollbacks: 3"),
    ("rollback_simulation.py", ["--state-demo"], False, "[SUCCESS] State restored correctly!"),
    ("parallel_simulation.py", [], False, "Simulation completed successfully!"),
    ("parallel_simulation.py", ["--simple"], False, "Simple example completed!"),
    ("parallel_rollback_simulation.py", [], True, "Rollbacks:        3"),
    ("parallel_rollback_simulation.py", ["--manual"], False, "Manual rollback demonstrated successfully!"),
]


@pytest.mark.parametrize("script,arguments,events,expected", CASES,
                         ids=[" ".join([c[0], *c[1]]) for c in CASES])
def test_example_runs(start_mock, script, arguments, events, expected):
    address, _ = start_mock(enable_events=events)
    run = subprocess.run([sys.executable, str(EXAMPLES / script), "--address", address, *arguments],
                         capture_output=True, text=True, timeout=120)
    log = run.stdout + run.stderr
    assert run.returncode == 0, log
    assert expected in log, log
    assert "ERROR" not in log, log
