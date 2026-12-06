#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
Simple FMI 3.0 Co-Simulation example

This example demonstrates the basic usage of FmuInstance:
1. Instantiate
2. Setup experiment
3. Initialize
4. Run simulation loop
5. Terminate and cleanup
"""

import logging
import math
import sys

from kirimasim_fmi import FmuInstance

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DEFAULT_ADDRESS = "localhost:50051"


def communication_points(start: float, stop: float, step: float) -> list:
    """The communication points start, start + step, ..., ending at stop

    Each point is start + n * step, not the previous point plus step:
    adding 0.1 a hundred times gives 9.99999999999998, which is below 10,
    so a loop that adds up the steps would make a 101st step past the stop
    time. FMI 3.0.2 makes computing past a defined stop time an error. The
    last step ends at stop itself, and is shorter if step does not divide
    the interval.
    """
    count = max(0, math.ceil((stop - start) / step - 1e-9))
    return [start + n * step for n in range(count)] + [stop]


def run_simple_simulation(address: str = DEFAULT_ADDRESS):
    """Run a simple FMI simulation"""

    # Configuration
    SERVER_ADDRESS = address  # Backend server address
    START_TIME = 0.0
    STOP_TIME = 10.0
    STEP_SIZE = 0.1

    logger.info("=" * 60)
    logger.info("Simple FMI 3.0 Co-Simulation Example")
    logger.info("=" * 60)

    # Create FMU instance
    fmu = FmuInstance(
        server_address=SERVER_ADDRESS,
        instance_name="simple_sim",
        logging_on=True,
        extra_options={
            'model': 'test_model',
            'config': 'default'
        }
    )

    try:
        # Connect to backend server
        logger.info("\n1. Connecting to backend server...")
        fmu.connect()

        # Instantiate Co-Simulation
        logger.info("\n2. Instantiating Co-Simulation...")
        instance_id = fmu.instantiate_co_simulation()
        logger.info(f"   Instance ID: {instance_id}")

        # Setup experiment
        logger.info("\n3. Setting up experiment...")
        fmu.setup_experiment(
            start_time=START_TIME,
            stop_time=STOP_TIME,
            tolerance=1e-6
        )

        # Set initial values (example)
        logger.info("\n4. Setting initial values...")
        # Example: Set Real variables (value_ref: 0, 1)
        fmu.set_real([0, 1], [1.0, 2.0])
        # Example: Set Int32 variables (value_ref: 10)
        fmu.set_int32([10], [42])
        # Example: Set Boolean variables (value_ref: 20)
        fmu.set_boolean([20], [True])

        # Enter initialization mode
        logger.info("\n5. Entering initialization mode...")
        fmu.enter_initialization_mode()

        # Exit initialization mode
        logger.info("\n6. Exiting initialization mode...")
        fmu.exit_initialization_mode()

        # Main simulation loop
        logger.info("\n7. Running simulation loop...")
        logger.info(f"   Start: {START_TIME}, Stop: {STOP_TIME}, Step: {STEP_SIZE}")

        step_count = 0
        points = communication_points(START_TIME, STOP_TIME, STEP_SIZE)

        for current_time, next_time in zip(points, points[1:]):
            # Execute one step
            status, event_enc, terminate_sim, early_ret, last_time = fmu.do_step(
                current_time=current_time,
                step_size=next_time - current_time,
                early_return_allowed=False
            )

            step_count += 1
            current_time = next_time

            # Get some variables (example)
            if step_count % 10 == 0:
                real_vals = fmu.get_real([0, 1])
                int_vals = fmu.get_int32([10])
                bool_vals = fmu.get_boolean([20])

                logger.info(f"   Step {step_count}: t={current_time:.2f}, "
                           f"Real={real_vals}, Int={int_vals}, Bool={bool_vals}")

            # Check for termination
            if terminate_sim:
                logger.info("   Simulation requested termination")
                break

            if event_enc:
                logger.info(f"   Event encountered at t={current_time:.2f}")

        logger.info(f"\n8. Simulation completed ({step_count} steps)")

        # Terminate simulation
        logger.info("\n9. Terminating simulation...")
        fmu.terminate()

        # Free instance
        logger.info("\n10. Freeing instance...")
        fmu.free_instance()

        # Disconnect
        logger.info("\n11. Disconnecting...")
        fmu.disconnect()

        logger.info("\n" + "=" * 60)
        logger.info("Simulation finished successfully!")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"\nError: {e}", exc_info=True)
        # Cleanup on error
        try:
            if fmu.instance_id is not None:
                fmu.free_instance()
            fmu.disconnect()
        except Exception:
            pass
        sys.exit(1)


def run_with_context_manager(address: str = DEFAULT_ADDRESS):
    """Run simulation using context manager (recommended)"""

    SERVER_ADDRESS = address
    START_TIME = 0.0
    STOP_TIME = 5.0
    STEP_SIZE = 0.1

    logger.info("\n" + "=" * 60)
    logger.info("Context Manager Example")
    logger.info("=" * 60)

    # Using context manager for automatic cleanup
    with FmuInstance(
        server_address=SERVER_ADDRESS,
        instance_name="context_sim",
        logging_on=True
    ) as fmu:
        # Instantiate and setup
        fmu.instantiate_co_simulation()
        fmu.setup_experiment(start_time=START_TIME, stop_time=STOP_TIME)

        # Initialize
        fmu.enter_initialization_mode()
        fmu.exit_initialization_mode()

        # Simulation loop
        points = communication_points(START_TIME, STOP_TIME, STEP_SIZE)
        for current_time, next_time in zip(points, points[1:]):
            status, _, terminate, _, _ = fmu.do_step(
                current_time=current_time,
                step_size=next_time - current_time
            )

            if terminate:
                break

        # Terminate
        fmu.terminate()

        logger.info("Context manager simulation completed!")
        # Cleanup happens automatically when exiting context


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Simple FMI 3.0 Co-Simulation")
    parser.add_argument('--address', default=DEFAULT_ADDRESS,
                        help=f'Backend server address (default: {DEFAULT_ADDRESS})')
    parser.add_argument('--context', action='store_true',
                        help='Run the context manager example instead')

    args = parser.parse_args()

    if args.context:
        run_with_context_manager(args.address)
    else:
        run_simple_simulation(args.address)
        print("\nTip: Run with --context to see context manager usage")
