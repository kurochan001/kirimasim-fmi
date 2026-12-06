# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""FmuInstance without a channel: RuntimeError, as the reference manual says.

After disconnect() the instance is still on the backend, but there is no
channel to reach it. Every method that sends an RPC must then raise
RuntimeError, not fail inside on the missing stub, and send nothing.
"""

import pytest

from kirimasim_fmi import FmuInstance

CALLS = {
    "setup_experiment": lambda fmu: fmu.setup_experiment(0.0, 1.0),
    "enter_initialization_mode": lambda fmu: fmu.enter_initialization_mode(),
    "exit_initialization_mode": lambda fmu: fmu.exit_initialization_mode(),
    "do_step": lambda fmu: fmu.do_step(0.0, 0.5),
    "set_real": lambda fmu: fmu.set_real([0], [1.0]),
    "get_real": lambda fmu: fmu.get_real([0]),
    "set_int32": lambda fmu: fmu.set_int32([10], [1]),
    "get_int32": lambda fmu: fmu.get_int32([10]),
    "set_boolean": lambda fmu: fmu.set_boolean([20], [True]),
    "get_boolean": lambda fmu: fmu.get_boolean([20]),
    "get_state": lambda fmu: fmu.get_state(),
    "set_state": lambda fmu: fmu.set_state(b"{}"),
    "terminate": lambda fmu: fmu.terminate(),
    "reset": lambda fmu: fmu.reset(),
    "free_instance": lambda fmu: fmu.free_instance(),
}


@pytest.mark.parametrize("method", CALLS)
def test_method_after_disconnect_raises_runtime_error(start_mock, method):
    address, servicer = start_mock()
    fmu = FmuInstance(server_address=address, logging_on=False)
    fmu.connect()
    instance_id = fmu.instantiate_co_simulation()
    before = servicer.instances[instance_id].serialize()
    fmu.disconnect()

    with pytest.raises(RuntimeError, match="Not connected"):
        CALLS[method](fmu)

    # Nothing reached the backend: the instance is there, unchanged.
    assert fmu.instance_id == instance_id
    assert servicer.instances[instance_id].serialize() == before
    fmu.connect()
    fmu.free_instance()
    fmu.disconnect()


@pytest.mark.parametrize("method", [m for m in CALLS if m != "free_instance"])
def test_method_without_an_instance_raises_runtime_error(method):
    fmu = FmuInstance(server_address="127.0.0.1:1", logging_on=False)
    with pytest.raises(RuntimeError, match="Not instantiated"):
        CALLS[method](fmu)


def test_free_instance_without_an_instance_does_nothing():
    fmu = FmuInstance(server_address="127.0.0.1:1", logging_on=False)
    fmu.free_instance()
    assert fmu.instance_id is None
