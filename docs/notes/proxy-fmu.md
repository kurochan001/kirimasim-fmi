# kirimasim-fmi proxy FMU plan

[日本語](proxy-fmu.ja.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

This proposal was written on 2026-12-06. Nothing in it is built or decided: it would follow M4 of the [plan](plan.md), and only if the owner decides E11 for it. What it says about other projects was read on 2026-12-06 at the commits under [Sources](#sources); none of their tools was run.

## Contents

- [Summary](#summary)
- [The idea](#the-idea)
- [What exists already](#what-exists-already)
- [What FMI 3.0.2 requires](#what-fmi-302-requires)
- [Design](#design)
- [Phases](#phases)
- [Testing and verification](#testing-and-verification)
- [Risks and open decisions](#risks-and-open-decisions)
- [Next steps](#next-steps)
- [Sources](#sources)

## Summary

A proxy FMU is a small FMU that any FMI 3 importer loads like any other. Its binary holds no model: it forwards each FMI call over gRPC to `kirimasim-fmi serve` of M4, which runs the real FMU in another process, possibly on another machine. kirimasim-fmi would then be both a master and a way for other masters to run an FMU elsewhere.

- Uses: run an FMU on a machine or platform the importer cannot run it on; hand out only the proxy and keep the model's binary on its owner's machine; spread heavy FMUs over machines; run several instances of an FMU that allows one instance per process.
- Five related projects were found. None can be taken in: the one that supports FMI 3 is under a license that includes the GPL-3.0, and the others support FMI 1.0 and 2.0 only. DCP is the standard protocol for distributed co-simulation, but only importers that implement it can use it.
- Proposal: milestone M8, after M4, in four phases: local forwarding, the network with TLS, Windows, and fewer round trips. The forwarding binary would be written in Rust and built for each platform; a command would make the proxy from an FMU.
- Done when FMPy and fmusim give identical results for the Reference FMUs through the proxy and directly, over TLS, and when a lost connection gives `fmi3Error` with a logged cause.

## The idea

![Proposed, not built. On the importer's machine, any FMI 3 importer, such as FMPy or fmusim, loads model-proxy.fmu and connects it with other FMUs as usual. The proxy holds the real FMU's modelDescription.xml, a forwarding binary for each platform, and the server's address and CA certificate, but no model and no token. Each FMI call crosses the network as one gRPC call over TLS, and the reply brings back the status, the values and the logged messages; a lost connection gives fmi3Error. On the server's machine, kirimasim-fmi serve model.fmu checks the token and the instantiationToken and starts one worker process per instance, which loads the real FMU through FMPy; its binary and resources stay there.](../diagrams/proxy-fmu.svg)

| Machine | What runs there | What it holds |
| --- | --- | --- |
| The importer's | Any FMI 3 importer, such as FMPy or fmusim, with `model-proxy.fmu` | The real FMU's `modelDescription.xml`, the forwarding binary for each platform, the server's address and CA certificate |
| The server's | `kirimasim-fmi serve model.fmu`, with one worker process per instance | The real FMU, its binary and its resources, and the check of the token |

The importer connects the proxy's variables with other FMUs as it would connect the real FMU's; kirimasim-fmi takes no part in those connections. What the proxy adds is where the FMU runs.

## What exists already

| Project | What it does | FMI | Transport | License | State on 2026-12-06 |
| --- | --- | --- | --- | --- | --- |
| FMU-proxy (NTNU-IHB) | Wraps a Co-Simulation FMU into a new FMU that calls a server; needs a Java runtime | 1.0, 2.0 | Thrift, gRPC, JSON-RPC | MIT | Archived; last commit 2021-08-09 |
| proxy-fmu (Open Simulation Platform) | A C++ library that an importer links, such as libcosim. It starts a process for each instance, locally or on a remote machine that runs `proxyfmu-booter` | 1.x, 2.x Co-Simulation | Thrift | MIT | Active |
| FMPy remoting (`fmpy add-remoting`) | Adds binaries so that an FMU runs in a separate process: win32 on win64, linux64 on win64 through WSL, win64 on linux64 through Wine | 2.0 (the client has FMI 2 functions only) | Shared memory, TCP | BSD-2-Clause | Active |
| FMU Manipulation Toolbox remoting (Renault) | Runs an FMU's binary in a dedicated process, for another bitness or operating system | 2.0 Co-Simulation only, without strings, by its remoting guide; its client has no FMI 3 functions, although its README says that all features support FMI 3.0 | Not confirmed | BSD-2-Clause | Active; V2.0 on 2026-10-22 |
| UniFMU (INTO-CPS Association) | FMUs written in Python, C# or Java. A distributed mode runs the model in a private process on another computer, which connects to the proxy FMU; a black-box mode wraps an existing FMU with FMPy | 2, 3 Co-Simulation | ZeroMQ, Protocol Buffers | INTO-CPS Association Public License 1.0, whose modes include the GPL-3.0 | Active; v1.1.0 on 2026-11-06 |
| DCP (Modelica Association) | A standard protocol, independent of platform and medium, for integrating models and real-time systems into simulations | Its own protocol, not FMI | UDP/IPv4, TCP/IPv4 by its list of tools | Standard; its library DCPLib is BSD-3-Clause | Version 1.0 of 2019; its list names five tools, three of them commercial |

Whether UniFMU's black-box mode accepts FMI 3 FMUs was not confirmed: its README shows it with FMI 2. A 2025 paper on distributed co-simulation on UniFMU (arXiv 2510.20403) adds security and protection of intellectual property; its abstract says that the client initiates the connection and that models and binaries stay on trusted platforms. Only the abstract was read.

What this means for kirimasim-fmi:

- No code, tests or protocol files of these projects are taken in. UniFMU's license includes the GPL-3.0, which the project does not take in, and the MIT and BSD projects target FMI 1.0 and 2.0. Their designs are used as ideas only.
- A proxy made from an FMU, as FMU-proxy and UniFMU do, works with any importer; a library linked into the importer, as proxy-fmu is, works only with that importer. This plan makes a proxy FMU.
- A process for each instance, as proxy-fmu does, also lets an FMU that allows one instance per process run several times, and keeps the calls of each instance in one thread.
- Which side opens the connection decides which machine must accept connections from the network. It is decision E14.
- DCP would reach only importers that implement it; a proxy FMU needs nothing from the importer but FMI 3. A DCP slave in `serve` is left out of M8.

## What FMI 3.0.2 requires

The sections below are those of FMI 3.0.2; the summaries are this plan's.

- §2.2.1: the functions of one instance need not be thread-safe. The proxy keeps a lock per instance, and the server runs each instance's calls in order.
- §2.2.4: `fmi3Error` means that the call failed and that the instance may go on only after a restored state or `fmi3Reset`; other instances are not affected. `fmi3Fatal` means that every instance of the model is corrupted. A lost connection or a timeout is therefore `fmi3Error` for the instances on that connection, and later calls give `fmi3Error` until `fmi3FreeInstance`. The proxy returns `fmi3Fatal` only when the server reports it.
- §2.5.1.4: binaries go in folders named by platform tuples, such as `x86_64-linux`, `aarch64-darwin` and `x86_64-windows`. The proxy needs its own binary for each platform of the importers; the platforms of the real FMU matter only on the server.
- §2.5.3 and the attribute `needsExecutionTool`: an FMU that depends on an external tool sets it to true and documents the dependency. The proxy sets it, and its documentation names the server it needs.
- The importer passes the `instantiationToken` of `modelDescription.xml` to the instantiation function. The proxy keeps the real FMU's token, and the server checks it before passing it on.
- `resourcePath` points to the proxy's own resources, which hold the server's address and CA certificate; the real FMU's resources stay on the server.
- Capability flags: `canGetAndSetFMUState`, `canSerializeFMUState` and `mightReturnEarlyFromDoStep` are copied from the real FMU. `canBeInstantiatedOnlyOncePerProcess` is false, because each instance has its own worker. `providesIntermediateUpdate` is false at first, because the intermediate update callback would have to cross the network during `fmi3DoStep`.
- The importer's `logMessage` callback receives the messages that the real FMU logs on the server.

## Design

Four parts:

1. The forwarding binary: a shared library that exports the FMI 3 functions of Co-Simulation and the common functions, built for each platform tuple. Proposed in Rust, with a gRPC client and TLS linked in statically, so that the importer's machine needs no installed library and no Python. Building gRPC in C++ for three platforms is the alternative; how much work either is was not measured (E12).
2. A command, `kirimasim-fmi proxy model.fmu --server ADDRESS`, that writes `model-proxy.fmu`. It copies the real `modelDescription.xml` and changes only the flags above, adds the binaries, the server's address and CA certificate in `resources/`, and documentation. It refuses FMUs that use what M8 leaves out: Model Exchange only, Scheduled Execution, clocks and arrays.
3. The server: M4's `serve`, extended with a session per instance, a worker process per session, the check of the token and of the `instantiationToken`, the forwarding of logged messages, and the end of the session when the connection is lost.
4. The protocol: M4's protocol in FMI 3.0.2 terms, the same for the master and for the proxy, with one combined call added in phase 4.

| The importer calls | The proxy does |
| --- | --- |
| `fmi3InstantiateCoSimulation` | Opens a TLS connection and sends the token and the `instantiationToken`; the server starts a worker. On failure it logs the cause and returns NULL |
| `fmi3Get{Type}`, `fmi3Set{Type}`, `fmi3DoStep` and the changes of mode | One call each, in the order received (phases 1–3) |
| `fmi3GetFMUState`, `fmi3SetFMUState`, `fmi3FreeFMUState` | Gives a handle that names a state kept by the worker |
| `fmi3SerializeFMUState`, `fmi3DeserializeFMUState` | Moves the bytes unchanged |
| `fmi3FreeInstance` | Ends the session; the worker exits |
| (lost connection or timeout) | Logs the cause and returns `fmi3Error`, then `fmi3Error` until `fmi3FreeInstance` |

Each forwarded call waits for at least one network round trip, so an FMU with many variables and small steps is slow through the proxy. How slow was not measured. Phase 4 adds two options, both off by default: the reply to `fmi3DoStep` carries the values of the variables named in the proxy's configuration, which the proxy then returns to `fmi3Get{Type}` until the next set or step; and sets wait for the next step and travel with it. The second moves an error of a set to the following call, which FMI 3.0.2 does not foresee, so it is logged when used.

Security follows M4: off the loopback, TLS and a token are required; the token is not stored in the proxy FMU but read from an environment variable or a file that the proxy's configuration names (E15); the server runs only the FMU it was started with, and a proxy cannot name another file. State bytes reach the real FMU's deserializer, so only authenticated clients may send them. The binary and resources of the real FMU stay on the server, but the proxy carries its `modelDescription.xml`, with the names, types and units of its variables; owners who give out a proxy give out that file.

## Phases

| Phase | Content | Done when |
| --- | --- | --- |
| 1. Local | The binary for `x86_64-linux` and `aarch64-darwin`, one call per FMI call, `serve` on a Unix domain socket or `127.0.0.1`, the `proxy` command | FMPy and fmusim give identical results through the proxy and directly for BouncingBall, Dahlquist, Feedthrough, Resource, Stair, StateSpace and VanDerPol |
| 2. Network | TLS and a token, timeouts, the handling of a lost connection | The phase 1 cases pass over TLS between two processes, and a stopped worker, a lost connection, a wrong token and a wrong `instantiationToken` each give `fmi3Error` with a logged cause |
| 3. Windows | The binary for `x86_64-windows`, if E10 brings Windows into CI | The phase 1 cases pass on Windows |
| 4. Fewer round trips | The two options above, and measurements | Results are identical with and without them, and the time per step on the loopback is recorded with its environment |

## Testing and verification

- The oracle is the same FMU run directly in the same importer on the same platform. The same binary computes from the same inputs, so the results must be identical, not only close; any difference is a bug of the proxy.
- The importers are FMPy and fmusim of the Reference FMUs. Commercial importers are not run, as in the rest of the series.
- CI runs the proxy and the server on one runner, over the loopback with TLS and a CA made for the test, on Linux and macOS.
- Faults are made on purpose: a worker stopped during a step, a dropped connection, a wrong token, a wrong `instantiationToken` and an expired certificate.
- Times over a real network are written down only when measured, with the machines, the network and the versions.

## Risks and open decisions

| Risk | Effect | Response |
| --- | --- | --- |
| Round trips make small steps slow | The proxy is unusable for some FMUs | Phase 4; measure and document the cost per call |
| Native code for three platforms | A new toolchain and a larger build matrix | One Rust crate, built and tested in CI on each platform |
| macOS may refuse an unsigned library inside a downloaded FMU | The proxy does not load on macOS | Not confirmed; check in phase 1 and document the step that allows it |
| An importer calls one instance from several threads | Calls overlap | A lock per instance in the proxy |
| A token or certificate given out with the FMU | Others can reach the server | The token stays outside the FMU (E15) |
| Importers adopt DCP | A second way to do the same | Reconsider a DCP slave in `serve` |

| # | Decision | Options | Recommendation |
| --- | --- | --- | --- |
| E11 | Make a proxy FMU | M8 after M4; leave it out | M8 after M4 |
| E12 | Language of the forwarding binary | Rust; C++ with gRPC; C with its own framing over TLS | Rust: memory safe, and one static library for each platform. Check the licenses of the crates when chosen |
| E13 | Protocol | M4's gRPC protocol; DCP; ZeroMQ | M4's gRPC protocol, one for the master and the proxy |
| E14 | Which side opens the connection | The proxy connects to the server; the server connects out to the proxy or to a relay | The proxy connects first; add the other only if a case needs it |
| E15 | Where the token is kept | An environment variable or a file named in the configuration; inside the FMU | Outside the FMU |
| E16 | A whole TOML system as one FMU | After M8; never | Not in M8. A master inside an FMU nests events and rollback; reconsider after M8 |

Out of scope for M8: Model Exchange, Scheduled Execution, clocks, arrays, the intermediate update callback over the network, FMI 2 FMUs, and a DCP slave.

## Next steps

- [ ] The owner decides E11–E16
- [ ] Check that FMPy and fmusim load an FMU with `needsExecutionTool = true`
- [ ] Measure the time of one gRPC call over the loopback on the CI runners, the least cost of a forwarded call
- [ ] Check whether macOS refuses an unsigned library inside a downloaded FMU, and what allows it

## Sources

Read on 2026-12-06, at the commit or version in parentheses.

- [FMI 3.0.2](https://fmi-standard.org/docs/3.0.2/): §2.2.1, §2.2.4, §2.5.1.4, §2.5.3 and the capability flags. Its headers ([fmi-standard](https://github.com/modelica/fmi-standard), v3.0.2) are under the BSD-2-Clause license
- [FMU-proxy](https://github.com/NTNU-IHB/FMU-proxy) (`152bd5d`, archived): README
- [proxy-fmu](https://github.com/open-simulation-platform/proxy-fmu) (`b3dabfc`): README and `conanfile.py`
- [FMPy](https://github.com/CATIA-Systems/FMPy) (`e42e288`): `add_remoting` in `src/fmpy/util.py`, and `native/remoting`
- [FMU Manipulation Toolbox](https://github.com/grouperenault/fmu_manipulation_toolbox) (`ef7ad95`): README, `docs/user-guide/fmutool/remoting.md` and `remoting/client.c`
- [UniFMU](https://github.com/INTO-CPS-Association/unifmu) (`32ac76a`): README and `LICENSE.txt`
- [arXiv 2510.20403](https://arxiv.org/abs/2510.20403), FMI-Based Distributed Co-Simulation with Enhanced Security and Intellectual Property Safeguards (2025): abstract only
- [DCP](https://dcp-standard.org/): the home page and the [list of tools](https://dcp-standard.org/tools/)
- [Reference FMUs](https://github.com/modelica/Reference-FMUs) (`e101bb5`): the list of models
