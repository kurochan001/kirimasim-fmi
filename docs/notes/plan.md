# kirimasim-fmi plan

[日本語](plan.ja.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

This plan was written on 2026-12-06, with kirimasim-ams `bb9722b`. It describes how kirimasim-fmi starts as a public member of the kirimasim series, and what it does after that. Milestones are numbered M0–M7 in this repository. Milestones of kirimasim-ams are always written with its name, such as kirimasim-ams M14.

## Contents

- [Summary](#summary)
- [Starting point](#starting-point)
- [Direction](#direction)
- [Roadmap](#roadmap)
- [Milestones in detail](#milestones-in-detail)
- [Testing and verification](#testing-and-verification)
- [Risks and open decisions](#risks-and-open-decisions)
- [Next steps](#next-steps)
- [Sources](#sources)

## Summary

kirimasim-fmi is a co-simulation master in Python. It loads FMI 3 Co-Simulation FMUs, connects their variables as a TOML file describes, and runs them together. It is the importer side of the series: kirimasim-ams M14–M16 package analog blocks, digital designs and mixed-signal blocks as FMUs, and kirimasim-fmi runs such FMUs together with FMUs from other tools, such as a plant model of a motor or a power supply.

- M0 creates the public repository with a fresh history, fixes the security and license problems of the starting code, and adds tests and CI.
- M1–M3 build the master itself: loading FMUs through FMPy, connections, and event handling with early return, Event Mode and coordinated rollback.
- M4 keeps the gRPC protocol of M0, renamed to FMI 3.0.2 terms, as the way to run an FMU in another process or on another machine. Parallel steps go through it.
- M5 runs the FMUs of kirimasim-ams M14–M16 and compares an analog FMU and a digital FMU coupled by this master with the same design in one mixed-signal FMU.
- M6 brings the GUI and waveform output; M7 reads SSP files.
- Every feature is done when it agrees with an analytic solution or an independent importer. Results that depend on an importer whose FMI 3 support is experimental are recorded but do not decide pass or fail, as in kirimasim-ams (its E18).

## Starting point

The code kirimasim-fmi starts from has about 3,100 lines of Python: the master (797 lines), a mock backend (538), four examples (957) and a PyQt5 GUI (794). It talks to backends over its own gRPC protocol, `fmi3_remote.proto`, which mirrors FMI functions.

On 2026-12-06 the mock backend (with `--events`) and the four examples were run on Ubuntu 24.04.5 LTS x86-64 with Python 3.13.18, grpcio 1.86.0 and protobuf 7.36.2. All four examples exited with status 0.

What it lacks or gets wrong:

| # | Finding | Where |
|---|---|---|
| 1 | It does not load FMUs. There is no reading of `modelDescription.xml` and no loading of FMU binaries; only gRPC backends can be run | `fmu_instance.py` |
| 2 | The protocol mixes in FMI 2: `SetupExperiment` is an FMI 2 function (FMI 3 passes the experiment to `fmi3EnterInitializationMode`), variables are `Real`, and `DoStep` returns `event_encountered` where FMI 3.0.2 has `eventHandlingNeeded`. It has two flags, `no_set_fmu_state_prior_to_current_point` and `no_set_fmu_state_prior_to_step`, where `fmi3DoStep` has one. There are no calls for Event Mode | `fmi3_remote.proto` |
| 3 | `MultiSimulation` steps several FMUs but passes no values between them. There are no connections | `multi_simulation.py` |
| 4 | `do_step_with_rollback` calls `DoStep` with the adjusted step `H' = t* − tₙ` even when it is 0. FMI 3.0.2 requires `communicationStepSize > 0.0`, and `lastSuccessfulTime` may equal the communication point | `multi_simulation.py` |
| 5 | Rollback restores every FMU, including those that returned early and are already at `t*`. Steps run in threads. FMI 3.0.2 does not require the functions of one instance to be thread-safe, and says that functions of different instances can be called in parallel provided they are called in different processes | `multi_simulation.py` |
| 6 | The mock backend restores state with `pickle.loads` on the bytes received by `SetState`, and listens on all interfaces (`[::]`) without TLS. Anyone who can reach the port can run code on the machine | the mock backend |
| 7 | The GUI uses PyQt5, which is licensed under GPL-3.0 or a commercial license | the GUI |
| 8 | There is no license, no automated test and no CI | repository |

## Direction

kirimasim-fmi is the importer; kirimasim-ams M14–M16 make the FMUs. The two meet only at FMI 3.0.2, so either side can be checked with independent tools: the FMUs with FMPy and fmusim, and this master with the Reference FMUs.

The master supports two ways of handling events, chosen per run from the FMUs' capability flags:

- Exact mode, when every FMU that might return early (`mightReturnEarlyFromDoStep`) declares `canGetAndSetFMUState`. The master saves their states and steps them. If any returns early, the earliest `lastSuccessfulTime` becomes `t*`. Those that went past `t*` are restored and stepped to `t*`; those already at `t*` are not touched; no step of size 0 is made. FMUs that never return early are stepped once `t*` is known, so they need no state saving. Then Event Mode is entered if any FMU asked for it.
- Ordered mode, otherwise. The FMUs that might return early are stepped one after another, each to the time the previous one reached, and the rest to the time the last one reached. With only one such FMU this is exact. With more, an FMU that has already passed a later FMU's event cannot go back, so it sees that event late. The master logs every such delay and its length, which is at most one communication step. The FMUs of kirimasim-ams M14–M16 declare `canGetAndSetFMUState="false"` until a kirimaspice state API and kirimasim's P11 exist, so they run in this mode.

What kirimasim-fmi adds over running FMUs in FMPy or fmusim, which run one FMU at a time: several FMUs with connections, event handling across them, process isolation and remote FMUs, and a GUI.

## Roadmap

| Milestone | Title | Contents | Depends on | Size |
|---|---|---|---|---|
| M0 | New repository | Fresh public repository, cleanup, Apache-2.0 WITH LLVM-exception, security and license fixes, tests and CI on the mock backend | — | M |
| M1 | Loading FMUs | Backend interface; local FMUs through FMPy; capability checks; single-FMU runs that match FMPy and fmusim. Release 0.1.0 | M0 | M |
| M2 | Connections | TOML system description, connections with type and causality checks, Jacobi and Gauss–Seidel stepping, CSV results | M1 | M |
| M3 | Events | Early return, Event Mode, exact mode with coordinated rollback, ordered mode with logged delays | M2 | L |
| M4 | Processes and remote FMUs | gRPC protocol in FMI 3.0.2 terms, `serve` command, parallel steps in separate processes, TLS and tokens | M3 | L |
| M5 | kirimasim-ams FMUs | Run the FMUs of kirimasim-ams M14–M16; M14 and M15 coupled here against M16; a PLL example | M3, kirimasim-ams M14–M16 | M |
| M6 | GUI and waveforms | GUI on PySide6 that runs a TOML system; VCD output for Surfer | M2 | M |
| M7 | SSP | Read the system from an SSP 2.0.1 file | M2 | M |

![M0, done, leads to M1, loading FMUs, then M2, connections, M3, events, and M4, processes and remote FMUs. M6, GUI and waveforms, and M7, SSP, each need M2. M5, the FMUs of kirimasim-ams, needs M3 and kirimasim-ams M14–M16.](../diagrams/roadmap.svg)

## Milestones in detail

### M0: New repository

1. Create `kurochan001/kirimasim-fmi` as a private repository with a fresh history. Make it public only after the owner reviews M0.
2. Take in only the starting code that is kept or rewritten, and none of its documents. A CI check fails if the names of two earlier simulators appear.
3. Lay out the package: `pyproject.toml`, `src/kirimasim_fmi/`, `tests/`, the protocol under `proto/`. Python 3.10 or later, the minimum of FMPy 0.3.32. Generated gRPC code is built, not committed.
4. Security: the mock backend stores state as JSON, never with pickle, and listens on `127.0.0.1` unless told otherwise. Listening elsewhere prints a warning. `SECURITY.md` describes the risk.
5. License: Apache-2.0 WITH LLVM-exception, the license of kirimasim-ams, with `LICENSE`, `LICENSE.md` and `LICENSE.ja.md` and an SPDX line at the top of each source file, as there. Port the GUI from PyQt5 to PySide6 (LGPL-3.0), and make it an optional extra, `kirimasim-fmi[gui]`.
6. Fix finding 4: no step of size 0. The rollback of finding 5 is reworked in M3.
7. Turn the four examples into pytest tests against the mock backend, and run them in CI on the same platforms as kirimasim-ams (Ubuntu 24.04 x86-64 and macOS arm64), on the oldest and newest Python versions supported.
8. Documents in English and Japanese, as in kirimasim-ams: README, AGENTS, CLAUDE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, and in `docs/`, GLOSSARY, FAQ, USER_MANUAL and REFERENCE_MANUAL. This plan goes to `docs/notes/plan.md` and `docs/notes/plan.ja.md`.

Done when CI passes on both platforms, the name check finds nothing, and the owner has reviewed the repository before making it public.

### M1: Loading FMUs

1. A backend interface for one FMU instance, with FMI 3.0.2 names: instantiate, enter and exit Initialization Mode (with tolerance, start and stop time), get and set variables by type, `doStep`, get, set, serialize and deserialize state, enter Event Mode, update discrete states, enter Step Mode, terminate, reset and free.
2. A local backend on FMPy's `FMU3Slave`. Read `modelDescription.xml` and refuse what the run cannot do, for example rollback with an FMU that lacks `canGetAndSetFMUState`.
3. Variable types: Float64, Int32 and Boolean first, as at M0; Float32, the other integer types, String and Binary after them.
4. A command, `kirimasim-fmi run`, that runs one FMU and writes CSV.

Done when the Reference FMUs give the same results here as in FMPy and fmusim, and Dahlquist agrees with its analytic solution.

### M2: Connections

1. A TOML system description: FMUs with instance names, start values and parameters; connections from outputs to inputs by variable name; communication step, start and stop time; variables to record.
2. Checks at load time: each input has at most one source, types match, causalities fit (output or parameter to input).
3. Stepping: Jacobi (all FMUs step from the same values) by default, Gauss–Seidel (in a given order) as an option.
4. Results as CSV, one column per recorded variable.

Done when chains of Feedthrough and Dahlquist FMUs agree with analytic solutions, and with FMPy's Container FMU at fixed steps if it runs FMI 3 components (checked first; see E8).

### M3: Events

1. Instantiate with `earlyReturnAllowed` and `eventModeUsed` set from the FMUs' flags and the TOML file.
2. Exact mode and ordered mode, as in [Direction](#direction). `noSetFMUStatePriorToCurrentPoint` is passed truthfully, so that FMUs can drop old states.
3. Event Mode: after `eventHandlingNeeded`, enter Event Mode in every FMU, repeat `fmi3UpdateDiscreteStates` and the exchange of connected values until no FMU asks for another iteration, then enter Step Mode.
4. A run log that lists each early return, each rollback, and each delay of ordered mode with its length.

Done when BouncingBall's impact times agree with the analytic times in both modes, and when, for two BouncingBall FMUs with different heights coupled through Feedthrough, ordered mode's logged delays account for every difference from exact mode.

### M4: Processes and remote FMUs

1. Rework `fmi3_remote.proto` to FMI 3.0.2: remove `SetupExperiment`; give `EnterInitializationMode` its tolerance, start and stop time; one `noSetFMUStatePriorToCurrentPoint`; `eventHandlingNeeded`; calls by type (`GetFloat64` and so on); Event Mode calls. State goes over the wire as the opaque bytes of `fmi3SerializeFMUState`.
2. `kirimasim-fmi serve model.fmu` runs one FMU through the local backend in its own process and serves it over gRPC. The master uses it through a remote backend with the same interface as the local one.
3. Parallel steps run only in separate processes, through `serve` workers on the same machine. FMUs in the master's own process are stepped one at a time.
4. Security: `serve` listens on a Unix domain socket or `127.0.0.1` by default. Listening on a network needs TLS and a token. State bytes are passed to `fmi3DeserializeFMUState` unchanged and never interpreted in Python, but an FMU's deserializer is C code, so only authenticated clients may send them.
5. The mock backend stays as a test server.

Done when the M3 cases give identical results with local FMUs, with `serve` workers stepping in parallel, and with a remote `serve` over TLS, and when CI runs the parallel case.

### M5: kirimasim-ams FMUs

1. Run the analog, digital and mixed-signal FMUs of kirimasim-ams M14–M16, in ordered mode because they declare `canGetAndSetFMUState="false"`.
2. Couple an analog FMU (kirimasim-ams M14) and a digital FMU (kirimasim-ams M15) here, and run the same design as one mixed-signal FMU (kirimasim-ams M16). Every difference must be explained by a delay in the run log; the tolerance is decided in E9.
3. A PLL example, a digital phase detector and divider in kirimasim with a VCO and loop filter in kirimaspice, written anew for the public simulators.
4. When kirimasim-ams FMUs declare `canGetAndSetFMUState="true"`, rerun the cases in exact mode.

Done when the cases run in CI with the FMUs built from pinned commits of kirimasim-ams, kirimaspice and kirimasim.

### M6: GUI and waveforms

1. The GUI opens a TOML system, runs it, and plots chosen variables while it runs.
2. Output VCD, including real variables, so that results open in Surfer, the viewer that kirimasim's P13 connects to. FST comes later if needed (E7).

Done when the GUI runs the M3 cases and the VCD of a case opens in Surfer with the same values as the CSV.

### M7: SSP

1. Read the system structure from an SSP 2.0.1 file (`SystemStructure.ssd`), as an alternative to the TOML file.
2. Write the TOML equivalent of an SSP file, so that the two stay comparable.

Done when an SSP file and its TOML equivalent give identical results. OMSimulator runs the same SSP file and its results are recorded.

## Testing and verification

| Check | Oracle | From |
|---|---|---|
| Single FMU | Analytic solution (Dahlquist, BouncingBall); FMPy 0.3.32 and fmusim 0.17.0 on the Reference FMUs 0.0.42 | M1 |
| Connections at fixed steps | Analytic solution; FMPy's Container FMU if it runs FMI 3 components (E8) | M2 |
| Events and rollback | Analytic impact times; exact mode against itself with steps halved; ordered mode against exact mode, differences explained by logged delays | M3 |
| Transport | Identical results for local, `serve` and remote TLS | M4 |
| kirimasim-ams FMUs | M14 + M15 coupled here against M16, differences explained by logged delays | M5 |
| Third importer | OMSimulator, results recorded only, because OpenModelica lists FMI 3.0.2 as experimental (as kirimasim-ams E18) | M3 |
| Repository hygiene | No names of the two earlier simulators; no personal e-mail address in commits | M0 |

CI runs the M0 tests on every push, and the Reference FMU cases from M1. Cases with kirimasim-ams FMUs run nightly, because they build three repositories.

## Risks and open decisions

| Risk | Effect | Response |
|---|---|---|
| kirimasim-ams FMUs cannot roll back | M5 runs in ordered mode only, with delays | Log every delay; rerun in exact mode when the FMUs gain state saving |
| FMPy changes its FMI 3 API | M1 breaks | Pin FMPy; the backend interface keeps FMPy behind one module |
| Parallel threads on one process | Undefined behavior by FMI 3.0.2 | Parallel steps only in separate processes (M4) |
| An FMU's state deserializer is attacked | Code execution in `serve` | Local sockets by default; TLS and tokens on networks (M4) |

| # | Decision | Options | Recommendation |
|---|---|---|---|
| E1 | Name | kirimasim-fmi, kirimasim-cosim | kirimasim-fmi, after kirimasim-tests, kirimasim-regress and kirimasim-ams |
| E2 | History | A fresh history; an earlier history carried over | A fresh history, so that nothing private is published |
| E3 | Loading FMUs | FMPy (BSD-2-Clause); own ctypes binding | FMPy, behind the backend interface |
| E4 | GUI toolkit | PySide6 (LGPL-3.0); drop the GUI; web UI | PySide6, as an optional extra |
| E5 | FMUs without state saving | Ordered mode with logged delays; refuse to run | Ordered mode with logged delays |
| E6 | System description | TOML; SSP; both | TOML first (as kirimasim-ams), SSP in M7 |
| E7 | Waveform format | CSV and VCD; FST | CSV and VCD; FST when needed |
| E8 | Independent multi-FMU oracle | FMPy's Container FMU; OMSimulator recorded only | Both, after checking that the Container FMU runs FMI 3 components |
| E9 | Tolerance of M14 + M15 against M16 | Fixed; per case | Per case, from the logged delays |
| E10 | Windows in CI | Add from M1; leave out | Add from M1. FMPy and the Reference FMUs support it |
| E11 | A proxy FMU, so that other importers can run an FMU through `serve` | M8 after M4; leave it out | M8 after M4, as the [proxy FMU plan](proxy-fmu.md) proposes with E12–E16 |

Out of scope: Model Exchange, Scheduled Execution, clocks, arrays, FMI 2, and FMI layered standards. A proxy FMU, which would let other importers use remote FMUs, is proposed as M8 in the [proxy FMU plan](proxy-fmu.md); it joins the roadmap only if the owner decides E11 for it.

## Next steps

- [ ] The owner decides E1–E11 (recommendations above)
- [x] Carry out M0 (2026-12-06)
- [x] The owner reviews the new repository and makes it public (2026-12-06)
- [ ] Check whether FMPy's Container FMU runs FMI 3 components (E8)
- [ ] After the repository is public, ask whether kirimasim-ams's extension plan should link to this plan

## Sources

The repository below was read on 2026-12-06 at the commit in parentheses.

- [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) (`bb9722b`): [extension plan](https://github.com/kurochan001/kirimasim-ams/blob/main/docs/notes/extension-plan.md), M14–M16 and E18, including the capability flags of its FMUs
- FMI: the [FMI 3.0.2 specification](https://fmi-standard.org/docs/3.0.2/) and [its sources](https://github.com/modelica/fmi-standard) (`v3.0.2`): section 2.2 (thread safety), section 4.2 (`fmi3DoStep`, early return, `lastSuccessfulTime`), `headers/fmi3FunctionTypes.h` and `schema/fmi3InterfaceType.xsd`
- [FMPy](https://github.com/CATIA-Systems/FMPy) (`v0.3.32`, BSD-2-Clause): `fmi3.py` (`FMU3Slave`), `container_fmu`, and `ssp/simulation.py`, which runs FMI 1 and 2 FMUs only; Python 3.10 or later
- [Reference FMUs](https://github.com/modelica/Reference-FMUs) (`v0.0.42`, BSD-2-Clause): the FMI 3 model descriptions of BouncingBall, Dahlquist, Feedthrough and Stair, and `examples/cs_early_return.c`
- [fmusim](https://github.com/modelica/fmusim) (`v0.17.0`)
- [SSP 2.0.1](https://ssp-standard.org/docs/main/) (2026-05-05)
