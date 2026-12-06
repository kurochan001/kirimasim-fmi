# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The mock's answer to Set* requests whose lists differ in length.

The protocol requires value_refs and values of the same length.
FmuInstance checks this before sending, so these requests go through the
stub directly, as a client in another language could send them.
"""

import pytest

from kirimasim_fmi import FmuInstance
from kirimasim_fmi.proto.fmi3_remote_pb2 import (
    Fmi3Status,
    SetBooleanRequest,
    SetInt32Request,
    SetRealRequest,
)

SETTERS = {
    "SetReal": (SetRealRequest, [7.0], "get_real"),
    "SetInt32": (SetInt32Request, [7], "get_int32"),
    "SetBoolean": (SetBooleanRequest, [True], "get_boolean"),
}


@pytest.mark.parametrize("rpc", SETTERS)
def test_set_with_lists_of_different_length_is_an_error(mock_address, rpc):
    request_type, values, getter = SETTERS[rpc]
    with FmuInstance(server_address=mock_address, logging_on=False) as fmu:
        fmu.instantiate_co_simulation()
        before = getattr(fmu, getter)([0, 1, 10, 20])
        request = request_type(instance_id=fmu.instance_id, value_refs=[0, 1, 10, 20], values=values)
        response = getattr(fmu.stub, rpc)(request)
        assert response.base.status == Fmi3Status.FMI3_STATUS_ERROR
        assert response.base.status_msg == "4 value references but 1 values"
        # Nothing was written, not even the first value.
        assert getattr(fmu, getter)([0, 1, 10, 20]) == before
