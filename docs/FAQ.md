# FAQ

[Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one. · [日本語](FAQ.ja.md)

Before using a result as evidence, check the conditions in [open-source tools and approved uses](OPEN_SOURCE_TOOLS.md).

Written on 2026-12-06 for milestone M0. The answers describe kirimasim-fmi as it is now. Details are in the [user manual](USER_MANUAL.md) and the [reference manual](REFERENCE_MANUAL.md), and terms in the [glossary](GLOSSARY.md).

- [Before you start](#before-you-start)
- [Running](#running)
- [The GUI](#the-gui)
- [What comes next](#what-comes-next)
- [The project](#the-project)

## Before you start

### What can kirimasim-fmi do now?

It drives FMU instances that run on a backend server, through its own gRPC protocol: it steps them, one or several together, reads and writes Float64, Int32 and Boolean variables, and saves and restores their states, with a coordinated rollback when one returns early at an event. The only backend so far is the mock, which has a small built-in model. Milestone M0 of the [plan](notes/plan.md) was completed on 2026-12-06.

### How do I install it?

It is not on PyPI yet: the first release, 0.1.0, is planned with M1. Install it from a clone of the repository, in a virtual environment:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
```

`pip install -e .` alone installs the master and the mock, with grpcio and protobuf. The `gui` extra adds PySide6 and matplotlib, and `test` adds pytest. The install also generates the gRPC code. The [user manual](USER_MANUAL.md#install) gives the details.

### Can it load FMU files?

Not yet. M1 is to load FMI 3 Co-Simulation FMUs with FMPy, check their capability flags, and run one FMU to match FMPy and fmusim. Until then there is no `modelDescription.xml` reader and no loading of an FMU's binary.

### Can it run FMUs made by other tools, such as Simulink?

Not yet, because M0 loads no FMU files. From M1, the plan is to run FMUs made by any tool, as long as they follow FMI 3.0.2 and support Co-Simulation: kirimasim-fmi relies only on what the standard defines, and loads FMUs through FMPy. This is planned, not checked. No FMU file has been run here yet, and the FMUs of particular tools will not be tried here, because the series does not run commercial tools.

An FMU can be run when:

- Its `modelDescription.xml` has an `fmiVersion` that begins with `3.` and a `<CoSimulation>` element. FMI 2 FMUs and FMUs with Model Exchange only are out of scope. An FMU is a ZIP file, so this file can be read after unpacking it.
- It has a binary for the machine it runs on, such as `binaries/x86_64-linux/` or `binaries/aarch64-darwin/`.
- It needs nothing outside the FMU that the machine lacks, such as a runtime or a license of the tool that made it. The tool's documentation says whether its FMUs do.
- It uses no clocks, arrays or Scheduled Execution, and its variables are of the types supported by then: Float64, Int32 and Boolean first, the other types after them.

One FMU runs from M1; connecting several comes in M2, and events with early return and rollback in M3. Until then, running the FMU in FMPy or fmusim is a first check. If an FMU does not run here, report it as the [answer on commercial tools](#may-i-include-the-output-of-commercial-tools-in-an-issue) says, without the output of the tool that made it.

### Will it support FMI 2, Model Exchange, clocks or arrays?

No. The plan leaves FMI 2, Model Exchange, Scheduled Execution, clocks, arrays and the FMI layered standards out of scope: kirimasim-fmi is to run FMI 3 Co-Simulation FMUs. Of the variable types, M1 is to handle Float64, Int32 and Boolean first, as now, and Float32, the other integer types, String and Binary after them. A change of scope can be proposed with the plan proposal form ([CONTRIBUTING](../CONTRIBUTING.md)).

### How does it differ from FMPy or fmusim?

The plan compares it with FMPy and fmusim, which run one FMU at a time. kirimasim-fmi is to build on them rather than replace them: from M1 it is to load FMUs through FMPy, and to check its runs of one FMU against FMPy and fmusim. What it is to add is several FMUs connected together (M2), events across them with early return, Event Mode and rollback (M3), FMUs in other processes or on other machines (M4), and a GUI that runs such a system (M6). FMPy's Container FMU, which the plan considers as an independent check of connected FMUs, has not been checked with FMI 3 FMUs yet (decision E8).

### Which Python versions does it support?

Python 3.12 and later. CI runs the oldest, 3.12, and the newest stable one, 3.15, on Ubuntu 24.04 x86-64 and macOS 26 arm64. Windows has not been tried; the plan's decision E10 proposes adding it from M1.

### How is it related to the other kirimasim projects?

It is the importer of the series. kirimasim-ams M14–M16 are to make FMUs of analog blocks run by kirimaspice, of digital designs run by kirimasim, and of mixed-signal blocks; M5 here is to run them, and to compare the analog and digital FMUs connected by this master with the same design as one mixed-signal FMU. The [diagram of the series](diagrams/series.svg) shows the repositories and how they connect.

## Running

### What does the mock backend simulate?

Each instance is a small model whose variables change with every step: value reference 0 (Float64) is the time t, 1 is t², 10 (Int32) counts the steps, and 20 (Boolean) is whether t > 0. With `--events`, it has events at 2.5, 5.0 and 7.5 s, or at the times given by `--event-times`; a step that allows early return and passes an event returns early at the earliest one. It listens on `127.0.0.1:50051`; `--port` changes the port, and `--port 0` picks a free one. `python -m kirimasim_fmi.mock --help` lists the options.

### How do I see an event and a rollback?

Start the mock with events, and in another terminal run the example that rolls back three instances:

```sh
python -m kirimasim_fmi.mock --events
python examples/parallel_rollback_simulation.py
```

At each event the instances return early, and the master restores the states it saved before the step and steps every instance again, up to the earliest event. The example reports three rollbacks and ends at t = 10. `examples/rollback_simulation.py` shows the same with one instance. The [reference manual](REFERENCE_MANUAL.md#rollback) gives each step.

### Is the parallel execution safe?

Not in general. `MultiSimulation.do_step_parallel` calls `DoStep` for several instances at once from threads of one process. Against a backend server, each call is a separate RPC, and the mock handles them in its own threads. But FMI 3.0.2 does not require an FMU's functions to be thread-safe, and allows the functions of different instances to be called in parallel only from different processes. Once M1 loads FMUs into the master's process, parallel steps there would break that rule, so M4 is to do them only in separate worker processes, and step FMUs inside the master's process one by one.

### Why does a rollback not repeat a step of size 0?

FMI 3.0.2 requires `communicationStepSize` to be greater than 0, and lets an FMU return early with `lastSuccessfulTime` equal to the communication point. Repeating the step up to that time would be a step of size 0, which is a forbidden call. The restored instances are already at that time, so the master only moves its time there ([reference manual](REFERENCE_MANUAL.md#rollback)).

### May I run the mock backend on a network?

Do not. It has no authentication or TLS, so whoever can reach its port can drive it. It listens on `127.0.0.1` by default and warns when `--host` names another address. Its states are JSON, so a state sent to it cannot run code, but it still trusts every client. See the [security policy](../SECURITY.md).

### Why does the protocol have `SetupExperiment`, an FMI 2 function?

The protocol, `fmi3_remote.proto`, still mixes in FMI 2, as the plan's issue 2 of the [starting code](notes/plan.md#starting-point) says: `SetupExperiment`, variables named `Real`, and `event_encountered` where FMI 3.0.2 has `eventHandlingNeeded`. It is the project's own protocol to a backend, not FMI's C API. M4 is to rework it to FMI 3.0.2: no `SetupExperiment`, the tolerance and the start and stop times given to `EnterInitializationMode`, calls by type such as `GetFloat64`, and the calls of Event Mode.

### Why is the gRPC code not in the repository?

It is generated from `fmi3_remote.proto` when the package is built, so it never drifts from the protocol and no user has to run protoc. [CONTRIBUTING](../CONTRIBUTING.md#generated-code) gives the details.

## The GUI

### How do I show the GUI in English or in Japanese?

Add `--lang en` or `--lang ja`, such as `kirimasim-fmi-gui --lang en`. Without it, the window is in Japanese if the system's locale is Japanese, and in English otherwise. The axis labels of the plot and the names of the variables are in English in both.

### What if the GUI is too small or too large on my screen?

The GUI turns off Qt's high-DPI scaling, but sets `QT_ENABLE_HIGHDPI_SCALING`, `QT_SCALE_FACTOR`, `QT_FONT_DPI`, `QT_AUTO_SCREEN_SCALE_FACTOR` and `XCURSOR_SIZE` only when they are not set already. To scale it, set them yourself, such as `QT_SCALE_FACTOR=2 kirimasim-fmi-gui`. That `QT_SCALE_FACTOR=2` doubles Qt's device pixel ratio was checked on macOS 27.2.1 with PySide6 6.12.1, on the screen and offscreen; Linux and Windows were not checked.

### Why does the GUI not start?

- `The GUI needs the gui extra`: install it with `pip install -e '.[gui]'`.
- `ImportError: libEGL.so.1` on Linux: Qt needs the EGL library. On Debian or Ubuntu, run `sudo apt-get install libegl1`.
- Qt cannot load the platform plugin `xcb`: there is no display. The GUI needs one; `QT_QPA_PLATFORM=offscreen` is only for the tests.

The [troubleshooting table](USER_MANUAL.md#troubleshooting) of the user manual has these and other errors.

### Why is the GUI in PySide6 and not PyQt5?

PyQt5 is licensed under the GPL-3.0 or a commercial license. PySide6, the Qt project's own binding, is under the LGPL-3.0, which suits an Apache-2.0 project that only depends on it. The GUI is an optional extra, `kirimasim-fmi[gui]`, so the master does not need Qt at all.

## What comes next

### What comes after M0?

M1 is next: loading FMI 3 Co-Simulation FMUs through FMPy, a command, `kirimasim-fmi run`, that runs one FMU and writes CSV, and release 0.1.0. Then M2 is to connect FMUs from a TOML file with CSV results, M3 to handle events with Event Mode and rollback, and M4 to run FMUs in other processes and on other machines. M5 is to run the FMUs of kirimasim-ams, M6 to bring a GUI that runs a TOML system and VCD output, and M7 to read SSP files. The plan's [roadmap](notes/plan.md#roadmap) shows what each needs; it sets no dates.

### Can other FMI importers use kirimasim-fmi as an FMU?

Not now, and it is not decided. The [proxy FMU plan](notes/proxy-fmu.md) proposes, as M8 after M4, a proxy FMU that kirimasim-fmi makes from an FMU: other importers, such as FMPy or fmusim, would load the proxy, and it would forward each call to the real FMU running in `kirimasim-fmi serve` on another machine. kirimasim-fmi itself would not become an FMU. It is made only if the owner decides E11 for it; E12–E16 are the decisions of its design.

## The project

### When was kirimasim-fmi created?

It was newly created in December 2026.

### Under what license is it?

The Apache License 2.0 with LLVM Exceptions (`Apache-2.0 WITH LLVM-exception`), as kirimasim-ams is: see [LICENSE](../LICENSE), and [LICENSE.md](../LICENSE.md) for a reading copy. The `gui` extra installs PySide6, which is under the LGPL-3.0, as a separate package; none of its code is copied here.

### May I include the output of commercial tools in an issue?

No. Do not include the output, logs, diagnostics or results of commercial simulators or co-simulation tools, including anonymized excerpts and summaries. The kirimasim series does not run commercial tools or compare with them. Explain what you expected with a section of FMI 3.0.2, an analytic solution, or a run of FMPy or fmusim, using FMUs you made yourself or the Reference FMUs.

### How do I report a vulnerability?

Privately, not in an issue: open the repository's **Security** tab and choose **Report a vulnerability**, which is GitHub's private vulnerability reporting. The [security policy](../SECURITY.md) says what happens next.

### How can I take part?

For now the project accepts issues, not pull requests: bug reports, feature requests and proposals to the plan ([CONTRIBUTING](../CONTRIBUTING.md)). The plan's open decisions, E1–E11, and those of the proxy FMU plan, E12–E16, are where proposals matter most.

### Are AI tools used to develop it?

Yes. A commit that an AI tool helped with says so in an `Assisted-by:` trailer, such as `Assisted-by: Claude Code:Claude Opus 5.5`, and contributions made with AI tools are welcome under the same rules ([CONTRIBUTING](../CONTRIBUTING.md#use-of-ai-tools)). Every change is pushed only when a person says so, and goes through the same tests and checks.
