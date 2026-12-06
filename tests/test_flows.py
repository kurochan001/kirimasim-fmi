# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The flows of the four examples, with their results checked.

The mock's variables are x[0] = t at vr 0, x[1] = t^2 at vr 1, the number of
steps at vr 10 and t > 0 at vr 20; with events, DoStep returns early at 2.5,
5.0 and 7.5.
"""

import pytest

from kirimasim_fmi import Fmi3Status, FmuInstance, MultiSimulation


def started(address, name="fmu", start=0.0, stop=10.0):
    fmu = FmuInstance(server_address=address, instance_name=name, logging_on=False)
    fmu.connect()
    fmu.instantiate_co_simulation()
    fmu.setup_experiment(start_time=start, stop_time=stop, tolerance=1e-6)
    return fmu


def test_simple_simulation(mock_address):
    """simple_simulation.py: set values, initialize, step, read back"""
    fmu = started(mock_address)
    fmu.set_real([0, 1], [1.0, 2.0])
    fmu.set_int32([10], [42])
    fmu.set_boolean([20], [True])
    assert fmu.get_real([0, 1]) == [1.0, 2.0]
    assert fmu.get_int32([10]) == [42]
    assert fmu.get_boolean([20]) == [True]
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()

    current_time, steps = 0.0, 0
    while current_time < 10.0:
        status, event, terminate, early, last = fmu.do_step(current_time, 0.1, early_return_allowed=False)
        assert status == Fmi3Status.OK and not event and not early
        assert last == pytest.approx(current_time + 0.1)
        steps += 1
        current_time += 0.1
        if terminate:
            break
    t, t2 = fmu.get_real([0, 1])
    assert t == pytest.approx(current_time)
    assert t2 == pytest.approx(current_time ** 2)
    assert fmu.get_int32([10]) == [steps]
    assert fmu.get_boolean([20]) == [True]
    assert terminate

    fmu.terminate()
    fmu.free_instance()
    assert fmu.instance_id is None
    fmu.disconnect()


def test_context_manager_frees_the_instance(start_mock):
    address, servicer = start_mock()
    with FmuInstance(server_address=address, instance_name="context") as fmu:
        fmu.instantiate_co_simulation()
        assert len(servicer.instances) == 1
    assert servicer.instances == {}
    assert fmu.channel is None


def test_rollback_simulation(event_mock_address):
    """rollback_simulation.py: save, step with early return, restore, step to the event"""
    fmu = started(event_mock_address)
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()

    current_time, rollbacks, event_times = 0.0, 0, []
    while current_time < 10.0:
        step = min(0.5, 10.0 - current_time)
        state = fmu.get_state()
        _, event, terminate, early, last = fmu.do_step(current_time, step, early_return_allowed=True)
        if early:
            assert event and current_time < last <= current_time + step
            rollbacks += 1
            event_times.append(last)
            fmu.set_state(state)
            assert fmu.get_real([0]) == [pytest.approx(current_time)]
            fmu.do_step(current_time, last - current_time, early_return_allowed=False)
            current_time = last
        else:
            current_time += step
        assert fmu.get_real([0]) == [pytest.approx(current_time)]
        if terminate:
            break
    assert rollbacks == 3
    assert event_times == [2.5, 5.0, 7.5]
    assert current_time == 10.0
    fmu.terminate()
    fmu.free_instance()
    fmu.disconnect()


def test_state_save_and_restore(mock_address):
    """rollback_simulation.py --state-demo"""
    fmu = started(mock_address)
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()
    fmu.set_real([0, 1], [1.0, 2.0])
    saved = fmu.get_state()
    fmu.do_step(0.0, 1.0)
    assert fmu.get_real([0, 1]) == [1.0, 1.0]
    assert fmu.get_int32([10]) == [1]
    fmu.set_state(saved)
    assert fmu.get_real([0, 1]) == [1.0, 2.0]
    assert fmu.get_int32([10]) == [0]
    assert fmu.get_boolean([20]) == [False]
    fmu.free_instance()
    fmu.disconnect()


def multi(address, count, stop):
    sim = MultiSimulation(max_workers=count)
    for i in range(count):
        sim.add_fmu(f"FMU_{i}", FmuInstance(server_address=address, instance_name=f"fmu_{i}", logging_on=False))
    sim.initialize_all(start_time=0.0, stop_time=stop, tolerance=1e-6)
    return sim


@pytest.mark.parametrize("parallel", [True, False], ids=["parallel", "sequential"])
def test_parallel_simulation(mock_address, parallel):
    """parallel_simulation.py: every FMU steps from the same time and reaches the stop time"""
    sim = multi(mock_address, 4, 5.0)
    steps = 0
    while sim.current_time < 5.0 - 1e-9:
        step = sim.do_step_parallel if parallel else sim.do_step_sequential
        results = step(step_size=0.5, early_return_allowed=False)
        steps += 1
        assert sorted(r.fmu_name for r in results) == [f"FMU_{i}" for i in range(4)]
        assert all(r.last_successful_time == sim.current_time for r in results)
        has_errors, terminate, events = sim.check_results(results)
        assert not has_errors and not events
        if terminate:
            break
    assert steps == 10 and sim.current_time == 5.0
    for fmu in sim.fmus.values():
        assert fmu.get_real([0, 1]) == [5.0, 25.0]
        assert fmu.get_int32([10]) == [10]
    sim.terminate_all()
    sim.cleanup_all()
    assert all(fmu.instance_id is None and fmu.channel is None for fmu in sim.fmus.values())


def test_parallel_rollback_simulation(event_mock_address):
    """parallel_rollback_simulation.py: a coordinated rollback at each event"""
    sim = multi(event_mock_address, 3, 10.0)
    rollbacks = 0
    while sim.current_time < 10.0:
        before = sim.current_time
        results, had_rollback = sim.do_step_with_rollback(min(0.5, 10.0 - sim.current_time))
        rollbacks += had_rollback
        has_errors, terminate, _ = sim.check_results(results)
        assert not has_errors
        assert len(results) == 3
        assert sim.current_time == pytest.approx(before + 0.5)
        for fmu in sim.fmus.values():
            assert fmu.get_real([0]) == [pytest.approx(sim.current_time)]
        if terminate:
            break
    assert rollbacks == 3
    assert sim.current_time == 10.0
    sim.terminate_all()
    sim.cleanup_all()


def test_manual_rollback(mock_address):
    """parallel_rollback_simulation.py --manual"""
    sim = multi(mock_address, 2, 5.0)
    saved = sim.save_all_states()
    for _ in range(3):
        sim.do_step_parallel(step_size=0.5)
    for fmu in sim.fmus.values():
        assert fmu.get_real([0, 1]) == [1.5, 2.25]
    sim.restore_all_states(saved)
    for fmu in sim.fmus.values():
        assert fmu.get_real([0, 1]) == [0.0, 0.0]
    sim.terminate_all()
    sim.cleanup_all()
