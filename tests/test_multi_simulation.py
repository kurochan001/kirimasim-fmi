# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""MultiSimulation's cleanup and its steps at the edges."""

from kirimasim_fmi import FmuInstance, MultiSimulation
from kirimasim_fmi.mock import MockFmi3RemoteServicer
from kirimasim_fmi.proto.fmi3_remote_pb2 import BaseResponse, Fmi3Status, FreeInstanceResponse


class FailingFreeServicer(MockFmi3RemoteServicer):
    """The mock, answering ERROR to every FreeInstance"""

    def FreeInstance(self, request, context):
        return FreeInstanceResponse(base=BaseResponse(status=Fmi3Status.FMI3_STATUS_ERROR,
                                                      status_msg="cannot free"))


def test_cleanup_all_disconnects_even_if_freeing_fails(start_mock):
    address, _ = start_mock(FailingFreeServicer())
    sim = MultiSimulation()
    for i in range(2):
        sim.add_fmu(f"FMU_{i}", FmuInstance(server_address=address, instance_name=f"fmu_{i}", logging_on=False))
    sim.initialize_all(start_time=0.0, stop_time=1.0)

    sim.cleanup_all()  # errors are logged, not raised

    for fmu in sim.fmus.values():
        assert fmu.instance_id is not None  # the backend refused to free it
        assert fmu.channel is None and fmu.stub is None


def test_parallel_step_without_instances_matches_sequential():
    parallel, sequential = MultiSimulation(), MultiSimulation()
    assert parallel.do_step_parallel(0.5) == sequential.do_step_sequential(0.5) == []
    assert parallel.current_time == sequential.current_time == 0.5
