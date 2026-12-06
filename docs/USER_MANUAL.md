# kirimasim-fmi user manual

[日本語](USER_MANUAL.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Written on 2026-12-06 for milestone M0. At M0, kirimasim-fmi drives FMU instances on a backend server; it cannot load FMU files yet (M1). Everything here runs against the mock backend. Details of each command and class are in the [reference manual](REFERENCE_MANUAL.md).

## Contents

- [Requirements](#requirements)
- [Install](#install)
- [Start the mock backend](#start-the-mock-backend)
- [Run the examples](#run-the-examples)
- [Use it from Python](#use-it-from-python)
- [Use the GUI](#use-the-gui)
- [Run the tests](#run-the-tests)
- [Troubleshooting](#troubleshooting)
- [Reporting a problem](#reporting-a-problem)

## Requirements

- Python 3.10 or later. CI runs Python 3.10 and 3.15 on Ubuntu 24.04 x86-64 and macOS 26 arm64; on 2026-12-06 the tests also passed on macOS 27.2.1 arm64 with Python 3.14.7. Windows has not been tried.
- pip, which installs grpcio and protobuf, and for the GUI, PySide6 and matplotlib.
- No protoc: installing generates the gRPC code.

## Install

There is no release yet, so install from a checkout, in a virtual environment:

```sh
git clone https://github.com/kurochan001/kirimasim-fmi.git
cd kirimasim-fmi
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[gui,test]'
```

The extras are optional: `gui` adds the GUI, and `test` adds pytest. `pip install -e .` installs the master and the mock alone. The `-e` (editable) install lets you change the code without reinstalling; after a change to `proto/`, run the same `pip install` again.

## Start the mock backend

```sh
python -m kirimasim_fmi.mock            # without events
python -m kirimasim_fmi.mock --events   # early return at t = 2.5, 5.0 and 7.5
```

The mock listens on `127.0.0.1:50051` and logs each instance it creates. Stop it with Ctrl-C. `--port` changes the port, `--event-times 1.0,4.0` the event times, and `--debug` logs every call. `--host` changes the address, but read the [security policy](../SECURITY.md) first: the mock has no authentication.

## Run the examples

Each example connects to `localhost:50051`; `--address HOST:PORT` connects elsewhere.

| Command | Needs `--events` | What it shows |
| --- | --- | --- |
| `python examples/simple_simulation.py` | No | The life cycle of one instance, setting and reading variables, and steps of 0.1 up to t = 10 |
| `python examples/simple_simulation.py --context` | No | The same with a context manager, which frees the instance at the end |
| `python examples/rollback_simulation.py` | Yes | Saving the state, early return, restoring and repeating the step up to the event |
| `python examples/rollback_simulation.py --state-demo` | No | Saving a state, stepping, and restoring it |
| `python examples/parallel_simulation.py` | No | Four instances stepped in threads and then one by one, with the times compared |
| `python examples/parallel_simulation.py --simple` | No | Three instances stepped in threads |
| `python examples/parallel_rollback_simulation.py` | Yes | Three instances with a coordinated rollback at each event |
| `python examples/parallel_rollback_simulation.py --manual` | No | Saving and restoring the states of two instances by hand |

With `--events`, `rollback_simulation.py` and `parallel_rollback_simulation.py` each report three rollbacks and end at t = 10.

## Use it from Python

```python
from kirimasim_fmi import FmuInstance

with FmuInstance(server_address="localhost:50051", instance_name="demo") as fmu:
    fmu.instantiate_co_simulation()
    fmu.setup_experiment(start_time=0.0, stop_time=1.0)
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()
    t = 0.0
    while t < 1.0:
        status, event, terminate, early, last = fmu.do_step(t, 0.25)
        t += 0.25
        print(t, fmu.get_real([0, 1]))   # the mock's t and t²
    fmu.terminate()
```

The calls, the RPCs they send and the FMI state after each:

![The calls of one FmuInstance in order: connect; instantiate_co_simulation, after which the instance is Instantiated; setup_experiment and the setters for start values; enter_initialization_mode, giving Initialization Mode; exit_initialization_mode, giving Step Mode, in which do_step, the getters and setters, and get_state and set_state repeat; terminate, giving Terminated; free_instance; and disconnect. Each method but connect and disconnect sends the RPC of the same name.](diagrams/instance-lifecycle.svg)

For several instances, add each to a `MultiSimulation` and call `initialize_all`, then `do_step_parallel` or `do_step_with_rollback` in a loop, as the parallel examples do. Errors from the backend raise `Fmi3Exception`; a missing server raises `grpc.RpcError` ([reference manual](REFERENCE_MANUAL.md#status-codes-and-errors)).

## Use the GUI

With the `gui` extra installed and a mock running:

```sh
kirimasim-fmi-gui
```

Check the server address on the left, set the times and the step size, and press the start button. The table shows the latest values, and the plot shows the Float64 values above and the others below. The stop button ends the run, and the clear button empties the plot and the log.

The window is in English, or in Japanese if the system's locale is Japanese. To choose, add `--lang en` or `--lang ja`, such as `kirimasim-fmi-gui --lang en`.

## Run the tests

```sh
pytest
```

The tests start their own mocks on free ports of `127.0.0.1`, so no mock need be running. They run the four examples in all their modes, check their results, check that no step of size 0 follows a rollback, that the examples and the GUI do not step past the stop time, that the mock stops at the event when it returns early, rejects broken states, listens on `127.0.0.1` by default and refuses a port in use, and that the GUI builds and runs a simulation. Without the `gui` extra, the GUI tests are skipped. On Linux without a display, run them with `QT_QPA_PLATFORM=offscreen`.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `ModuleNotFoundError: No module named 'kirimasim_fmi.proto.fmi3_remote_pb2'` | The generated code is missing: the package was not installed, or a checkout was used without installing. Run `pip install -e .` |
| `grpc.RpcError` with `StatusCode.UNAVAILABLE` | No backend at that address. Start the mock, or check `--address` |
| `Could not listen on 127.0.0.1:50051; is the port in use?` when starting the mock | Another program, often a mock started earlier, listens on that port. Stop it, or give this mock its own `--port` |
| `Fmi3Exception: FMI Error [ERROR]: …: Invalid instance` | The instance was freed, or the mock was restarted. Instantiate again |
| `The GUI needs the gui extra` | Run `pip install -e '.[gui]'` |
| `ImportError: libEGL.so.1: cannot open shared object file` when importing PySide6 | Qt's GUI library needs the EGL library, which a minimal Linux system may lack. On Debian or Ubuntu, run `sudo apt-get install libegl1` |
| Qt cannot load the platform plugin `xcb` | On a machine without a display, set `QT_QPA_PLATFORM=offscreen` (tests only) |

## Reporting a problem

Use the [bug report form](https://github.com/kurochan001/kirimasim-fmi/issues/new/choose), as [CONTRIBUTING](../CONTRIBUTING.md) says: the commands, the backend and its options, the versions, what you expected and the log. Report a vulnerability privately, as the [security policy](../SECURITY.md) says.
