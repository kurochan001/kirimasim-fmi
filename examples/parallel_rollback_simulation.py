#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
Parallel Multi-FMU Simulation with Rollback

This example demonstrates coordinated rollback across multiple FMUs when
any FMU returns early due to an event.
"""

import logging
import sys

from kirimasim_fmi import FmuInstance, MultiSimulation

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DEFAULT_ADDRESS = "localhost:50051"


def run_parallel_rollback_simulation(address: str = DEFAULT_ADDRESS):
    """
    Run parallel multi-FMU simulation with coordinated rollback

    Demonstrates:
    1. Multiple FMU instances running in parallel
    2. Event detection in any FMU
    3. Coordinated rollback of all FMUs
    4. Re-execution with adjusted step size
    """

    # Configuration
    SERVER_ADDRESS = address
    START_TIME = 0.0
    STOP_TIME = 10.0
    BASE_STEP_SIZE = 0.5
    NUM_FMUS = 3

    logger.info("=" * 70)
    logger.info("Parallel Multi-FMU Simulation with Rollback")
    logger.info("=" * 70)
    logger.info(f"Number of FMUs: {NUM_FMUS}")
    logger.info(f"Time: {START_TIME} → {STOP_TIME}, Base step: {BASE_STEP_SIZE}")
    logger.info("Events enabled on backend (t=2.5, 5.0, 7.5)")
    logger.info("")

    # Create multi-simulation manager
    multi_sim = MultiSimulation(max_workers=NUM_FMUS)

    try:
        # Create FMU instances
        logger.info(f"Creating {NUM_FMUS} FMU instances...")
        for i in range(NUM_FMUS):
            fmu = FmuInstance(
                server_address=SERVER_ADDRESS,
                instance_name=f"parallel_rollback_fmu_{i}",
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

        # Simulation loop with rollback
        logger.info("-" * 70)
        logger.info("SIMULATION WITH ROLLBACK")
        logger.info("-" * 70)

        step_count = 0
        rollback_count = 0

        while multi_sim.current_time < STOP_TIME:
            step_count += 1
            step_size = min(BASE_STEP_SIZE, STOP_TIME - multi_sim.current_time)

            logger.info(f"\n{'=' * 60}")
            logger.info(f"Step {step_count}: t={multi_sim.current_time:.3f}, H={step_size:.3f}")

            # Execute with automatic rollback
            results, had_rollback = multi_sim.do_step_with_rollback(step_size)

            if had_rollback:
                rollback_count += 1
                logger.info(f"  [ROLLBACK] #{rollback_count}")

            # Check results
            has_errors, should_terminate, has_events = multi_sim.check_results(results)

            # Display results
            logger.info("  Results:")
            for result in results:
                status_str = "✓" if result.status.is_ok() else "✗"
                event_str = " EVENT" if result.event_encountered else ""
                logger.info(f"    {status_str} {result.fmu_name}: "
                           f"status={result.status.name}, "
                           f"last_time={result.last_successful_time:.3f}"
                           f"{event_str}")

            if has_errors:
                logger.error("Errors detected, stopping simulation")
                break

            if should_terminate:
                logger.info("Termination requested")
                break

            logger.info(f"  [OK] Advanced to t={multi_sim.current_time:.3f}")

        # Summary
        logger.info("\n" + "=" * 70)
        logger.info("SIMULATION SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Total steps:      {step_count}")
        logger.info(f"Rollbacks:        {rollback_count}")
        logger.info(f"Final time:       {multi_sim.current_time:.3f}")
        logger.info(f"Rollback ratio:   {rollback_count/step_count*100:.1f}%")

        if rollback_count > 0:
            logger.info("\n✓ Coordinated rollback mechanism working correctly!")
        else:
            logger.info("\n✓ No events detected, simulation completed normally")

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


def demonstrate_manual_rollback(address: str = DEFAULT_ADDRESS):
    """Demonstrate manual state save/restore for multiple FMUs"""

    logger.info("\n" + "=" * 70)
    logger.info("Manual State Save/Restore Demo")
    logger.info("=" * 70)

    SERVER_ADDRESS = address
    NUM_FMUS = 2

    multi_sim = MultiSimulation()

    # Create FMUs
    for i in range(NUM_FMUS):
        fmu = FmuInstance(
            server_address=SERVER_ADDRESS,
            instance_name=f"manual_rollback_fmu_{i}",
            logging_on=False
        )
        multi_sim.add_fmu(f"FMU_{i}", fmu)

    # Initialize
    multi_sim.initialize_all(start_time=0.0, stop_time=5.0)

    # Save states at t=0
    logger.info("\n1. Saving states at t=0...")
    states_t0 = multi_sim.save_all_states()
    logger.info(f"   Saved {len(states_t0)} FMU states")

    # Execute some steps
    logger.info("\n2. Executing 3 steps...")
    for i in range(3):
        multi_sim.do_step_parallel(step_size=0.5)
        logger.info(f"   Step {i+1}: t={multi_sim.current_time:.1f}")

    # Display current values
    logger.info("\n3. Reading values at t=1.5:")
    for name, fmu in multi_sim.fmus.items():
        vals = fmu.get_real([0, 1])
        logger.info(f"   {name}: Real[0]={vals[0]:.3f}, Real[1]={vals[1]:.3f}")

    # Restore to t=0
    logger.info("\n4. Restoring to t=0...")
    multi_sim.restore_all_states(states_t0)
    multi_sim.current_time = 0.0

    # Display values after restore
    logger.info("\n5. Reading values after restore:")
    for name, fmu in multi_sim.fmus.items():
        vals = fmu.get_real([0, 1])
        logger.info(f"   {name}: Real[0]={vals[0]:.3f}, Real[1]={vals[1]:.3f}")

    logger.info("\n✓ Manual rollback demonstrated successfully!")

    # Cleanup
    multi_sim.terminate_all()
    multi_sim.cleanup_all()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Parallel Multi-FMU Rollback Simulation")
    parser.add_argument('--manual', action='store_true',
                       help='Run manual rollback demo instead')
    parser.add_argument('--address', default=DEFAULT_ADDRESS,
                        help=f'Backend server address (default: {DEFAULT_ADDRESS})')

    args = parser.parse_args()

    if args.manual:
        demonstrate_manual_rollback(args.address)
    else:
        run_parallel_rollback_simulation(args.address)

    print("\nNote: Make sure to start the mock backend with --events flag:")
    print("  python -m kirimasim_fmi.mock --events")
