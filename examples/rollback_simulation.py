#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
FMI 3.0 Co-Simulation with Rollback (Early Return)

This example demonstrates the rollback mechanism when the FMU
returns early due to an event:

1. GetState() - save current state
2. DoStep() with early_return_allowed=True
3. If early_return=True:
   - SetState() to rollback
   - Adjust step size to last_successful_time
   - Retry DoStep(), unless the adjusted step is 0
"""

import logging

from kirimasim_fmi import FmuInstance

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DEFAULT_ADDRESS = "localhost:50051"


def run_rollback_simulation(address: str = DEFAULT_ADDRESS):
    """
    Run simulation with rollback support

    This is the procedure of the reference manual's Rollback section
    (docs/REFERENCE_MANUAL.md), for one instance:
    - Time t_n to t_{n+1} = t_n + H
    - If early_return occurs at t_e:
      1. Rollback to t_n
      2. Calculate H' = t_e - t_n
      3. Retry with adjusted step, if H' > 0. FMI 3.0.2 requires
         communicationStepSize > 0, and t_e may equal t_n: then the
         restored FMU is already at t_e, and no step is made.
    """

    # Configuration
    SERVER_ADDRESS = address
    START_TIME = 0.0
    STOP_TIME = 10.0
    BASE_STEP_SIZE = 0.5  # Larger step for demonstrating rollback

    logger.info("=" * 70)
    logger.info("FMI 3.0 Co-Simulation with Rollback Example")
    logger.info("=" * 70)

    with FmuInstance(
        server_address=SERVER_ADDRESS,
        instance_name="rollback_sim",
        logging_on=True,
        extra_options={
            'model': 'event_model',
            'enable_events': 'true'
        }
    ) as fmu:

        # Initialize FMU
        logger.info("\nInitializing FMU...")
        fmu.instantiate_co_simulation()
        fmu.setup_experiment(
            start_time=START_TIME,
            stop_time=STOP_TIME,
            tolerance=1e-6
        )

        fmu.enter_initialization_mode()
        fmu.exit_initialization_mode()

        # Simulation loop with rollback
        logger.info(f"\nStarting simulation: t={START_TIME} to {STOP_TIME}")
        logger.info(f"Base step size: {BASE_STEP_SIZE}\n")

        current_time = START_TIME
        step_count = 0
        rollback_count = 0

        while current_time < STOP_TIME:
            step_count += 1
            step_size = min(BASE_STEP_SIZE, STOP_TIME - current_time)

            logger.info(f"{'=' * 60}")
            logger.info(f"Step {step_count}: t={current_time:.3f}, H={step_size:.3f}")

            # 1. Save state before step (for rollback)
            logger.info("  [1] Saving state...")
            state_bytes = fmu.get_state()
            logger.info(f"      Saved {len(state_bytes)} bytes")

            # 2. Execute step with early return allowed
            logger.info("  [2] Executing DoStep...")
            try:
                status, event_enc, terminate_sim, early_ret, last_time = fmu.do_step(
                    current_time=current_time,
                    step_size=step_size,
                    early_return_allowed=True  # Allow early return on events
                )

                logger.info(f"      Status: {status.name}")
                logger.info(f"      Event: {event_enc}, Terminate: {terminate_sim}, "
                           f"EarlyReturn: {early_ret}, LastTime: {last_time:.3f}")

                # 3. Handle result
                if terminate_sim:
                    # The FMU is at last_successful_time, which FMI 3.0.2
                    # makes its internal time for any value of early_return.
                    logger.info("  [!] Simulation termination requested")
                    current_time = last_time
                    break

                if early_ret:
                    # Early return occurred - need to rollback and retry
                    logger.info(f"  [!] Early return at t_e={last_time:.3f}")

                    rollback_count += 1
                    event_time = last_time

                    # Option 1: Reject the step and rollback
                    logger.info("  [3] Rolling back to t_n...")
                    fmu.set_state(state_bytes)
                    logger.info(f"      Restored state at t={current_time:.3f}")

                    # Calculate new step size to reach event time
                    adjusted_step = event_time - current_time
                    event_enc2 = False

                    if adjusted_step <= 0.0:
                        # The event is at t_n itself: a step of size 0 is
                        # forbidden, and the restored FMU is already there.
                        logger.info("  [4] Event at the communication point: no step to repeat")
                    else:
                        logger.info(f"  [4] Retrying with adjusted H'={adjusted_step:.3f}")

                        # Retry with adjusted step
                        status2, event_enc2, terminate_sim2, early_ret2, last_time2 = fmu.do_step(
                            current_time=current_time,
                            step_size=adjusted_step,
                            early_return_allowed=False  # No further early return
                        )

                        logger.info(f"      Retry status: {status2.name}")

                        if terminate_sim2:
                            current_time = last_time2
                            break

                    # Update time to event point
                    current_time = event_time

                    if event_enc or event_enc2:
                        logger.info(f"  [*] Event processed at t={current_time:.3f}")

                else:
                    # Normal step completion
                    current_time += step_size
                    logger.info(f"  [OK] Advanced to t={current_time:.3f}")

                # Example: Read variables every few steps
                if step_count % 5 == 0:
                    try:
                        real_vals = fmu.get_real([0])
                        logger.info(f"      Variables: Real[0]={real_vals[0]:.4f}")
                    except Exception:
                        pass  # Variables might not exist in backend

            except Exception as e:
                logger.error(f"  [ERROR] Step failed: {e}")
                raise

        # Simulation complete
        logger.info("\n" + "=" * 70)
        logger.info("Simulation completed!")
        logger.info(f"  Total steps: {step_count}")
        logger.info(f"  Rollbacks: {rollback_count}")
        logger.info(f"  Final time: {current_time:.3f}")
        logger.info("=" * 70)

        # Terminate
        logger.info("\nTerminating...")
        fmu.terminate()


def demonstrate_state_comparison(address: str = DEFAULT_ADDRESS):
    """
    Demonstrate state save/restore by comparing values
    before and after rollback
    """

    logger.info("\n" + "=" * 70)
    logger.info("State Save/Restore Demonstration")
    logger.info("=" * 70)

    SERVER_ADDRESS = address

    with FmuInstance(
        server_address=SERVER_ADDRESS,
        instance_name="state_demo"
    ) as fmu:

        # Initialize
        fmu.instantiate_co_simulation()
        fmu.setup_experiment(start_time=0.0, stop_time=10.0)
        fmu.enter_initialization_mode()
        fmu.exit_initialization_mode()

        # Set initial values
        logger.info("\nSetting initial values...")
        fmu.set_real([0, 1], [1.0, 2.0])

        # Save state at t=0
        logger.info("Saving state at t=0...")
        state_t0 = fmu.get_state()

        # Read values
        vals_t0 = fmu.get_real([0, 1])
        logger.info(f"Values at t=0: {vals_t0}")

        # Advance simulation
        logger.info("\nAdvancing to t=1.0...")
        fmu.do_step(0.0, 1.0)

        # Read values at t=1
        vals_t1 = fmu.get_real([0, 1])
        logger.info(f"Values at t=1: {vals_t1}")

        # Rollback to t=0
        logger.info("\nRolling back to t=0...")
        fmu.set_state(state_t0)

        # Read values after rollback
        vals_after_rollback = fmu.get_real([0, 1])
        logger.info(f"Values after rollback: {vals_after_rollback}")

        # Verify
        if vals_after_rollback == vals_t0:
            logger.info("\n[SUCCESS] State restored correctly!")
        else:
            logger.warning("\n[WARNING] State may not match exactly")

        fmu.terminate()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="FMI 3.0 Co-Simulation with Rollback")
    parser.add_argument('--address', default=DEFAULT_ADDRESS,
                        help=f'Backend server address (default: {DEFAULT_ADDRESS})')
    parser.add_argument('--state-demo', action='store_true',
                        help='Run the state save/restore demonstration instead')

    args = parser.parse_args()

    if args.state_demo:
        demonstrate_state_comparison(args.address)
    else:
        run_rollback_simulation(args.address)
        print("\nTip: Run with --state-demo to see state save/restore demonstration")
