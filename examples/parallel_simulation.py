#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
Parallel Multi-FMU Co-Simulation Example

This example demonstrates parallel execution of multiple FMU instances
and compares performance with sequential execution.
"""

import logging
import math
import sys
import time

from kirimasim_fmi import FmuInstance, MultiSimulation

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


def run_parallel_simulation(address: str = DEFAULT_ADDRESS):
    """
    Run multi-FMU simulation with parallel DoStep execution

    Demonstrates:
    1. Multiple FMU instances
    2. Parallel step execution
    3. Performance comparison (parallel vs sequential)
    """

    # Configuration
    SERVER_ADDRESS = address
    START_TIME = 0.0
    STOP_TIME = 5.0
    STEP_SIZE = 0.1
    NUM_FMUS = 4  # Number of FMU instances to simulate

    logger.info("=" * 70)
    logger.info("Parallel Multi-FMU Co-Simulation Example")
    logger.info("=" * 70)
    logger.info(f"Number of FMUs: {NUM_FMUS}")
    logger.info(f"Time: {START_TIME} → {STOP_TIME}, Step: {STEP_SIZE}")
    logger.info("")

    # Create multi-simulation manager
    multi_sim = MultiSimulation(max_workers=NUM_FMUS)

    try:
        # Create and add multiple FMU instances
        logger.info(f"Creating {NUM_FMUS} FMU instances...")
        for i in range(NUM_FMUS):
            fmu = FmuInstance(
                server_address=SERVER_ADDRESS,
                instance_name=f"fmu_{i}",
                logging_on=False
            )
            multi_sim.add_fmu(f"FMU_{i}", fmu)

        logger.info(f"Created {len(multi_sim)} FMU instances\n")

        # Initialize all FMUs
        logger.info("Initializing all FMUs...")
        multi_sim.initialize_all(
            start_time=START_TIME,
            stop_time=STOP_TIME,
            tolerance=1e-6
        )
        logger.info("All FMUs initialized\n")

        # ===== Parallel Execution =====
        logger.info("-" * 70)
        logger.info("PARALLEL EXECUTION")
        logger.info("-" * 70)

        start_parallel = time.time()
        step_count_parallel = 0

        multi_sim.current_time = START_TIME
        points = communication_points(START_TIME, STOP_TIME, STEP_SIZE)

        for next_time in points[1:]:
            # Execute all FMUs in parallel
            results = multi_sim.do_step_parallel(
                step_size=next_time - multi_sim.current_time,
                early_return_allowed=False
            )

            step_count_parallel += 1

            # Check results
            has_errors, should_terminate, has_events = multi_sim.check_results(results)

            if has_errors:
                logger.error("Errors detected in parallel execution")
                for result in results:
                    if result.error:
                        logger.error(f"  {result.fmu_name}: {result.error}")
                break

            if should_terminate:
                logger.info("Termination requested")
                break

            # Log progress every 10 steps
            if step_count_parallel % 10 == 0:
                logger.debug(f"  Step {step_count_parallel}: t={multi_sim.current_time:.2f}")

        end_parallel = time.time()
        parallel_time = end_parallel - start_parallel

        logger.info("Parallel execution completed:")
        logger.info(f"  Steps: {step_count_parallel}")
        logger.info(f"  Time: {parallel_time:.4f} seconds")
        logger.info(f"  Steps/sec: {step_count_parallel/parallel_time:.2f}")
        logger.info("")

        # ===== Sequential Execution (for comparison) =====
        logger.info("-" * 70)
        logger.info("SEQUENTIAL EXECUTION (for comparison)")
        logger.info("-" * 70)

        # Reset all FMUs
        for name, fmu in multi_sim.fmus.items():
            fmu.reset()

        # Re-initialize
        multi_sim.initialize_all(
            start_time=START_TIME,
            stop_time=STOP_TIME,
            tolerance=1e-6
        )

        start_sequential = time.time()
        step_count_sequential = 0

        multi_sim.current_time = START_TIME

        for next_time in points[1:]:
            # Execute all FMUs sequentially
            results = multi_sim.do_step_sequential(
                step_size=next_time - multi_sim.current_time,
                early_return_allowed=False
            )

            step_count_sequential += 1

            # Check results
            has_errors, should_terminate, has_events = multi_sim.check_results(results)

            if has_errors or should_terminate:
                break

            # Log progress every 10 steps
            if step_count_sequential % 10 == 0:
                logger.debug(f"  Step {step_count_sequential}: t={multi_sim.current_time:.2f}")

        end_sequential = time.time()
        sequential_time = end_sequential - start_sequential

        logger.info("Sequential execution completed:")
        logger.info(f"  Steps: {step_count_sequential}")
        logger.info(f"  Time: {sequential_time:.4f} seconds")
        logger.info(f"  Steps/sec: {step_count_sequential/sequential_time:.2f}")
        logger.info("")

        # ===== Performance Comparison =====
        logger.info("=" * 70)
        logger.info("PERFORMANCE COMPARISON")
        logger.info("=" * 70)

        speedup = sequential_time / parallel_time
        efficiency = speedup / NUM_FMUS * 100

        logger.info(f"Parallel time:   {parallel_time:.4f} seconds")
        logger.info(f"Sequential time: {sequential_time:.4f} seconds")
        logger.info(f"Speedup:         {speedup:.2f}x")
        logger.info(f"Efficiency:      {efficiency:.1f}%")
        logger.info(f"Time saved:      {sequential_time - parallel_time:.4f} seconds "
                    f"({(1-parallel_time/sequential_time)*100:.1f}%)")
        logger.info("")

        if speedup > 1.5:
            logger.info("✓ Significant performance improvement with parallel execution!")
        elif speedup > 1.1:
            logger.info("✓ Moderate performance improvement with parallel execution")
        else:
            logger.info("! Limited speedup - consider network latency or overhead")

        # Cleanup
        logger.info("\nCleaning up...")
        multi_sim.terminate_all()
        multi_sim.cleanup_all()

        logger.info("\n" + "=" * 70)
        logger.info("Simulation completed successfully!")
        logger.info("=" * 70)

    except Exception as e:
        logger.error(f"\nError: {e}", exc_info=True)
        # Cleanup on error
        try:
            multi_sim.terminate_all()
            multi_sim.cleanup_all()
        except Exception:
            pass
        sys.exit(1)


def run_simple_parallel_example(address: str = DEFAULT_ADDRESS):
    """Simple example of parallel FMU execution"""

    logger.info("\n" + "=" * 70)
    logger.info("Simple Parallel Execution Example")
    logger.info("=" * 70)

    SERVER_ADDRESS = address
    NUM_FMUS = 3

    # Create multi-simulation
    multi_sim = MultiSimulation()

    # Add FMUs
    for i in range(NUM_FMUS):
        fmu = FmuInstance(
            server_address=SERVER_ADDRESS,
            instance_name=f"simple_fmu_{i}",
            logging_on=False
        )
        multi_sim.add_fmu(f"FMU_{i}", fmu)

    # Initialize
    multi_sim.initialize_all(start_time=0.0, stop_time=2.0)

    # Run simulation
    current_time = 0.0
    stop_time = 2.0
    step_size = 0.5

    logger.info(f"\nRunning {NUM_FMUS} FMUs in parallel...")

    while current_time < stop_time:
        logger.info(f"\nStep at t={current_time:.1f}:")

        # Parallel execution
        results = multi_sim.do_step_parallel(step_size)

        # Display results
        for result in results:
            logger.info(f"  {result.fmu_name}: status={result.status.name}, "
                       f"last_time={result.last_successful_time:.1f}")

        current_time = multi_sim.current_time

    # Cleanup
    multi_sim.terminate_all()
    multi_sim.cleanup_all()

    logger.info("\nSimple example completed!")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Parallel Multi-FMU Simulation")
    parser.add_argument('--simple', action='store_true',
                       help='Run simple example instead of performance comparison')
    parser.add_argument('--address', default=DEFAULT_ADDRESS,
                        help=f'Backend server address (default: {DEFAULT_ADDRESS})')

    args = parser.parse_args()

    if args.simple:
        run_simple_parallel_example(args.address)
    else:
        run_parallel_simulation(args.address)
