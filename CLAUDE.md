# CLAUDE.md: rules for Claude Code working on kirimasim-fmi

[日本語](CLAUDE.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

## Purpose of the project

kirimasim-fmi is an FMI 3 co-simulation master in Python: the importer of the kirimasim series, which runs the FMUs that kirimasim-ams M14–M16 make together with FMUs from other tools. It has completed M0 of its [plan](docs/notes/plan.md): it drives FMU instances on a backend server through its own gRPC protocol and cannot load FMU files yet. The [README](README.md) gives the status.

## Layout

| Path | Content |
| --- | --- |
| `src/kirimasim_fmi/` | The package: `FmuInstance`, `MultiSimulation` and the status codes |
| `src/kirimasim_fmi/mock/` | The mock backend for development and tests, `python -m kirimasim_fmi.mock` |
| `src/kirimasim_fmi/gui/` | The PySide6 GUI, `kirimasim-fmi-gui`, installed with the `gui` extra |
| `src/kirimasim_fmi/proto/` | Where the build writes the code generated from `proto/`; only `__init__.py` is committed |
| `proto/kirimasim_fmi/proto/fmi3_remote.proto` | The gRPC protocol |
| `setup.py` | The build step that generates the gRPC code; the metadata is in `pyproject.toml` |
| `examples/` | Four example scripts that run against the mock |
| `tests/` | The pytest tests, which start mocks on free ports of `127.0.0.1` |
| `tools/` | The checks of the documents and of what must not be in the repository, and ruff's pinned version |
| `docs/` | The user and reference manuals, the FAQ and glossary, and the plan in `docs/notes/` |

## Build and test commands

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
pytest
ruff check .
python3 tools/check_docs.py
python3 tools/check_hygiene.py
```

- After changing `fmi3_remote.proto`, run `pip install -e .` again to regenerate the code. Never edit or commit the generated `*_pb2.py` and `*_pb2_grpc.py`.
- On Linux without a display, set `QT_QPA_PLATFORM=offscreen` for the GUI tests.
- CI runs on GitHub's standard runners, Ubuntu 24.04 x86-64 and macOS 26 arm64, with Python 3.12 and the newest stable Python. Workflows do not use self-hosted runners: the public logs of a job name the machine that ran it.

## Tests

- Each change of behavior comes with a test. A new test must fail when the code it targets is removed. Check it by removing or changing that code, and say so in the commit.
- The tests start their own mocks; they must not need a server started by hand, or the network beyond `127.0.0.1`.
- Do not rewrite expected values or tests to make tests pass. When the code and a test disagree, first show which of them follows FMI 3.0.2 or an analytic solution.

## Documents

- The English documents are canonical. Each English and Japanese pair keeps the same structure and the same number of lines. `tools/check_docs.py` checks the lines, the links and the anchors, and CI runs it.
- Measurements state the environment and the versions, and say what was not run.
- Separate what was checked from what is planned.

## How to write commits

- One commit per item, in English, with an imperative first line of at most 72 characters and the reason in the body.
- When Claude Code helped, add the trailer `Assisted-by: Claude Code:<model name and version>`, as kirimasim does; other tools add `Assisted-by: <tool>:<model and version>`. Do not add `Co-Authored-By`.
- Do not add `Signed-off-by`: the project does not use the DCO.
- The author and committer email of commits is the GitHub noreply address; `tools/check_hygiene.py` checks every commit.
- Changes go directly to `main`, pushed only when a person says so. After a push, CI must pass on both Ubuntu and macOS, and the report gives its result.

## Code under the GPL or LGPL

- No code under the GPL or LGPL (any version) is taken in. PySide6, under the LGPL-3.0, is only an optional dependency that the `gui` extra installs; none of its code is copied here.
- Do not copy other projects' tests or the reproducing code of their issues. Write the test anew from what the bug is.

## What must not go in the public repository

- The names of two earlier simulators, and anything about them, in files, paths and commit messages. `tools/check_hygiene.py` checks the names.
- Code generated from `proto/`.
- Absolute paths of home directories, user names, machine names, and e-mail addresses (except GitHub noreply addresses and the contact in `CODE_OF_CONDUCT.md`).
- Information about workplaces or work.
- Output, logs or results of commercial simulators and co-simulation tools. Do not run them.
- Copies of the text or figures of standards, papers or manuals. Section numbers and summaries in your own words are fine.
- Build outputs.

## Write "not confirmed" for what is not known

Do not fill in by guessing what has not been checked: versions, the behavior of FMUs, of FMPy or of other tools, and performance figures. Write "not confirmed", with a way to check it.

## What to ask a person first

Show the proposal and its diff, and wait, before: changing an existing expected value, adding a dependency or a tool to install, changing CI policy or published text, posting to another project's issues, making the repository public, making a release or tag, or pushing. Texts with official wording (licenses, codes of conduct) are fetched from the official source, not written from memory.

@AGENTS.md
