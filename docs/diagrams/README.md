# SVG diagrams

[日本語](README.ja.md) · [Documentation guide](../README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

These diagrams explain kirimasim-fmi as it is at M0, its place in the kirimasim series, and its plans. The SVG files are the sources: text, paths and shapes with their own styles and a white background, without scripts or downloaded fonts, so that they need no renderer of their own and read the same in GitHub's light and dark themes. The system fonts of each machine draw the text, so its width varies a little. Each has a Japanese version, `NAME.ja.svg`, which the Japanese documents show.

| Diagram | What it shows | Shown in |
| --- | --- | --- |
| [The kirimasim series](series.svg) | The repositories of the series, how they connect, and where kirimasim-fmi stands, with what is planned and the proposed proxy FMU | [README](../../README.md) |
| [Architecture at M0](architecture.svg) | The Python master, the gRPC protocol and the mock backend, and what M1 and M4 change | [README](../../README.md#status), [reference manual](../REFERENCE_MANUAL.md#package) |
| [The calls of one instance](instance-lifecycle.svg) | The methods of `FmuInstance` in order, the RPC each sends and the FMI state after it | [Reference manual](../REFERENCE_MANUAL.md#fmuinstance), [user manual](../USER_MANUAL.md#use-it-from-python) |
| [Coordinated rollback](coordinated-rollback.svg) | The steps of `MultiSimulation.do_step_with_rollback` on three instances, and the case H′ ≤ 0 | [Reference manual](../REFERENCE_MANUAL.md#rollback) |
| [Roadmap](roadmap.svg) | Milestones M0–M7 and what each needs | [Plan](../notes/plan.md#roadmap) |
| [Proxy FMU](proxy-fmu.svg) | The proposed M8: an importer runs an FMU through a proxy FMU and `serve` on another machine | [README](../../README.md#status), [proxy FMU plan](../notes/proxy-fmu.md#the-idea) |

The roadmap and the proxy FMU show what the plans propose, not what exists; where a figure and its plan differ, the plan holds. The other diagrams summarize the documents that show them, which keep the exact rules and the exceptions.

Keep each `.svg` and its `.ja.svg` together: the same `viewBox`, shapes and coordinates, with the labels, `title` and `desc` translated, and the alternative text of the documents that show them in step. After an edit, render both, check that no text leaves its box, with the Japanese font fallback too, and run `python3 tools/check_docs.py`.
