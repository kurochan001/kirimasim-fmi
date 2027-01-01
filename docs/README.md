# kirimasim-fmi documentation guide

[Project README](../README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one. · [日本語](README.ja.md)

[Open-source tools and approved uses](OPEN_SOURCE_TOOLS.md)

Written on 2026-12-06 for milestone M0. Choose a document by what you want to do. Where a document and the program disagree, the program is what runs, and the disagreement is a defect in one of them.

| What you want to know | Read first | Then |
| --- | --- | --- |
| How do I install it and run a first example? | [User manual](USER_MANUAL.md) | [README](../README.md) |
| What do the classes and methods do? | [Reference manual](REFERENCE_MANUAL.md) | [Glossary](GLOSSARY.md) |
| How does a rollback work? | [Reference manual: rollback](REFERENCE_MANUAL.md#rollback) | [FAQ](FAQ.md#why-does-a-rollback-not-repeat-a-step-of-size-0) |
| What does the backend protocol look like? | [Reference manual: protocol](REFERENCE_MANUAL.md#protocol) | [Known issues](REFERENCE_MANUAL.md#known-issues) |
| Is it safe to run on a network? | [Security policy](../SECURITY.md) | [FAQ](FAQ.md#may-i-run-the-mock-backend-on-a-network) |
| What comes next? | [Plan](notes/plan.md) | |

## Using kirimasim-fmi

- [User manual](USER_MANUAL.md): installing, the mock backend, the examples, Python use, the GUI, the tests and troubleshooting.
- [Reference manual](REFERENCE_MANUAL.md): the package, `FmuInstance`, `MultiSimulation`, errors, rollback, the protocol, the mock, the GUI and known issues.
- [FAQ](FAQ.md) and [glossary](GLOSSARY.md): common questions and the terms the documents use.
- [Diagrams](diagrams/README.md): the figures of these documents, and how to keep them.

## Plans

The documents in [notes/](notes/) are plans, proposals and records.

- [Plan](notes/plan.md): the starting point, and milestones M0–M7, their completion criteria, risks and open decisions.
- [Proxy FMU plan](notes/proxy-fmu.md): a proposed M8, an FMU that other importers load to run an FMU through `serve`, with the related projects found.
- [Handoff of 2026-12-07](notes/claude-code-handoff-2026-12-07.md): what the review of the kirimasim series left here.

## Taking part

- [Contributing](../CONTRIBUTING.md): what the project accepts, the checks to run before reporting a change, generated code and commits.
- [Security policy](../SECURITY.md): reporting a vulnerability, and the risks of running a backend on a network.
- [Code of conduct](../CODE_OF_CONDUCT.md): the Contributor Covenant 2.1.
- [CLAUDE.md](../CLAUDE.md) and [AGENTS.md](../AGENTS.md): the rules for coding agents, which bind people as well.

## Related projects

- [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams): the bridge between kirimasim and kirimaspice, whose M14–M16 are to make the FMUs this master runs.
- [kirimasim](https://github.com/kurochan001/kirimasim) and [kirimaspice](https://github.com/kurochan001/kirimaspice): the SystemVerilog and SPICE simulators of the series.
