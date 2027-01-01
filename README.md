# kirimasim-fmi

We use AI to assist development. People decide specifications and acceptance. [AI policy](AI_POLICY.md)

[日本語](README.ja.md)

[Documentation guide](docs/README.md) · [User manual](docs/USER_MANUAL.md) · [Reference manual](docs/REFERENCE_MANUAL.md) · [Glossary](docs/GLOSSARY.md) · [FAQ](docs/FAQ.md) · [Plan](docs/notes/plan.md)

[![CI](https://github.com/kurochan001/kirimasim-fmi/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-fmi/actions/workflows/ci.yml?query=branch%3Amain)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](#try-it-with-the-mock-backend)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

### Use of commercial simulators and other commercial EDA tools

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, and publication of comparisons and evaluation results.

To avoid license violations, keep development independent and make verification reproducible, this project prohibits the following activities regardless of the license terms of any individual product.

- Running commercial simulators or other commercial electronic design automation (EDA) tools for the purpose of development, investigation, comparison, or verification within this project
- Comparing behavior, performance or results with those of these products
- Reverse engineering these products or investigating how they work internally
- Asking a third party to perform any of the above activities
- Using or posting output or diagnostics from these products

This prohibition also covers third-party results, anonymized excerpts and summaries. Sharing this material through file attachments or external links is also prohibited.

Base implementation and verification on published standards and specifications, minimal examples you create to reproduce the behavior, analytical solutions, independent reference models and [open-source tools approved by the project](docs/OPEN_SOURCE_TOOLS.md).

## Project overview

An FMI 3 co-simulation master, written in Python. It drives FMI 3 Co-Simulation FMUs and steps them together, with early return and rollback for events. In the kirimasim series it is the importer, the side that loads and runs FMUs: milestones M14–M16 of [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) make analog, digital and mixed-signal FMUs, and kirimasim-fmi is to run them together with FMUs made by other tools.

It is to work on both sides of FMI: as an importer that runs FMUs and, if the proposed M8 is decided, as the FMU side for other importers. They would load a proxy FMU that kirimasim-fmi makes, and through it run the real FMU on another machine; kirimasim-fmi itself does not become an FMU.

![The kirimasim series on 2026-12-06. kirimasim, a SystemVerilog simulator, and kirimaspice, a SPICE circuit simulator, are joined by kirimasim-ams, a mixed-signal bridge that uses VPI and kirimaspice's C API and has completed M1 to M5. kirimasim-tests and kirimasim-uvm-tests test kirimasim against IEEE 1800-2023 and IEEE 1800.2-2020, and kirimasim-regress runs regressions from a verification plan. Planned: kirimasim-ams M14 to M16 make analog, digital and mixed-signal FMI 3 FMUs, and kirimasim-fmi, this repository, which has completed M0, runs them from M5, with FMUs of other tools, such as plant models, from M1. Proposed and not decided: as M8, a proxy FMU would let other FMI 3 importers, such as FMPy or fmusim, run an FMU on another machine through kirimasim-fmi.](docs/diagrams/series.svg)

## What it is for

kirimasim-fmi is for running models made by different tools as one simulation, when each model is an FMI 3 Co-Simulation FMU. It is planned for these uses:

- Simulating a whole system: electronic circuits that kirimasim-ams makes into FMUs, connected with plant models made by other tools, such as a motor or a power supply (M2, M5).
- Checking the error of co-simulation: an analog FMU and a digital FMU connected by this master, compared with the same design as one mixed-signal FMU, such as a PLL (M5).
- Handling events that cross FMUs, such as a switch or an impact, with early return, Event Mode and rollback (M3).
- Running one FMU from the command line and writing its results as CSV (M1), and running FMUs in separate processes or on other machines (M4).
- Proposed, not decided: letting other FMI 3 importers, such as FMPy or fmusim, use an FMU on another machine through a proxy FMU that kirimasim-fmi makes (M8, decision E11).

At M0 it loads no FMU files and drives only the mock backend, so for now it serves to:

- Learn the calls of FMI 3 co-simulation (instantiate, initialize, repeat `doStep`, terminate) by running the four examples and the GUI.
- Try early return and the coordinated rollback of several instances on the mock.
- Develop the master itself, on its tests and CI.

It is not yet for simulation work on real models, and building a backend on the current protocol is not advised, because M4 rewrites it. The uses that name a milestone are planned and not checked; [Status](#status) below and the [plan](docs/notes/plan.md) give the details.

## Status

Milestone M0 of the [plan](docs/notes/plan.md), which sets up the repository with its tests and CI, was completed on 2026-12-06; M1, loading FMU files, is next. What works now:

- `FmuInstance` drives one FMU instance on a backend server through the project's own gRPC protocol, `fmi3_remote.proto`: life cycle, `DoStep` with early return, Float64, Int32 and Boolean variables, and state save and restore.
- `MultiSimulation` steps several instances, in threads or one by one, with a coordinated rollback when one returns early.
- A mock backend, `python -m kirimasim_fmi.mock`, for development and tests.
- A GUI, `kirimasim-fmi-gui`, in English or Japanese, that runs one instance and plots its variables.

![The GUI after a run. On the left, the server address and the instance name, the start time, stop time, step size and tolerance, the start, stop and clear buttons, and the last value of each variable. On the right, Real[0] and Real[1] plotted against time above, Int32[10] and Boolean[20] below, and the log of the run.](docs/images/gui.png)

The GUI after one run with its default settings, from 0 to 10 s in steps of 0.1 s, against the mock, which sets Real[0] to t, Real[1] to t², Int32[10] to the number of steps, and Boolean[20] to whether t > 0. The window is in English, or in Japanese with `--lang ja` or a Japanese locale. Captured on 2026-12-06 on macOS 27.2.1 with Python 3.14.7, PySide6 6.12.1, matplotlib 3.11.2 and Qt's offscreen platform; how it looks on Linux and Windows was not checked.

![The kirimasim_fmi package runs in a Python process. The examples, the GUI or a script use FmuInstance directly, or through MultiSimulation, which steps several instances. Each FmuInstance sends gRPC requests naming an instance_id to a backend server, without TLS, and gets base.status and values back. At M0 the backend is the mock, which keeps one small model per instance. Planned: M1 loads FMU files without a server, and M4 runs each FMU in its own process.](docs/diagrams/architecture.svg)

Planned, by milestone of the [plan](docs/notes/plan.md):

| Not yet | Milestone |
| --- | --- |
| Loading FMU files through FMPy, and checking what each FMU can do | M1, with release 0.1.0 |
| Connecting the variables of several FMUs from a TOML file, and writing CSV | M2 |
| Event Mode, and exact and ordered handling of events across FMUs | M3 |
| The protocol in FMI 3.0.2 terms, `kirimasim-fmi serve`, parallel steps in separate processes, TLS | M4 |
| Running the FMUs of kirimasim-ams M14–M16 | M5 |
| A GUI that runs a TOML system, and VCD output | M6 |
| Reading the system from an SSP 2.0.1 file | M7 |

From M1, FMUs made by any tool are to run if they follow FMI 3.0.2 and support Co-Simulation. This is planned, not yet checked; the [FAQ](docs/FAQ.md#can-it-run-fmus-made-by-other-tools-such-as-simulink) gives the conditions.

The protocol still has names from FMI 2; the [reference manual](docs/REFERENCE_MANUAL.md#known-issues) lists the known issues.

Proposed and not decided: a proxy FMU, as milestone M8 after M4, would let any FMI 3 importer run an FMU on another machine through `kirimasim-fmi serve`. It is built only if the owner decides E11 for it; the [proxy FMU plan](docs/notes/proxy-fmu.md) gives the research and the design.

![Proposed, not built. On the importer's machine, any FMI 3 importer, such as FMPy or fmusim, loads model-proxy.fmu and connects it with other FMUs as usual. The proxy holds the real FMU's modelDescription.xml, a forwarding binary for each platform, and the server's address and CA certificate, but no model and no token. Each FMI call crosses the network as one gRPC call over TLS, and the reply brings back the status, the values and the logged messages; a lost connection gives fmi3Error. On the server's machine, kirimasim-fmi serve model.fmu checks the token and the instantiationToken and starts one worker process per instance, which loads the real FMU through FMPy; its binary and resources stay there.](docs/diagrams/proxy-fmu.svg)

## Try it with the mock backend

Python 3.12 or later. Installing builds the gRPC code from `proto/`; protoc need not be installed.

```sh
git clone https://github.com/kurochan001/kirimasim-fmi.git
cd kirimasim-fmi
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
python -m kirimasim_fmi.mock --events      # listens on 127.0.0.1:50051
```

In another terminal, with the same environment:

```sh
python examples/parallel_rollback_simulation.py   # three FMUs, a rollback at each event
kirimasim-fmi-gui                                  # the GUI, against the same mock
pytest                                             # the tests start their own mocks
```

The [user manual](docs/USER_MANUAL.md) explains each step and the other examples.

## Security

The mock backend and the protocol have no authentication or TLS. The mock listens on `127.0.0.1` by default and warns when told to listen on any other address. Do not expose it to a network: whoever reaches the port can drive it. Its saved states are JSON, never pickle. See the [security policy](SECURITY.md).

## Documentation

[Open-source tools and approved uses](docs/OPEN_SOURCE_TOOLS.md)

- [User manual](docs/USER_MANUAL.md): installing, the mock, the examples, the GUI and the tests.
- [Reference manual](docs/REFERENCE_MANUAL.md): the Python API, the protocol, rollback, errors and known issues.
- [Glossary](docs/GLOSSARY.md) and [FAQ](docs/FAQ.md).
- [Plan](docs/notes/plan.md): milestones M0–M7, their completion criteria, risks and open decisions.
- [Diagrams](docs/diagrams/README.md): the figures of these documents.
- [Contributing](CONTRIBUTING.md), [security policy](SECURITY.md), [code of conduct](CODE_OF_CONDUCT.md), and the rules for coding agents in [CLAUDE.md](CLAUDE.md) and [AGENTS.md](AGENTS.md).

## Origin

kirimasim-fmi was newly created in December 2026.

## The kirimasim series

This repository is part of the kirimasim series. [kirimasim's README](https://github.com/kurochan001/kirimasim#related-repositories) shows how the repositories relate, and [Revisions run together](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.md) lists the revisions that have been run with each other.

| Repository | What it is |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | The SystemVerilog simulator |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | Conformance tests of IEEE 1800-2023 for simulators |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | Conformance tests of IEEE 1800.2-2020 (UVM) for simulators |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | Regression testing from a verification plan, with Excel reports |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | Speed comparisons of SystemVerilog simulators by one written method |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | The sister project: a SPICE circuit simulator |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | The VPI bridge for mixed-signal simulation with kirimaspice |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | An FMI 3 co-simulation master (this repository) |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | A handbook of LSI verification whose runnable examples also check kirimasim |
| [kurochan001/slang](https://github.com/kurochan001/slang) | The fork of slang that kirimasim builds its front end from |

## License

kirimasim-fmi is licensed under the Apache License 2.0 with LLVM Exceptions (`Apache-2.0 WITH LLVM-exception`), as kirimasim-ams is. See [LICENSE](LICENSE), and [LICENSE.md](LICENSE.md) for a reading copy. The optional GUI uses PySide6, which is licensed under the LGPL-3.0 (or the GPL); it is installed separately with the `gui` extra and is not part of this repository.
