# FAQ

[日本語](FAQ.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Written on 2026-12-06 for milestone M0. The answers describe kirimasim-fmi as it is now. Details are in the [user manual](USER_MANUAL.md) and the [reference manual](REFERENCE_MANUAL.md), and terms in the [glossary](GLOSSARY.md).

- [Before you start](#before-you-start)
- [Running](#running)
- [The project](#the-project)

## Before you start

### What can kirimasim-fmi do now?

It drives FMU instances that run on a backend server, through its own gRPC protocol: it steps them, one or several together, reads and writes Float64, Int32 and Boolean variables, and saves and restores their states, with a coordinated rollback when one returns early at an event. The only backend so far is the mock, which has a small built-in model. Milestone M0 of the [plan](notes/plan.md) was completed on 2026-12-06.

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

### Which Python versions does it support?

Python 3.10 and later. CI runs the oldest, 3.10, and the newest stable one, 3.15, on Ubuntu 24.04 x86-64 and macOS 26 arm64. Windows has not been tried; the plan's decision E10 proposes adding it from M1.

### How is it related to the other kirimasim projects?

It is the importer of the series. kirimasim-ams M14–M16 are to make FMUs of analog blocks run by kirimaspice, of digital designs run by kirimasim, and of mixed-signal blocks; M5 here is to run them, and to compare the analog and digital FMUs connected by this master with the same design as one mixed-signal FMU.

## Running

### Is the parallel execution safe?

Not in general. `MultiSimulation.do_step_parallel` calls `DoStep` for several instances at once from threads of one process. Against a backend server, each call is a separate RPC, and the mock handles them in its own threads. But FMI 3.0.2 does not require an FMU's functions to be thread-safe, and allows the functions of different instances to be called in parallel only from different processes. Once M1 loads FMUs into the master's process, parallel steps there would break that rule, so M4 is to do them only in separate worker processes, and step FMUs inside the master's process one by one.

### Why does a rollback not repeat a step of size 0?

FMI 3.0.2 requires `communicationStepSize` to be greater than 0, and lets an FMU return early with `lastSuccessfulTime` equal to the communication point. Repeating the step up to that time would be a step of size 0, which is a forbidden call. The restored instances are already at that time, so the master only moves its time there ([reference manual](REFERENCE_MANUAL.md#rollback)).

### May I run the mock backend on a network?

Do not. It has no authentication or TLS, so whoever can reach its port can drive it. It listens on `127.0.0.1` by default and warns when `--host` names another address. Its states are JSON, so a state sent to it cannot run code, but it still trusts every client. See the [security policy](../SECURITY.md).

### Why is the GUI in PySide6 and not PyQt5?

PyQt5 is licensed under the GPL-3.0 or a commercial license. PySide6, the Qt project's own binding, is under the LGPL-3.0, which suits an Apache-2.0 project that only depends on it. The GUI is an optional extra, `kirimasim-fmi[gui]`, so the master does not need Qt at all.

### Why is the gRPC code not in the repository?

It is generated from `fmi3_remote.proto` when the package is built, so it never drifts from the protocol and no user has to run protoc. [CONTRIBUTING](../CONTRIBUTING.md#generated-code) gives the details.

## The project

### When was kirimasim-fmi created?

It was newly created in December 2026.

### May I include the output of commercial tools in an issue?

No. Do not include the output, logs, diagnostics or results of commercial simulators or co-simulation tools, including anonymized excerpts and summaries. The kirimasim series does not run commercial tools or compare with them. Explain what you expected with a section of FMI 3.0.2, an analytic solution, or a run of FMPy or fmusim, using FMUs you made yourself or the Reference FMUs.

### How can I take part?

For now the project accepts issues: bug reports, feature requests and proposals to the plan ([CONTRIBUTING](../CONTRIBUTING.md)). The plan's open decisions, E1–E10, are where proposals matter most.
