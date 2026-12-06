# Glossary

[日本語](GLOSSARY.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Terms used in kirimasim-fmi's [README](../README.md), [user manual](USER_MANUAL.md), [reference manual](REFERENCE_MANUAL.md) and other documents, and what they mean here. Written on 2026-12-06 for milestone M0. FMI terms follow FMI 3.0.2; section numbers are given where a term is defined there. For practical questions, see the [FAQ](FAQ.md).

- [FMI](#fmi) · [Stepping and events](#stepping-and-events) · [This project](#this-project) · [Related projects](#related-projects)

## FMI

| Term | Meaning |
| --- | --- |
| <a id="fmi"></a>FMI | Functional Mock-up Interface, a standard of the Modelica Association for exchanging simulation models as FMUs. This project targets FMI 3.0.2 |
| <a id="fmu"></a>FMU | Functional Mock-up Unit: a ZIP file with a model description (`modelDescription.xml`) and the model's native code, which implements the FMI C functions |
| <a id="co-simulation"></a>Co-Simulation | The FMI interface in which an FMU carries its own solver, and the importer only tells it how far to step. The only interface this project uses |
| <a id="importer"></a>Importer | The program that loads FMUs and calls their functions. kirimasim-fmi is an importer; kirimasim-ams M14–M16 make FMUs |
| <a id="master"></a>Master | An importer that steps several FMUs together and passes values between them. Here, also the Python classes that do it |
| <a id="instance"></a>Instance | One running copy of an FMU, made by instantiation. An FMU can have several |
| <a id="value-reference"></a>Value reference | The number that names a variable in the FMI calls, given in the model description |
| <a id="initialization-mode"></a>Initialization Mode | The state between instantiation and the first step, in which start values and parameters are set |
| <a id="event-mode"></a>Event Mode | The state in which an FMU handles an event: its discrete variables are updated until they settle. Not implemented yet (M3) |
| <a id="step-mode"></a>Step Mode | The state in which an FMU is stepped with `fmi3DoStep` |
| <a id="fmu-state"></a>FMU state | A copy of an instance's internal state, which can be restored later, and serialized to bytes. Only an FMU that declares `canGetAndSetFMUState` supports it |
| <a id="capability-flags"></a>Capability flags | Attributes of the model description that say what an FMU supports, such as `canGetAndSetFMUState` and `mightReturnEarlyFromDoStep` |

## Stepping and events

| Term | Meaning |
| --- | --- |
| <a id="communication-point"></a>Communication point | A time at which the master and the FMUs exchange values: tₙ, tₙ₊₁ and so on |
| <a id="communication-step"></a>Communication step | The interval from one communication point to the next; its size H is `communicationStepSize`, which FMI 3.0.2 requires to be greater than 0 |
| <a id="dostep"></a>DoStep | `fmi3DoStep`, the call that advances an instance from a communication point by one communication step. Here also the RPC and `FmuInstance.do_step` |
| <a id="early-return"></a>Early return | A `DoStep` that ends before the end of the step, at an event, when the master allowed it. FMI 3.0.2 section 4.2 |
| <a id="lastsuccessfultime"></a>`lastSuccessfulTime` | The time an instance reached in a `DoStep`; less than the end of the step after an early return, and possibly equal to the communication point |
| <a id="event"></a>Event | A time at which something changes discontinuously, such as a threshold crossing, which the FMU reports to the master |
| <a id="rollback"></a>Rollback | Restoring an instance to a saved FMU state, so that a step can be repeated |
| <a id="coordinated-rollback"></a>Coordinated rollback | Rolling back several instances so that they all stop at the earliest event of any of them. [Reference manual](REFERENCE_MANUAL.md#rollback) |
| <a id="zero-step"></a>Step of size 0 | A `DoStep` with `communicationStepSize` = 0, which FMI 3.0.2 forbids. A rollback to an event at the communication point would need one; the master makes no step instead |

## This project

| Term | Meaning |
| --- | --- |
| <a id="backend"></a>Backend | A server that runs FMU instances for the master and answers the [protocol](REFERENCE_MANUAL.md#protocol). At M0 the master can only drive backends |
| <a id="mock-backend"></a>Mock backend | `python -m kirimasim_fmi.mock`, a backend with a small built-in model, for development and tests |
| <a id="protocol"></a>Protocol | `fmi3_remote.proto`, the project's gRPC service, which mirrors the FMI functions |
| <a id="grpc"></a>gRPC and Protobuf | The RPC framework the protocol uses, and its message format |
| <a id="instance-id"></a>`instance_id` | The string a backend gives an instance, which every later request names |
| <a id="extra"></a>Extra | An optional part of the package that pip installs on request: `gui` and `test` |

## Related projects

| Term | Meaning |
| --- | --- |
| kirimasim | A SystemVerilog simulator ([repository](https://github.com/kurochan001/kirimasim)) |
| kirimaspice | A SPICE simulator ([repository](https://github.com/kurochan001/kirimaspice)) |
| kirimasim-ams | The bridge between kirimasim and kirimaspice; its M14–M16 are to make FMUs ([repository](https://github.com/kurochan001/kirimasim-ams)) |
| FMPy | A Python library for FMUs, which M1 is to use to load them ([repository](https://github.com/CATIA-Systems/FMPy)) |
| fmusim | The Modelica Association's command-line importer, an independent reference ([repository](https://github.com/modelica/fmusim)) |
| Reference FMUs | The Modelica Association's example FMUs, such as BouncingBall and Dahlquist ([repository](https://github.com/modelica/Reference-FMUs)) |
| SSP | System Structure and Parameterization, a standard for describing systems of FMUs; M7 is to read it |
