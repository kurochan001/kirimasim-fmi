# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Multi-FMU co-simulation with parallel execution."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .fmu_instance import FmuInstance
from .status import Fmi3Status

logger = logging.getLogger(__name__)


@dataclass
class FmuStepResult:
    """Result of a single FMU step execution"""
    fmu_name: str
    status: Fmi3Status
    event_encountered: bool
    terminate_simulation: bool
    early_return: bool
    last_successful_time: float
    error: Optional[Exception] = None


class MultiSimulation:
    """
    Manager for multiple FMU instances with parallel step execution

    This class manages multiple FMU instances and executes their DoStep
    methods in parallel for improved performance.
    """

    def __init__(self, max_workers: Optional[int] = None):
        """
        Initialize multi-simulation manager

        Args:
            max_workers: Maximum number of parallel workers (default: number of FMUs)
        """
        self.fmus: Dict[str, FmuInstance] = {}
        self.max_workers = max_workers
        self.current_time = 0.0

    def add_fmu(self, name: str, fmu: FmuInstance) -> None:
        """
        Add FMU instance to simulation

        Args:
            name: Unique name for this FMU
            fmu: FmuInstance object
        """
        if name in self.fmus:
            raise ValueError(f"FMU '{name}' already exists")

        self.fmus[name] = fmu
        logger.info(f"Added FMU '{name}' to multi-simulation")

    def remove_fmu(self, name: str) -> None:
        """Remove FMU from simulation"""
        if name in self.fmus:
            del self.fmus[name]
            logger.info(f"Removed FMU '{name}' from multi-simulation")

    def initialize_all(self, start_time: float = 0.0, stop_time: float = 10.0,
                       tolerance: float = 1e-6) -> None:
        """
        Initialize all FMUs

        Args:
            start_time: Simulation start time
            stop_time: Simulation stop time
            tolerance: Solver tolerance
        """
        logger.info(f"Initializing {len(self.fmus)} FMUs...")

        for name, fmu in self.fmus.items():
            try:
                if not fmu.instance_id:
                    fmu.connect()
                    fmu.instantiate_co_simulation()

                fmu.setup_experiment(
                    start_time=start_time,
                    stop_time=stop_time,
                    tolerance=tolerance
                )

                fmu.enter_initialization_mode()
                fmu.exit_initialization_mode()

                logger.info(f"FMU '{name}' initialized successfully")

            except Exception as e:
                logger.error(f"Failed to initialize FMU '{name}': {e}")
                raise

        self.current_time = start_time
        logger.info("All FMUs initialized")

    def do_step_parallel(self, step_size: float,
                        early_return_allowed: bool = False) -> List[FmuStepResult]:
        """
        Execute DoStep for all FMUs in parallel

        Args:
            step_size: Communication step size
            early_return_allowed: Allow early return on events

        Returns:
            List of FmuStepResult for each FMU
        """
        results = []

        # Determine number of workers; at least one, as ThreadPoolExecutor
        # refuses 0 when there are no instances.
        num_workers = self.max_workers or max(1, len(self.fmus))

        def step_fmu(name: str, fmu: FmuInstance) -> FmuStepResult:
            """Execute single FMU step"""
            try:
                status, event, terminate, early_ret, last_time = fmu.do_step(
                    current_time=self.current_time,
                    step_size=step_size,
                    early_return_allowed=early_return_allowed
                )

                return FmuStepResult(
                    fmu_name=name,
                    status=status,
                    event_encountered=event,
                    terminate_simulation=terminate,
                    early_return=early_ret,
                    last_successful_time=last_time
                )

            except Exception as e:
                logger.error(f"FMU '{name}' step failed: {e}")
                return FmuStepResult(
                    fmu_name=name,
                    status=Fmi3Status.ERROR,
                    event_encountered=False,
                    terminate_simulation=False,
                    early_return=False,
                    last_successful_time=self.current_time,
                    error=e
                )

        # Execute in parallel
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            # Submit all tasks
            future_to_name = {
                executor.submit(step_fmu, name, fmu): name
                for name, fmu in self.fmus.items()
            }

            # Collect results as they complete
            for future in as_completed(future_to_name):
                result = future.result()
                results.append(result)

        # Update current time if no early return
        if not any(r.early_return for r in results):
            self.current_time += step_size

        return results

    def do_step_sequential(self, step_size: float,
                          early_return_allowed: bool = False) -> List[FmuStepResult]:
        """
        Execute DoStep for all FMUs sequentially (for comparison)

        Args:
            step_size: Communication step size
            early_return_allowed: Allow early return on events

        Returns:
            List of FmuStepResult for each FMU
        """
        results = []

        for name, fmu in self.fmus.items():
            try:
                status, event, terminate, early_ret, last_time = fmu.do_step(
                    current_time=self.current_time,
                    step_size=step_size,
                    early_return_allowed=early_return_allowed
                )

                results.append(FmuStepResult(
                    fmu_name=name,
                    status=status,
                    event_encountered=event,
                    terminate_simulation=terminate,
                    early_return=early_ret,
                    last_successful_time=last_time
                ))

            except Exception as e:
                logger.error(f"FMU '{name}' step failed: {e}")
                results.append(FmuStepResult(
                    fmu_name=name,
                    status=Fmi3Status.ERROR,
                    event_encountered=False,
                    terminate_simulation=False,
                    early_return=False,
                    last_successful_time=self.current_time,
                    error=e
                ))

        # Update current time
        if not any(r.early_return for r in results):
            self.current_time += step_size

        return results

    def check_results(self, results: List[FmuStepResult]) -> Tuple[bool, bool, bool]:
        """
        Check simulation results for errors, termination, or events

        Args:
            results: List of step results

        Returns:
            Tuple of (has_errors, should_terminate, has_events)
        """
        has_errors = any(r.status.is_error() or r.error for r in results)
        should_terminate = any(r.terminate_simulation for r in results)
        has_events = any(r.event_encountered for r in results)

        return has_errors, should_terminate, has_events

    def terminate_all(self) -> None:
        """Terminate all FMUs"""
        logger.info("Terminating all FMUs...")

        for name, fmu in self.fmus.items():
            try:
                fmu.terminate()
                logger.info(f"FMU '{name}' terminated")
            except Exception as e:
                logger.error(f"Failed to terminate FMU '{name}': {e}")

    def cleanup_all(self) -> None:
        """Free all FMU instances and disconnect"""
        logger.info("Cleaning up all FMUs...")

        for name, fmu in self.fmus.items():
            try:
                if fmu.instance_id:
                    fmu.free_instance()
                logger.info(f"FMU '{name}' cleaned up")
            except Exception as e:
                logger.error(f"Failed to cleanup FMU '{name}': {e}")
            finally:
                # The channel is closed even if freeing failed.
                fmu.disconnect()

    def __len__(self) -> int:
        """Return number of FMUs"""
        return len(self.fmus)

    def __contains__(self, name: str) -> bool:
        """Check if FMU exists"""
        return name in self.fmus

    def __getitem__(self, name: str) -> FmuInstance:
        """Get FMU by name"""
        return self.fmus[name]

    def do_step_with_rollback(self, step_size: float) -> Tuple[List[FmuStepResult], bool]:
        """
        Execute DoStep with automatic rollback on early return

        If any FMU returns early due to an event, all FMUs are rolled back
        to the previous state and re-executed with an adjusted step size.

        Args:
            step_size: Communication step size

        If the earliest event is at the communication point itself, the
        adjusted step would be 0, which FMI 3.0.2 forbids: no DoStep is made,
        the time becomes the event time, and the results are empty.

        Returns:
            Tuple of (results, had_rollback)
        """
        # 1. Save state of all FMUs before step
        states = {}
        for name, fmu in self.fmus.items():
            try:
                states[name] = fmu.get_state()
            except Exception as e:
                logger.error(f"Failed to save state for FMU '{name}': {e}")
                raise

        # 2. Execute parallel step with early return allowed
        results = self.do_step_parallel(
            step_size=step_size,
            early_return_allowed=True
        )

        # 3. Check for early returns
        early_returns = [r for r in results if r.early_return]

        if not early_returns:
            # No early return - normal completion
            return results, False

        # 4. Handle early return - rollback all FMUs
        min_event_time = min(r.last_successful_time for r in early_returns)

        logger.info(f"Early return detected at t={min_event_time:.3f}")
        logger.info(f"  Affected FMUs: {[r.fmu_name for r in early_returns]}")

        # 5. Rollback all FMUs
        logger.info(f"  Rolling back all {len(self.fmus)} FMUs to t={self.current_time:.3f}")

        rollback_errors = []
        for name, state in states.items():
            try:
                self.fmus[name].set_state(state)
            except Exception as e:
                logger.error(f"Failed to restore state for FMU '{name}': {e}")
                rollback_errors.append((name, e))

        if rollback_errors:
            raise RuntimeError(f"Rollback failed for {len(rollback_errors)} FMU(s)")

        # 6. Re-execute with adjusted step size to event time.
        # FMI 3.0.2 requires communicationStepSize > 0, and lastSuccessfulTime
        # may equal the communication point. Then the restored FMUs are
        # already at the event time: no DoStep is made, and the results are
        # empty, since no step produced them.
        adjusted_step = min_event_time - self.current_time
        if adjusted_step <= 0.0:
            logger.info("  Event at the communication point: no step to re-execute")
            self.current_time = min_event_time
            return [], True

        logger.info(f"  Re-executing with adjusted step H'={adjusted_step:.3f}")

        retry_results = self.do_step_parallel(
            step_size=adjusted_step,
            early_return_allowed=False  # Disable early return on retry
        )

        # Update time to event time
        self.current_time = min_event_time

        return retry_results, True

    def save_all_states(self) -> Dict[str, bytes]:
        """
        Save states of all FMUs

        Returns:
            Dictionary mapping FMU name to serialized state
        """
        states = {}
        for name, fmu in self.fmus.items():
            states[name] = fmu.get_state()
        return states

    def restore_all_states(self, states: Dict[str, bytes]) -> None:
        """
        Restore states of all FMUs

        Args:
            states: Dictionary mapping FMU name to serialized state
        """
        for name, state in states.items():
            if name in self.fmus:
                self.fmus[name].set_state(state)
