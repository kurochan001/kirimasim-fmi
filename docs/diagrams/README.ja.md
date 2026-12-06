# SVG の図

[English](README.md) · [文書の案内](../README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

これらの図は、M0 の時点の kirimasim-fmi、kirimasim シリーズの中での位置、その計画を説明します。SVG ファイルがそのまま原本です。独自のスタイルと白い背景を持つ文字・線・図形だけで描き、スクリプトもダウンロードするフォントも使わないので、専用の描画ソフトが要らず、GitHub のライトテーマでもダークテーマでも同じように読めます。文字は各マシンのシステムフォントで描くので、幅は少し変わります。それぞれに日本語版 `NAME.ja.svg` があり、日本語の文書はそれを表示します。

| 図 | 示すもの | 表示している文書 |
| --- | --- | --- |
| [kirimasim シリーズ](series.ja.svg) | シリーズのリポジトリ、そのつながり、kirimasim-fmi の位置と、予定のものと提案中のプロキシ FMU | [README](../../README.ja.md) |
| [M0 の構成](architecture.ja.svg) | Python のマスター、gRPC のプロトコル、モックのバックエンド。M1 と M4 で変わること | [README](../../README.ja.md#今の段階)、[リファレンスマニュアル](../REFERENCE_MANUAL.ja.md#パッケージ) |
| [インスタンス一つの呼び出し](instance-lifecycle.ja.svg) | `FmuInstance` のメソッドを呼ぶ順、それぞれが送る RPC、呼び出しのあとの FMI の状態 | [リファレンスマニュアル](../REFERENCE_MANUAL.ja.md#fmuinstance)、[ユーザーマニュアル](../USER_MANUAL.ja.md#python-から使う) |
| [協調ロールバック](coordinated-rollback.ja.svg) | 3 つのインスタンスでの `MultiSimulation.do_step_with_rollback` の手順と、H′ ≤ 0 の場合 | [リファレンスマニュアル](../REFERENCE_MANUAL.ja.md#ロールバック) |
| [ロードマップ](roadmap.ja.svg) | マイルストーン M0〜M7 と、それぞれの前提 | [計画書](../notes/plan.ja.md#ロードマップ) |
| [プロキシ FMU](proxy-fmu.ja.svg) | 提案中の M8。インポーターが、プロキシ FMU と `serve` を通して別のマシンの FMU を動かす | [README](../../README.ja.md#今の段階)、[プロキシ FMU 計画書](../notes/proxy-fmu.ja.md#考え方) |

ロードマップとプロキシ FMU の図は、今あるものではなく、計画書が提案していることを示します。図とその計画書が食い違うときは計画書に従います。ほかの図は、それを表示している文書の要約で、正確な規則と例外は文書のほうにあります。

`.svg` と `.ja.svg` はいつも組で保ちます。`viewBox`、図形、座標は同じにし、ラベル、`title`、`desc` を訳し、図を表示している文書の代替テキストもそろえます。編集したら両方を描画して、日本語のフォントの代替も含めて文字が枠からはみ出していないことを確かめ、`python3 tools/check_docs.py` を実行します。
