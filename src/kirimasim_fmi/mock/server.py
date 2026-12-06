# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
Mock FMU Backend Server for Testing

This is a simple mock implementation of the FMI 3.0 Remote backend server
for testing purposes. It simulates a simple FMU with basic dynamics.

It is for development and tests only: it has no authentication or TLS, so it
listens on 127.0.0.1 unless told otherwise (see SECURITY.md).
"""

import ipaddress
import json
import logging
import math
import uuid
from concurrent import futures
from typing import Dict, List, Optional, Tuple

import grpc

from ..proto.fmi3_remote_pb2 import (
    BaseResponse,
    DoStepResponse,
    EnterInitializationModeResponse,
    ExitInitializationModeResponse,
    Fmi3Status,
    FreeInstanceResponse,
    GetBooleanResponse,
    GetInt32Response,
    GetRealResponse,
    GetStateResponse,
    InstantiateCoSimulationResponse,
    ResetResponse,
    SetBooleanResponse,
    SetInt32Response,
    SetRealResponse,
    SetStateResponse,
    SetupExperimentResponse,
    TerminateResponse,
)
from ..proto.fmi3_remote_pb2_grpc import (
    Fmi3RemoteServicer,
    add_Fmi3RemoteServicer_to_server,
)

logger = logging.getLogger(__name__)

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 50051
DEFAULT_EVENT_TIMES = [2.5, 5.0, 7.5]

# The keys of a serialized state, and the range of an Int32 value.
STATE_KEYS = {"current_time", "step_count", "real_vars", "int32_vars", "boolean_vars"}
INT32_MIN, INT32_MAX = -(2**31), 2**31 - 1
UINT32_MAX = 2**32 - 1


class StateError(ValueError):
    """A serialized state that cannot be restored"""


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    return _is_int(value) or isinstance(value, float)


def _variables(state: dict, key: str, valid) -> Dict[int, object]:
    """Decode one variable table: value references as decimal strings."""
    table = state[key]
    if not isinstance(table, dict):
        raise StateError(f"'{key}' is not an object")
    decoded = {}
    for vr, value in table.items():
        if not (vr.isascii() and vr.isdigit() and int(vr) <= UINT32_MAX):
            raise StateError(f"'{key}' has a value reference that is not a uint32: {vr!r}")
        if not valid(value):
            raise StateError(f"'{key}' has a value of the wrong type at {vr}")
        decoded[int(vr)] = value
    return decoded


class MockFmuState:
    """
    Represents the internal state of a mock FMU instance

    This simulates a simple dynamical system:
    - Real variables: x[0] = t, x[1] = t^2
    - Int32 variables: counter[10] = number of steps
    - Boolean variables: active[20] = True if t > 0
    """

    def __init__(self, instance_name: str):
        self.instance_name = instance_name
        self.current_time = 0.0
        self.step_count = 0

        # Variable storage
        self.real_vars: Dict[int, float] = {
            0: 0.0,  # x[0] = t
            1: 0.0,  # x[1] = t^2
        }
        self.int32_vars: Dict[int, int] = {
            10: 0,  # step counter
        }
        self.boolean_vars: Dict[int, bool] = {
            20: False,  # active flag
        }

        # Simulation parameters
        self.start_time = 0.0
        self.stop_time = 10.0
        self.tolerance = 1e-6

        # State flags
        self.initialized = False
        self.terminated = False

        # Events reported to the master with event_at_current_point. Not part
        # of the serialized state: a rollback does not report them again.
        self.reported_events = set()

        logger.info(f"Created MockFmuState for '{instance_name}'")

    def update_dynamics(self, dt: float) -> None:
        """Update the internal state based on dynamics"""
        self.current_time += dt
        self.step_count += 1

        # Update Real variables (simple dynamics)
        self.real_vars[0] = self.current_time  # x[0] = t
        self.real_vars[1] = self.current_time ** 2  # x[1] = t^2

        # Update Int32 variables
        self.int32_vars[10] = self.step_count

        # Update Boolean variables
        self.boolean_vars[20] = self.current_time > 0.0

    def serialize(self) -> bytes:
        """Serialize state to bytes: UTF-8 JSON, never pickle"""
        state_dict = {
            'current_time': self.current_time,
            'step_count': self.step_count,
            'real_vars': {str(vr): v for vr, v in self.real_vars.items()},
            'int32_vars': {str(vr): v for vr, v in self.int32_vars.items()},
            'boolean_vars': {str(vr): v for vr, v in self.boolean_vars.items()},
        }
        return json.dumps(state_dict, sort_keys=True).encode('utf-8')

    def deserialize(self, data: bytes) -> None:
        """Restore state from bytes

        The whole state is checked before any of it is restored. Raises
        StateError, and changes nothing, if it is not valid JSON, has missing
        or unexpected keys, or has a value of the wrong type.
        """
        try:
            state_dict = json.loads(data.decode('utf-8'))
        except ValueError as e:  # UnicodeDecodeError and JSONDecodeError
            raise StateError(f"not a JSON state: {e}") from None
        if not isinstance(state_dict, dict):
            raise StateError("the state is not a JSON object")
        if set(state_dict) != STATE_KEYS:
            missing = sorted(STATE_KEYS - set(state_dict))
            unexpected = sorted(set(state_dict) - STATE_KEYS)
            raise StateError(f"missing keys {missing}, unexpected keys {unexpected}")
        current_time = state_dict['current_time']
        if not _is_number(current_time) or not math.isfinite(current_time):
            raise StateError("'current_time' is not a finite number")
        step_count = state_dict['step_count']
        if not _is_int(step_count) or step_count < 0:
            raise StateError("'step_count' is not a non-negative integer")
        real_vars = _variables(state_dict, 'real_vars', _is_number)
        int32_vars = _variables(state_dict, 'int32_vars',
                                lambda v: _is_int(v) and INT32_MIN <= v <= INT32_MAX)
        boolean_vars = _variables(state_dict, 'boolean_vars', lambda v: isinstance(v, bool))

        self.current_time = float(current_time)
        self.step_count = step_count
        self.real_vars = {vr: float(v) for vr, v in real_vars.items()}
        self.int32_vars = int32_vars
        self.boolean_vars = boolean_vars


class MockFmi3RemoteServicer(Fmi3RemoteServicer):
    """
    Mock implementation of FMI 3.0 Remote Service
    """

    def __init__(self, enable_events: bool = False, event_times: Optional[List[float]] = None,
                 event_at_current_point: bool = False):
        """
        Initialize mock servicer

        Args:
            enable_events: If True, simulate events at specific times
            event_times: List of times where events should occur
            event_at_current_point: Test setting. If True, an event at the
                communication point itself is reported too, so that
                last_successful_time equals current_communication_point;
                each event is then reported once per instance.
        """
        self.instances: Dict[str, MockFmuState] = {}
        self.enable_events = enable_events
        self.event_times = list(DEFAULT_EVENT_TIMES if event_times is None else event_times)
        self.event_at_current_point = event_at_current_point
        logger.info(f"MockFmi3RemoteServicer created (events={enable_events})")

    def _make_response(self, status: Fmi3Status = Fmi3Status.FMI3_STATUS_OK,
                       message: str = "") -> BaseResponse:
        """Helper to create BaseResponse"""
        return BaseResponse(status=status, status_msg=message)

    def _length_error(self, request) -> Optional[BaseResponse]:
        """An ERROR response if value_refs and values differ in length"""
        if len(request.value_refs) == len(request.values):
            return None
        return self._make_response(Fmi3Status.FMI3_STATUS_ERROR,
                                   f"{len(request.value_refs)} value references "
                                   f"but {len(request.values)} values")

    # ===== Lifecycle methods =====

    def InstantiateCoSimulation(self, request, context):
        """Create a new FMU instance"""
        instance_id = str(uuid.uuid4())
        instance_name = request.instance_name

        logger.info(f"InstantiateCoSimulation: name='{instance_name}', id={instance_id}")
        logger.info(f"  Extra options: {dict(request.extra_options)}")

        # Create new instance
        fmu_state = MockFmuState(instance_name)
        self.instances[instance_id] = fmu_state

        return InstantiateCoSimulationResponse(
            base=self._make_response(
                Fmi3Status.FMI3_STATUS_OK,
                f"Created instance '{instance_name}'"
            ),
            instance_id=instance_id
        )

    def SetupExperiment(self, request, context):
        """Setup experiment parameters"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return SetupExperimentResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        fmu.start_time = request.start_time
        fmu.current_time = request.start_time

        if request.stop_time_defined:
            fmu.stop_time = request.stop_time

        if request.tolerance_defined:
            fmu.tolerance = request.tolerance

        logger.info(f"SetupExperiment [{instance_id[:8]}]: "
                   f"t_start={fmu.start_time}, t_stop={fmu.stop_time}, tol={fmu.tolerance}")

        return SetupExperimentResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def EnterInitializationMode(self, request, context):
        """Enter initialization mode"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return EnterInitializationModeResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        logger.info(f"EnterInitializationMode [{instance_id[:8]}]")

        return EnterInitializationModeResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def ExitInitializationMode(self, request, context):
        """Exit initialization mode"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return ExitInitializationModeResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        fmu.initialized = True

        logger.info(f"ExitInitializationMode [{instance_id[:8]}]")

        return ExitInitializationModeResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def Terminate(self, request, context):
        """Terminate simulation"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return TerminateResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        fmu.terminated = True

        logger.info(f"Terminate [{instance_id[:8]}]")

        return TerminateResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def Reset(self, request, context):
        """Reset FMU to initial state"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return ResetResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        instance_name = fmu.instance_name

        # Recreate instance with same name
        self.instances[instance_id] = MockFmuState(instance_name)

        logger.info(f"Reset [{instance_id[:8]}]")

        return ResetResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def FreeInstance(self, request, context):
        """Free FMU instance"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return FreeInstanceResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_WARNING, "Instance not found")
            )

        del self.instances[instance_id]

        logger.info(f"FreeInstance [{instance_id[:8]}]")

        return FreeInstanceResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    # ===== Step execution =====

    def DoStep(self, request, context):
        """Execute one simulation step"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return DoStepResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        t_current = request.current_communication_point
        h = request.communication_step_size
        early_return_allowed = request.early_return_allowed

        logger.debug(f"DoStep [{instance_id[:8]}]: t={t_current:.3f}, h={h:.3f}, "
                    f"early_return_allowed={early_return_allowed}")

        # Check for events if enabled
        event_encountered = False
        early_return = False
        terminate_simulation = False
        last_successful_time = t_current + h

        if self.enable_events and early_return_allowed:
            # Check if there's an event in this step: the earliest one,
            # whatever the order of the event times given
            for event_t in sorted(self.event_times):
                if self.event_at_current_point:
                    hit = (t_current <= event_t <= t_current + h
                           and event_t not in fmu.reported_events)
                else:
                    hit = t_current < event_t <= t_current + h
                if hit:
                    # Event encountered!
                    fmu.reported_events.add(event_t)
                    event_encountered = True
                    early_return = True
                    last_successful_time = event_t
                    logger.info(f"  [EVENT] at t={event_t:.3f}")
                    break

        if early_return:
            # FMI 3.0.2: lastSuccessfulTime is the FMU's internal time when
            # DoStep returns, also on an early return, so the instance stops
            # at the event. An event at the communication point leaves it there.
            if last_successful_time > t_current:
                fmu.update_dynamics(last_successful_time - t_current)
        else:
            # Normal step execution
            fmu.update_dynamics(h)
            last_successful_time = t_current + h

        # Check if we should terminate
        if fmu.current_time >= fmu.stop_time:
            terminate_simulation = True

        logger.debug(f"  Result: event={event_encountered}, early_return={early_return}, "
                    f"last_time={last_successful_time:.3f}")

        return DoStepResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK),
            event_encountered=event_encountered,
            terminate_simulation=terminate_simulation,
            early_return=early_return,
            last_successful_time=last_successful_time
        )

    # ===== Variable access: Real =====

    def SetReal(self, request, context):
        """Set Real variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return SetRealResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        error = self._length_error(request)
        if error is not None:
            return SetRealResponse(base=error)

        fmu = self.instances[instance_id]

        for vr, val in zip(request.value_refs, request.values):
            fmu.real_vars[vr] = val
            logger.debug(f"SetReal [{instance_id[:8]}]: vr={vr} -> {val}")

        return SetRealResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def GetReal(self, request, context):
        """Get Real variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return GetRealResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        values = []

        for vr in request.value_refs:
            val = fmu.real_vars.get(vr, 0.0)
            values.append(val)
            logger.debug(f"GetReal [{instance_id[:8]}]: vr={vr} = {val}")

        return GetRealResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK),
            values=values
        )

    # ===== Variable access: Int32 =====

    def SetInt32(self, request, context):
        """Set Int32 variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return SetInt32Response(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        error = self._length_error(request)
        if error is not None:
            return SetInt32Response(base=error)

        fmu = self.instances[instance_id]

        for vr, val in zip(request.value_refs, request.values):
            fmu.int32_vars[vr] = val
            logger.debug(f"SetInt32 [{instance_id[:8]}]: vr={vr} -> {val}")

        return SetInt32Response(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def GetInt32(self, request, context):
        """Get Int32 variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return GetInt32Response(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        values = []

        for vr in request.value_refs:
            val = fmu.int32_vars.get(vr, 0)
            values.append(val)
            logger.debug(f"GetInt32 [{instance_id[:8]}]: vr={vr} = {val}")

        return GetInt32Response(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK),
            values=values
        )

    # ===== Variable access: Boolean =====

    def SetBoolean(self, request, context):
        """Set Boolean variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return SetBooleanResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        error = self._length_error(request)
        if error is not None:
            return SetBooleanResponse(base=error)

        fmu = self.instances[instance_id]

        for vr, val in zip(request.value_refs, request.values):
            fmu.boolean_vars[vr] = val
            logger.debug(f"SetBoolean [{instance_id[:8]}]: vr={vr} -> {val}")

        return SetBooleanResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )

    def GetBoolean(self, request, context):
        """Get Boolean variables"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return GetBooleanResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        values = []

        for vr in request.value_refs:
            val = fmu.boolean_vars.get(vr, False)
            values.append(val)
            logger.debug(f"GetBoolean [{instance_id[:8]}]: vr={vr} = {val}")

        return GetBooleanResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK),
            values=values
        )

    # ===== State management =====

    def GetState(self, request, context):
        """Get serialized FMU state"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return GetStateResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        serialized = fmu.serialize()

        logger.debug(f"GetState [{instance_id[:8]}]: {len(serialized)} bytes")

        return GetStateResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK),
            serialized_state=serialized
        )

    def SetState(self, request, context):
        """Restore FMU state from serialized data"""
        instance_id = request.instance_id
        if instance_id not in self.instances:
            return SetStateResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, "Invalid instance")
            )

        fmu = self.instances[instance_id]
        try:
            fmu.deserialize(request.serialized_state)
        except StateError as e:
            logger.warning(f"SetState [{instance_id[:8]}]: rejected: {e}")
            return SetStateResponse(
                base=self._make_response(Fmi3Status.FMI3_STATUS_ERROR, f"Invalid state: {e}")
            )

        logger.debug(f"SetState [{instance_id[:8]}]: restored to t={fmu.current_time:.3f}")

        return SetStateResponse(
            base=self._make_response(Fmi3Status.FMI3_STATUS_OK)
        )


def is_loopback(host: str) -> bool:
    """Whether host names only this machine"""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def warn_if_exposed(host: str) -> bool:
    """Log a warning if host is not a loopback address. Returns whether it is not."""
    if is_loopback(host):
        return False
    logger.warning(f"Listening on {host}, which is not a loopback address: anyone who can "
                   "reach this port can drive the mock, without authentication or TLS. "
                   "See SECURITY.md.")
    return True


def create_server(servicer: MockFmi3RemoteServicer, host: str = DEFAULT_HOST,
                  port: int = DEFAULT_PORT) -> Tuple[grpc.Server, int]:
    """Create the server, bound but not started. Port 0 picks a free port.

    gRPC sets SO_REUSEPORT by default, which lets a second server bind a port
    in use and share it. The mock turns it off, so that a port in use is an
    error.

    Returns:
        Tuple of (server, bound port)

    Raises:
        RuntimeError: if the address cannot be bound, for example because
            the port is in use
    """
    warn_if_exposed(host)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10),
                         options=[("grpc.so_reuseport", 0)])
    add_Fmi3RemoteServicer_to_server(servicer, server)
    bracketed = f"[{host}]" if ":" in host and not host.startswith("[") else host
    try:
        bound = server.add_insecure_port(f"{bracketed}:{port}")
    except RuntimeError:
        bound = 0
    if bound == 0:
        raise RuntimeError(f"Could not listen on {bracketed}:{port}; is the port in use?")
    return server, bound


def serve(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, enable_events: bool = False,
          event_times: Optional[List[float]] = None, event_at_current_point: bool = False):
    """Start the mock FMU backend server"""
    servicer = MockFmi3RemoteServicer(enable_events=enable_events, event_times=event_times,
                                      event_at_current_point=event_at_current_point)
    server, bound = create_server(servicer, host, port)

    logger.info("=" * 70)
    logger.info("Mock FMU Backend Server")
    logger.info("=" * 70)
    logger.info(f"Listening on {host}:{bound}")
    logger.info(f"Events enabled: {enable_events}")
    if enable_events:
        logger.info(f"Event times: {servicer.event_times}")
        if event_at_current_point:
            logger.info("Events at the communication point are reported")
    logger.info("=" * 70)

    server.start()

    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("\nShutting down server...")
        server.stop(0)


def parse_args(argv=None):
    import argparse

    parser = argparse.ArgumentParser(prog="python -m kirimasim_fmi.mock",
                                     description="Mock FMU Backend Server")
    parser.add_argument('--host', default=DEFAULT_HOST,
                        help=f'Address to listen on (default: {DEFAULT_HOST}); '
                             'any other than a loopback address gives a warning')
    parser.add_argument('--port', type=int, default=DEFAULT_PORT,
                        help=f'Server port (default: {DEFAULT_PORT}; 0 picks a free port)')
    parser.add_argument('--events', action='store_true', help='Enable event simulation')
    parser.add_argument('--event-times', type=lambda text: [float(t) for t in text.split(',')],
                        default=None, metavar='T1,T2,...',
                        help='Event times (default: 2.5,5.0,7.5)')
    parser.add_argument('--event-at-current-point', action='store_true',
                        help='Test setting: also report an event at the communication point, '
                             'once per instance')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    try:
        serve(host=args.host, port=args.port, enable_events=args.events,
              event_times=args.event_times, event_at_current_point=args.event_at_current_point)
    except RuntimeError as e:
        raise SystemExit(f"python -m kirimasim_fmi.mock: error: {e}") from None


if __name__ == "__main__":
    main()
