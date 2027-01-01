# Contributing to kirimasim-fmi

[日本語](CONTRIBUTING.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Thank you for your interest. kirimasim-fmi is an FMI 3 co-simulation master in Python, in early development. The [README](README.md) gives the status, and the [plan](docs/notes/plan.md) what comes next.

## What we accept for now

For now, kirimasim-fmi accepts **issues only**, through its three forms. Pull requests are not accepted; collaborators push to `main`. When the project starts accepting more, this file and the README will say so.

- **Bug reports**: the commands or the Python code, as small as you can make them, the backend and its options, the commit of kirimasim-fmi, the versions of Python, grpcio and protobuf, what you expected and why, and the log.
- **Feature requests**: a feature of the master, with its milestone in the plan if it has one.
- **Plan proposals**: changes to a milestone or a decision of the [plan](docs/notes/plan.md).

Report a vulnerability as the [security policy](SECURITY.md) says, not in an issue. A problem of an FMU made by kirimasim-ams, which also occurs in FMPy or fmusim, goes to [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams).

Do not include the output, logs or results of commercial simulators or co-simulation tools, including anonymized excerpts or summaries ([FAQ](docs/FAQ.md#may-i-include-the-output-of-commercial-tools-in-an-issue)). Do not paste text or figures from standards, papers, manuals or code written by others, or confidential information from your employer. Cite section numbers, describe things in your own words, and use FMUs you made yourself or the Reference FMUs.

## Use of AI tools

AI tools are welcome. A commit that an AI tool helped with says so in an `Assisted-by: <tool>:<model and version>` trailer, as in kirimasim: for example `Assisted-by: Claude Code:Claude Opus 5.5`. Do not use `Co-Authored-By` for AI tools. You remain responsible for every line you submit: review it, test it, and be ready to explain it.

## Building and testing

Install as the [user manual](docs/USER_MANUAL.md#install) says. Before you report a change, run the tests, the lint and the two checks, and give their results:

```sh
pytest
ruff check .
python3 tools/check_docs.py
python3 tools/check_hygiene.py
```

CI installs ruff from `tools/ruff-requirements.txt`, which pins its version and hashes.

## Generated code

The Python code for the gRPC protocol is generated from `proto/kirimasim_fmi/proto/fmi3_remote.proto` when the package is built, by `setup.py`, and is not committed. The build requires `grpcio-tools` at a pinned version, so pip installs it into the isolated build environment: a user installing the package, from a wheel, an sdist or a checkout, never runs protoc. This was chosen over the alternatives for these reasons:

- Committing the generated files would let them drift from the `.proto` file, and would tie every checkout to the grpcio-tools version that last generated them.
- Asking users or contributors to run protoc themselves fails silently when it is forgotten.
- Generating at import time would need grpcio-tools, a large package, at run time.

The `.proto` file sits in `proto/kirimasim_fmi/proto/`, and is compiled with `-Iproto`, so that the generated modules import each other as `kirimasim_fmi.proto` and live inside the package. After changing the `.proto` file, run `pip install -e .` again. The runtime lower bounds of grpcio and protobuf in `pyproject.toml` follow the pinned grpcio-tools, because the generated code refuses older versions; move them together.

## Code

- Each file of the project's own code carries the SPDX line `Apache-2.0 WITH LLVM-exception`, after the copyright line `Copyright (c) 2026 The kirimasim-fmi Authors`. Code adapted from kirimasim-ams keeps its copyright line too.
- Python 3.12 is the oldest supported version: do not use newer syntax. `ruff check .` must pass, with the rules set in `pyproject.toml`.
- Public names of the package are exported from `src/kirimasim_fmi/__init__.py`, with docstrings.
- No code under the GPL or LGPL is taken in. PySide6 is only an optional dependency.
- Follow [CLAUDE.md](CLAUDE.md), which binds people as well as agents.

## Documents

- The English documents are canonical. Each has a Japanese translation, `<name>.ja.md`, with the same structure and the same number of lines.
- `python3 tools/check_docs.py` checks the line counts, the links and the anchors, and CI runs it.
- Measurements state the environment and the versions, and say what was not run.

## Commits

- One commit per purpose, in English, with an imperative first line of at most 72 characters and the reason in the body.
- The author email is your GitHub noreply address.
- Do not add `Signed-off-by`: the project does not use the DCO.

## AI assistance and verification evidence

Follow the [AI policy](AI_POLICY.md). Record AI assistance with `Assisted-by: <tool>:<model and version>`. Do not credit AI as a co-author. Separate changes to existing test expectations from implementation.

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

When reporting a problem, cite the relevant clause or specification section and provide your own minimal example.
