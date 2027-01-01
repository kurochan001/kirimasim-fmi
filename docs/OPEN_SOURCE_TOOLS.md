# Approved open-source tools and uses for kirimasim-fmi

[日本語](OPEN_SOURCE_TOOLS.ja.md) · [README](../README.md) · [AI policy](../AI_POLICY.md)

M0 exercises the master with a mock. Record the FMI version, step semantics and backend with each result. A mock run cannot establish that an FMU works.

The table distinguishes minimum requirements (≥), pinned versions and examples of tested configurations. Use each tool only for the purpose shown.

| Tool | Approved use | Conditions and limits | Evidence |
| --- | --- | --- | --- |
| kirimasim_fmi.mock | Exercise the protocol with a controlled backend. | Label the result as a mock run, including early returns and rollback scenarios. | [User manual](USER_MANUAL.md) |
| FMPy, fmusim | Check a single FMU separately as described in the FAQ. | Record the FMU and settings. Integration with the master is planned for M1. This is no approval of arbitrary FMUs or their outputs. | [FAQ](FAQ.md) |
| PySide6, Matplotlib | Display the GUI and plots. | Use the optional GUI dependencies. Plots do not define numerical expectations. | [pyproject.toml](../pyproject.toml) · [User manual](USER_MANUAL.md) |
| Python ≥ 3.12, pytest, Ruff | Run tests and static checks. | Also check documentation and repository hygiene before publication. | [Development rules](../CLAUDE.md) · [ci.yml](../.github/workflows/ci.yml) |

## Other uses and source access

For an unlisted tool or a different use, [ask the maintainers](https://github.com/kurochan001/kirimasim-fmi/issues/new/choose) first. Include the name, version, purpose and proposed evidence. Prior use in CI does not qualify a result as an expected value.

Running a tool grants no permission to inspect or port its source. Keep GPL or LGPL source out of implementation sessions. Follow the [commercial EDA restrictions and approval process](../AI_POLICY.md).
