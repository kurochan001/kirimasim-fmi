# kirimasim-fmi reference manual

[日本語](REFERENCE_MANUAL.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Written on 2026-12-06 for milestone M0. It describes the code as it is; the [plan](notes/plan.md) says what changes in later milestones. Terms are in the [glossary](GLOSSARY.md).

## Contents

- [Package](#package)
- [`FmuInstance`](#fmuinstance)
- [`MultiSimulation`](#multisimulation)
- [Status codes and errors](#status-codes-and-errors)
- [Rollback](#rollback)
- [Protocol](#protocol)
- [Mock backend](#mock-backend)
- [GUI](#gui)
- [Known issues](#known-issues)

## Package

| Name | What it is |
| --- | --- |
| `kirimasim_fmi.FmuInstance` | One FMU instance on a backend server |
| `kirimasim_fmi.MultiSimulation` | Several `FmuInstance` objects stepped together |
| `kirimasim_fmi.FmuStepResult` | The result of one instance's step in a `MultiSimulation` |
| `kirimasim_fmi.Fmi3Status` | The FMI status codes, an `IntEnum` |
| `kirimasim_fmi.Fmi3Exception` | The exception raised for `ERROR` and `FATAL` |
| `kirimasim_fmi.mock` | The [mock backend](#mock-backend) |
| `kirimasim_fmi.gui` | The [GUI](#gui), with the `gui` extra |
| `kirimasim_fmi.proto` | The code generated from `fmi3_remote.proto` when the package is built |

Logging goes through the standard `logging` module, under the module names (`kirimasim_fmi.fmu_instance` and so on). The package configures no handlers.

At M0 the parts fit together like this:

![The kirimasim_fmi package runs in a Python process. The examples, the GUI or a script use FmuInstance directly, or through MultiSimulation, which steps several instances. Each FmuInstance sends gRPC requests naming an instance_id to a backend server, without TLS, and gets base.status and values back. At M0 the backend is the mock, which keeps one small model per instance. Planned: M1 loads FMU files without a server, and M4 runs each FMU in its own process.](diagrams/architecture.svg)

## `FmuInstance`

`FmuInstance(server_address, instance_name="fmu_instance", instantiation_token="", resource_path="", visible=False, logging_on=True, extra_options=None)` holds the settings of one instance. `server_address` is a gRPC target such as `localhost:50051`. `extra_options` is a dictionary of strings passed to the backend unchanged. Nothing is sent until a method is called.

| Method | RPC | Returns, or what it does |
| --- | --- | --- |
| `connect()` | — | Opens an insecure gRPC channel. A second call only logs a warning |
| `disconnect()` | — | Closes the channel |
| `instantiate_co_simulation()` | `InstantiateCoSimulation` | The `instance_id` the backend chose, which is also kept in `instance_id` |
| `setup_experiment(start_time=0.0, stop_time=None, tolerance=None)` | `SetupExperiment` | `None` means "not defined" |
| `enter_initialization_mode()`, `exit_initialization_mode()` | Same names | |
| `do_step(current_time, step_size, no_set_fmu_state_prior_to_current_point=True, no_set_fmu_state_prior_to_step=False, early_return_allowed=False)` | `DoStep` | `(status, event_encountered, terminate_simulation, early_return, last_successful_time)` |
| `set_real(value_refs, values)`, `get_real(value_refs)` | `SetReal`, `GetReal` | Float64 values, in the order of `value_refs` |
| `set_int32(...)`, `get_int32(...)` | `SetInt32`, `GetInt32` | Int32 values |
| `set_boolean(...)`, `get_boolean(...)` | `SetBoolean`, `GetBoolean` | Boolean values |
| `get_state()` | `GetState` | The serialized state, as `bytes` |
| `set_state(serialized_state)` | `SetState` | Restores a state from `get_state()` |
| `terminate()`, `reset()` | `Terminate`, `Reset` | |
| `free_instance()` | `FreeInstance` | Sets `instance_id` to `None`; does nothing if there is no instance |

- A method that needs a channel or an instance raises `RuntimeError` without one. A setter raises `ValueError` if `value_refs` and `values` differ in length.
- As a context manager, `with FmuInstance(...) as fmu:` connects on entry, and on exit frees the instance, if any, and disconnects. An error while freeing is logged, not raised.

The examples make the calls in this order:

![The calls of one FmuInstance in order: connect; instantiate_co_simulation, after which the instance is Instantiated; setup_experiment and the setters for start values; enter_initialization_mode, giving Initialization Mode; exit_initialization_mode, giving Step Mode, in which do_step, the getters and setters, and get_state and set_state repeat; terminate, giving Terminated; free_instance; and disconnect. Each method but connect and disconnect sends the RPC of the same name.](diagrams/instance-lifecycle.svg)

## `MultiSimulation`

`MultiSimulation(max_workers=None)` keeps instances by name, and the current communication point in `current_time`. `max_workers` bounds the threads of a parallel step; by default there is one per instance.

| Method | What it does |
| --- | --- |
| `add_fmu(name, fmu)`, `remove_fmu(name)` | Adds or removes an instance; a duplicate name raises `ValueError` |
| `initialize_all(start_time=0.0, stop_time=10.0, tolerance=1e-6)` | Connects and instantiates each instance that has no `instance_id`, then sets up the experiment and enters and exits Initialization Mode. An error is raised at once. Sets `current_time` to `start_time` |
| `do_step_parallel(step_size, early_return_allowed=False)` | Calls `do_step` on every instance at once, in threads, from `current_time` |
| `do_step_sequential(step_size, early_return_allowed=False)` | The same, one instance after another |
| `do_step_with_rollback(step_size)` | A parallel step with a coordinated [rollback](#rollback); returns `(results, had_rollback)` |
| `check_results(results)` | `(has_errors, should_terminate, has_events)`, each true if any result says so |
| `save_all_states()`, `restore_all_states(states)` | `get_state` and `set_state` on every instance, by name |
| `terminate_all()`, `cleanup_all()` | Terminate, or free and disconnect, every instance; errors are logged and the rest continue. `cleanup_all` disconnects an instance even if freeing it fails |

The step methods return one `FmuStepResult` per instance, in the order they finish: `fmu_name`, `status`, `event_encountered`, `terminate_simulation`, `early_return`, `last_successful_time` and `error`. An exception in one instance's step does not stop the others: its result has the status `ERROR`, the exception in `error`, and `current_time` as its time. `current_time` advances by `step_size` only if no instance returned early.

## Status codes and errors

Two kinds of failure are kept apart:

- **gRPC errors** are failures of the call itself: no server, a dropped connection, a timeout. The stub raises `grpc.RpcError`, which `FmuInstance` does not catch.
- **FMI statuses** are the backend's answer to a call that arrived. Every response carries `base.status` and `base.status_msg`. `ERROR` and `FATAL` raise `Fmi3Exception`, whose `status` and `message` give the status and `"<RPC>: <status_msg>"`. `WARNING` is logged, except from `do_step`, which returns it. `OK` and `DISCARD` pass silently, except from `do_step`, which returns them.

What each status, or a failed call, leads to:

| Status or failure | From `do_step` | From the other methods | In a `MultiSimulation` step result |
| --- | --- | --- | --- |
| `OK` | Returned | Passes silently | `status` is `OK` |
| `WARNING` | Returned, not logged | Logged as a warning | `status` is `WARNING`; not an error for `check_results` |
| `DISCARD` | Returned | Passes silently | `status` is `DISCARD`; not an error for `check_results` |
| `ERROR`, `FATAL` | Raises `Fmi3Exception` | Raises `Fmi3Exception` | `status` is `ERROR`, even for `FATAL`; the exception is in `error` |
| gRPC failure | Raises `grpc.RpcError` | Raises `grpc.RpcError` | `status` is `ERROR`; the exception is in `error` |

## Rollback

`do_step_with_rollback(H)` advances every instance from `current_time` (tₙ) by H, and if any instance returns early, brings them all to the earliest event time:

1. Save the state of every instance with `get_state`. A failure is raised.
2. Step every instance in parallel by H, with early return allowed.
3. If no instance returned early, return the results; `current_time` is tₙ + H.
4. Otherwise, let t* be the smallest `last_successful_time` among the instances that returned early.
5. Restore every instance to its saved state. If any restore fails, raise `RuntimeError`.
6. Let H′ = t* − tₙ. If H′ ≤ 0, make no step: set `current_time` to t* and return no results. FMI 3.0.2 requires `communicationStepSize` > 0, and an FMU may return early at the communication point itself, so H′ can be 0; a step of size 0 is not a smaller step but a forbidden call.
7. Otherwise step every instance in parallel by H′, with early return not allowed, set `current_time` to t*, and return those results.

![Three instances start at tₙ. Steps 1 to 3: every state is saved, and every instance steps by H with early return allowed; A reaches tₙ + H, B returns early at t*, and C at a later t′. Steps 4 and 5: every instance is restored to tₙ, B too. Step 7: every instance steps by H′ = t* − tₙ without early return, and current_time becomes t*. Step 6: if H′ ≤ 0, no step is made.](diagrams/coordinated-rollback.svg)

What each case calls and returns:

| Case | Calls to each instance | `results` | `had_rollback` | `current_time` after |
| --- | --- | --- | --- | --- |
| No instance returns early | `GetState`, `DoStep` by H | Those of the step by H | `False` | tₙ + H |
| The earliest early return is at t* > tₙ | `GetState`, `DoStep` by H, `SetState`, `DoStep` by H′ | Those of the step by H′ | `True` | t* |
| The earliest early return is at t* ≤ tₙ | `GetState`, `DoStep` by H, `SetState` | Empty | `True` | t* |

The single-instance example `examples/rollback_simulation.py` writes the same procedure by hand, step 6 included.

## Protocol

`proto/kirimasim_fmi/proto/fmi3_remote.proto` defines the package `fmi3remote` and the service `Fmi3Remote`. Each RPC mirrors one FMI function, with protobuf messages for its arguments and results.

| RPC | Request fields besides `instance_id` | Response fields besides `base` |
| --- | --- | --- |
| `InstantiateCoSimulation` | `instance_name`, `instantiation_token`, `resource_path`, `visible`, `logging_on`, `extra_options` (no `instance_id`) | `instance_id` |
| `SetupExperiment` | `tolerance_defined`, `tolerance`, `start_time`, `stop_time_defined`, `stop_time` | |
| `EnterInitializationMode`, `ExitInitializationMode`, `Terminate`, `Reset`, `FreeInstance` | | |
| `DoStep` | `current_communication_point`, `communication_step_size`, `no_set_fmu_state_prior_to_current_point`, `no_set_fmu_state_prior_to_step`, `early_return_allowed` | `event_encountered`, `terminate_simulation`, `early_return`, `last_successful_time` |
| `SetReal`, `SetInt32`, `SetBoolean` | `value_refs` (uint32), `values` of the same length | |
| `GetReal`, `GetInt32`, `GetBoolean` | `value_refs` | `values`, in the same order |
| `GetState` | | `serialized_state`, the state as bytes |
| `SetState` | `serialized_state` | |

- `base` is a `BaseResponse`: `status`, an `Fmi3Status` whose values 0–4 are `OK`, `WARNING`, `DISCARD`, `ERROR` and `FATAL`, and `status_msg`, free text.
- A backend serves any number of instances. `InstantiateCoSimulation` returns an `instance_id`, a string the backend chooses, and every later request names it.
- `GetState` stands for FMI's `fmi3GetFMUState` followed by `fmi3SerializeFMUState`, and `SetState` for `fmi3DeserializeFMUState` followed by `fmi3SetFMUState`. The bytes are the backend's own format; the master does not read them.
- `extra_options` carries backend-specific settings as strings, such as a model name.
- The protocol still has names and calls from FMI 2, listed in [known issues](#known-issues). M4 rewrites it in FMI 3.0.2 terms.

## Mock backend

`python -m kirimasim_fmi.mock` starts a backend for development and tests. Each instance is a small model:

| Value reference | Type | Value |
| --- | --- | --- |
| 0 | Float64 | The time t |
| 1 | Float64 | t² |
| 10 | Int32 | The number of steps taken |
| 20 | Boolean | Whether t > 0 |

- Each `DoStep` of size h advances t by h and rewrites the four values. A `Set*` call writes any value reference, and the next step rewrites 0, 1, 10 and 20; a `Get*` call of an unknown one returns 0 or false. A `Set*` call whose `value_refs` and `values` differ in length gets `ERROR` and writes nothing.
- `SetupExperiment` sets t to the start time. `terminate_simulation` becomes true once t reaches the stop time, 10.0 unless set.
- A request with an unknown `instance_id` gets `ERROR`, except `FreeInstance`, which gets `WARNING`.
- With `--events`, a `DoStep` that allows early return and whose interval (t, t + h] contains an event time returns early at the earliest such time, in whatever order the times were given, with `event_encountered` and `early_return` true. The instance stops at that time, since FMI 3.0.2 makes `lastSuccessfulTime` the FMU's internal time when `fmi3DoStep` returns; an event at the communication point leaves it where it was.
- States are UTF-8 JSON objects with exactly the keys `current_time`, `step_count`, `real_vars`, `int32_vars` and `boolean_vars`; the three tables map value references, written as decimal strings, to values. `SetState` checks the whole state before changing anything, and answers `ERROR` with a message for invalid JSON, missing or unexpected keys, a value of the wrong type or out of range, or a value reference that is not a uint32. The mock never uses pickle.

| Option | Meaning |
| --- | --- |
| `--host HOST` | Address to listen on, `127.0.0.1` by default. Any address that is not a loopback address logs a warning ([security](../SECURITY.md)) |
| `--port PORT` | Port, 50051 by default; 0 picks a free port, which the log gives. A port in use is an error: the mock turns off gRPC's default `SO_REUSEPORT`, which would let a second mock share the port |
| `--events` | Enable events |
| `--event-times T1,T2,...` | The event times, 2.5, 5.0 and 7.5 by default |
| `--event-at-current-point` | Test setting: an event at the communication point itself is reported too, in [t, t + h], so that `last_successful_time` can equal the communication point. Each event is then reported once per instance, and a restored state does not report it again |
| `--debug` | Log each call |

In Python, `kirimasim_fmi.mock.create_server(servicer, host, port)` returns a bound but not started `grpc.Server` and its port, or raises `RuntimeError` if it cannot listen, and `MockFmi3RemoteServicer(enable_events, event_times, event_at_current_point)` is the service; the tests use them.

## GUI

`kirimasim-fmi-gui` opens a window that runs one instance against a backend: the server address, the instance name, the start and stop times, the step size and the tolerance are set on the left. The step size must be greater than 0. The communication points are the start time plus multiples of the step size, and the last step ends at the stop time, shorter if the step size does not divide the interval, so that no step goes past the stop time. It steps with early return not allowed, and after each step reads value references 0 and 1 (Float64), 10 (Int32) and 20 (Boolean), which it shows in a table and plots. An error ends the run and frees the instance on the backend. Closing the window during a run stops it after the current step, and frees the instance too. The window is in English, or in Japanese with `--lang ja`; without `--lang`, it is in Japanese when the system's locale, `QLocale.system()`, is Japanese, and in English otherwise. Arguments other than `--lang` and `--help` go to Qt, such as `-style`. `kirimasim_fmi.gui.i18n` holds the Japanese texts, keyed by the English ones written in the code, and `tests/test_gui_i18n.py` checks that every text the window shows has one. It turns off Qt's high-DPI scaling through `QT_ENABLE_HIGHDPI_SCALING`, `QT_SCALE_FACTOR`, `QT_FONT_DPI`, `QT_AUTO_SCREEN_SCALE_FACTOR` and `XCURSOR_SIZE`, but sets each only if it is not set already, so a screen that needs scaling can set them, such as `QT_SCALE_FACTOR=2`. It needs the `gui` extra; without it, the command says so and exits.

## Known issues

The numbers are those of the plan's [table of the starting code's problems](notes/plan.md#starting-point).

| # | Issue | Fixed in |
| --- | --- | --- |
| 1 | FMU files cannot be loaded; only a backend server can be driven | M1 |
| 2 | The protocol mixes in FMI 2: `SetupExperiment` is an FMI 2 function (FMI 3 passes the experiment to `fmi3EnterInitializationMode`), variables are `Real`, `DoStep` returns `event_encountered` (`eventHandlingNeeded` in FMI 3.0.2), it has two `noSetFMUStatePrior…` flags where `fmi3DoStep` has one, and there are no Event Mode calls | M4 |
| 3 | `MultiSimulation` passes no values between instances: there are no connections | M2 |
| 5 | A rollback restores every instance, including those already at t*. Parallel steps run in threads of one process, but FMI 3.0.2 allows the functions of different instances to be called in parallel only from different processes | M3 and M4 |
| — | The results of a rollback are those of the repeated step, which does not allow early return; whether the first attempt met an event is only in the log | M3 |

Issue 4 of the plan, a `DoStep` of size 0 after a rollback, was fixed in M0, in `MultiSimulation` and in `examples/rollback_simulation.py` ([rollback](#rollback), step 6).
