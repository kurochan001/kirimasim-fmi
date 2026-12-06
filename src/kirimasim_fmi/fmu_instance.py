# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""FMU instance class for FMI 3.0 Co-Simulation."""

import logging
from typing import Dict, List, Optional, Tuple

import grpc

from .proto.fmi3_remote_pb2 import (
    DoStepRequest,
    EnterInitializationModeRequest,
    ExitInitializationModeRequest,
    FreeInstanceRequest,
    GetBooleanRequest,
    GetInt32Request,
    GetRealRequest,
    GetStateRequest,
    InstantiateCoSimulationRequest,
    ResetRequest,
    SetBooleanRequest,
    SetInt32Request,
    SetRealRequest,
    SetStateRequest,
    SetupExperimentRequest,
    TerminateRequest,
)
from .proto.fmi3_remote_pb2_grpc import Fmi3RemoteStub
from .status import Fmi3Exception, Fmi3Status

logger = logging.getLogger(__name__)


class FmuInstance:
    """
    FMU Instance wrapper for FMI 3.0 Co-Simulation via gRPC

    This class provides a Python interface to communicate with a remote
    FMU backend (SystemVerilog, SPICE, etc.) via Protobuf RPC.
    """

    def __init__(self, server_address: str, instance_name: str = "fmu_instance",
                 instantiation_token: str = "", resource_path: str = "",
                 visible: bool = False, logging_on: bool = True,
                 extra_options: Optional[Dict[str, str]] = None):
        """
        Initialize FMU instance connection

        Args:
            server_address: gRPC server address (e.g., "localhost:50051")
            instance_name: FMI instance name
            instantiation_token: FMI instantiation token (GUID)
            resource_path: Resource path for FMU
            visible: Visibility flag
            logging_on: Enable logging
            extra_options: Backend-specific options
        """
        self.server_address = server_address
        self.instance_name = instance_name
        self.instance_id: Optional[str] = None
        self.channel: Optional[grpc.Channel] = None
        self.stub: Optional[Fmi3RemoteStub] = None

        # Store initialization parameters
        self._init_params = {
            'instance_name': instance_name,
            'instantiation_token': instantiation_token,
            'resource_path': resource_path,
            'visible': visible,
            'logging_on': logging_on,
            'extra_options': extra_options or {}
        }

        logger.info(f"FmuInstance created for {instance_name} @ {server_address}")

    def connect(self) -> None:
        """Connect to gRPC server"""
        if self.channel is not None:
            logger.warning("Already connected")
            return

        logger.info(f"Connecting to {self.server_address}")
        self.channel = grpc.insecure_channel(self.server_address)
        self.stub = Fmi3RemoteStub(self.channel)
        logger.info("Connected successfully")

    def disconnect(self) -> None:
        """Disconnect from gRPC server"""
        if self.channel is not None:
            self.channel.close()
            self.channel = None
            self.stub = None
            logger.info("Disconnected")

    def _check_response(self, response, operation: str) -> None:
        """Check response status and raise exception if error"""
        status = Fmi3Status(response.base.status)
        if status.is_error():
            raise Fmi3Exception(status, f"{operation}: {response.base.status_msg}")
        if status == Fmi3Status.WARNING:
            logger.warning(f"{operation}: {response.base.status_msg}")

    # ===== Lifecycle methods =====

    def instantiate_co_simulation(self) -> str:
        """
        Instantiate Co-Simulation FMU

        Returns:
            instance_id: Unique identifier for this instance
        """
        if self.stub is None:
            raise RuntimeError("Not connected. Call connect() first.")

        request = InstantiateCoSimulationRequest(**self._init_params)
        response = self.stub.InstantiateCoSimulation(request)

        self._check_response(response, "InstantiateCoSimulation")
        self.instance_id = response.instance_id
        logger.info(f"Instantiated: instance_id={self.instance_id}")

        return self.instance_id

    def setup_experiment(self, start_time: float = 0.0,
                         stop_time: Optional[float] = None,
                         tolerance: Optional[float] = None) -> None:
        """
        Setup experiment parameters

        Args:
            start_time: Start time of simulation
            stop_time: Stop time (optional)
            tolerance: Solver tolerance (optional)
        """
        if self.instance_id is None:
            raise RuntimeError("Not instantiated. Call instantiate_co_simulation() first.")

        request = SetupExperimentRequest(
            instance_id=self.instance_id,
            start_time=start_time,
            stop_time_defined=(stop_time is not None),
            stop_time=stop_time if stop_time is not None else 0.0,
            tolerance_defined=(tolerance is not None),
            tolerance=tolerance if tolerance is not None else 0.0
        )
        response = self.stub.SetupExperiment(request)
        self._check_response(response, "SetupExperiment")
        logger.info(f"Setup: start={start_time}, stop={stop_time}, tol={tolerance}")

    def enter_initialization_mode(self) -> None:
        """Enter initialization mode"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = EnterInitializationModeRequest(instance_id=self.instance_id)
        response = self.stub.EnterInitializationMode(request)
        self._check_response(response, "EnterInitializationMode")
        logger.info("Entered initialization mode")

    def exit_initialization_mode(self) -> None:
        """Exit initialization mode"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = ExitInitializationModeRequest(instance_id=self.instance_id)
        response = self.stub.ExitInitializationMode(request)
        self._check_response(response, "ExitInitializationMode")
        logger.info("Exited initialization mode")

    def terminate(self) -> None:
        """Terminate simulation"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = TerminateRequest(instance_id=self.instance_id)
        response = self.stub.Terminate(request)
        self._check_response(response, "Terminate")
        logger.info("Terminated")

    def reset(self) -> None:
        """Reset FMU to initial state"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = ResetRequest(instance_id=self.instance_id)
        response = self.stub.Reset(request)
        self._check_response(response, "Reset")
        logger.info("Reset")

    def free_instance(self) -> None:
        """Free FMU instance"""
        if self.instance_id is None:
            return

        request = FreeInstanceRequest(instance_id=self.instance_id)
        response = self.stub.FreeInstance(request)
        self._check_response(response, "FreeInstance")
        logger.info(f"Freed instance {self.instance_id}")
        self.instance_id = None

    # ===== Step execution =====

    def do_step(self, current_time: float, step_size: float,
                no_set_fmu_state_prior_to_current_point: bool = True,
                no_set_fmu_state_prior_to_step: bool = False,
                early_return_allowed: bool = False) -> Tuple[Fmi3Status, bool, bool, bool, float]:
        """
        Execute one simulation step

        Args:
            current_time: Current communication point
            step_size: Communication step size
            no_set_fmu_state_prior_to_current_point: Rollback constraint
            no_set_fmu_state_prior_to_step: Rollback constraint
            early_return_allowed: Allow early return on events

        Returns:
            Tuple of (status, event_encountered, terminate_simulation,
                     early_return, last_successful_time)
        """
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = DoStepRequest(
            instance_id=self.instance_id,
            current_communication_point=current_time,
            communication_step_size=step_size,
            no_set_fmu_state_prior_to_current_point=no_set_fmu_state_prior_to_current_point,
            no_set_fmu_state_prior_to_step=no_set_fmu_state_prior_to_step,
            early_return_allowed=early_return_allowed
        )
        response = self.stub.DoStep(request)

        status = Fmi3Status(response.base.status)
        if status.is_error():
            raise Fmi3Exception(status, f"DoStep: {response.base.status_msg}")

        return (status,
                response.event_encountered,
                response.terminate_simulation,
                response.early_return,
                response.last_successful_time)

    # ===== Variable access: Real (Float64) =====

    def set_real(self, value_refs: List[int], values: List[float]) -> None:
        """Set Real (Float64) variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")
        if len(value_refs) != len(values):
            raise ValueError("value_refs and values must have same length")

        request = SetRealRequest(
            instance_id=self.instance_id,
            value_refs=value_refs,
            values=values
        )
        response = self.stub.SetReal(request)
        self._check_response(response, "SetReal")

    def get_real(self, value_refs: List[int]) -> List[float]:
        """Get Real (Float64) variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = GetRealRequest(
            instance_id=self.instance_id,
            value_refs=value_refs
        )
        response = self.stub.GetReal(request)
        self._check_response(response, "GetReal")

        return list(response.values)

    # ===== Variable access: Int32 =====

    def set_int32(self, value_refs: List[int], values: List[int]) -> None:
        """Set Int32 variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")
        if len(value_refs) != len(values):
            raise ValueError("value_refs and values must have same length")

        request = SetInt32Request(
            instance_id=self.instance_id,
            value_refs=value_refs,
            values=values
        )
        response = self.stub.SetInt32(request)
        self._check_response(response, "SetInt32")

    def get_int32(self, value_refs: List[int]) -> List[int]:
        """Get Int32 variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = GetInt32Request(
            instance_id=self.instance_id,
            value_refs=value_refs
        )
        response = self.stub.GetInt32(request)
        self._check_response(response, "GetInt32")

        return list(response.values)

    # ===== Variable access: Boolean =====

    def set_boolean(self, value_refs: List[int], values: List[bool]) -> None:
        """Set Boolean variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")
        if len(value_refs) != len(values):
            raise ValueError("value_refs and values must have same length")

        request = SetBooleanRequest(
            instance_id=self.instance_id,
            value_refs=value_refs,
            values=values
        )
        response = self.stub.SetBoolean(request)
        self._check_response(response, "SetBoolean")

    def get_boolean(self, value_refs: List[int]) -> List[bool]:
        """Get Boolean variables"""
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = GetBooleanRequest(
            instance_id=self.instance_id,
            value_refs=value_refs
        )
        response = self.stub.GetBoolean(request)
        self._check_response(response, "GetBoolean")

        return list(response.values)

    # ===== State management (rollback) =====

    def get_state(self) -> bytes:
        """
        Get serialized FMU state

        Returns:
            Serialized state as bytes
        """
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = GetStateRequest(instance_id=self.instance_id)
        response = self.stub.GetState(request)
        self._check_response(response, "GetState")

        logger.debug(f"Got state: {len(response.serialized_state)} bytes")
        return response.serialized_state

    def set_state(self, serialized_state: bytes) -> None:
        """
        Restore FMU state from serialized data

        Args:
            serialized_state: Serialized state bytes from get_state()
        """
        if self.instance_id is None:
            raise RuntimeError("Not instantiated")

        request = SetStateRequest(
            instance_id=self.instance_id,
            serialized_state=serialized_state
        )
        response = self.stub.SetState(request)
        self._check_response(response, "SetState")

        logger.debug(f"Set state: {len(serialized_state)} bytes")

    # ===== Context manager support =====

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        try:
            if self.instance_id is not None:
                self.free_instance()
        except Exception as e:
            logger.error(f"Error in cleanup: {e}")
        finally:
            self.disconnect()
        return False
