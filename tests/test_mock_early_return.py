# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The mock stops at last_successful_time when it returns early.

FMI 3.0.2 (fmi3DoStep): lastSuccessfulTime is the FMU's internal time when
fmi3DoStep returns, for any value of earlyReturn.
"""

from kirimasim_fmi import FmuInstance


def initialized(address, start):
    fmu = FmuInstance(server_address=address, instance_name="early", logging_on=False)
    fmu.connect()
    fmu.instantiate_co_simulation()
    fmu.setup_experiment(start_time=start, stop_time=10.0)
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()
    return fmu


def test_early_return_stops_at_the_event(start_mock):
    address, _ = start_mock(enable_events=True, event_times=[2.5])
    fmu = initialized(address, 2.0)
    _, event, _, early, last = fmu.do_step(2.0, 1.0, early_return_allowed=True)
    assert (event, early, last) == (True, True, 2.5)
    assert fmu.get_real([0, 1]) == [2.5, 6.25]
    assert fmu.get_int32([10]) == [1]
    # The importer goes on from lastSuccessfulTime, and the event is behind.
    _, event, _, early, last = fmu.do_step(2.5, 0.5, early_return_allowed=True)
    assert (event, early, last) == (False, False, 3.0)
    assert fmu.get_real([0, 1]) == [3.0, 9.0]
    assert fmu.get_int32([10]) == [2]
    fmu.free_instance()
    fmu.disconnect()


def test_early_return_at_the_communication_point_stays_there(start_mock):
    address, _ = start_mock(enable_events=True, event_times=[1.0], event_at_current_point=True)
    fmu = initialized(address, 1.0)
    fmu.set_real([0, 1], [1.0, 1.0])
    _, event, _, early, last = fmu.do_step(1.0, 0.5, early_return_allowed=True)
    assert (event, early, last) == (True, True, 1.0)
    # No time passed, so no step was taken.
    assert fmu.get_real([0, 1]) == [1.0, 1.0]
    assert fmu.get_int32([10]) == [0]
    fmu.free_instance()
    fmu.disconnect()


def test_early_return_at_the_earliest_event_in_any_order(start_mock):
    # --event-times 5,2.5: a step over both returns at 2.5, not at the
    # first time listed.
    address, _ = start_mock(enable_events=True, event_times=[5.0, 2.5])
    fmu = initialized(address, 0.0)
    _, event, _, early, last = fmu.do_step(0.0, 10.0, early_return_allowed=True)
    assert (event, early, last) == (True, True, 2.5)
    _, event, _, early, last = fmu.do_step(2.5, 7.5, early_return_allowed=True)
    assert (event, early, last) == (True, True, 5.0)
    fmu.free_instance()
    fmu.disconnect()
