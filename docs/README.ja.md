# kirimasim-fmi 文書の案内

[English](README.md) · [プロジェクトの README](../README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

[オープンソースツールと認められた用途](OPEN_SOURCE_TOOLS.ja.md)

2026-12-06 にマイルストーン M0 に合わせて書きました。したいことから文書を選んでください。文書とプログラムが食い違うときは、動くのはプログラムで、その食い違いはどちらかの不具合です。

| 知りたいこと | まず読む | 次に |
| --- | --- | --- |
| インストールして最初のサンプルを動かすには？ | [ユーザーマニュアル](USER_MANUAL.ja.md) | [README](../README.ja.md) |
| クラスとメソッドは何をする？ | [リファレンスマニュアル](REFERENCE_MANUAL.ja.md) | [用語集](GLOSSARY.ja.md) |
| ロールバックはどう動く？ | [リファレンスマニュアルのロールバック](REFERENCE_MANUAL.ja.md#ロールバック) | [FAQ](FAQ.ja.md#ロールバックで大きさ-0-のステップをやり直さないのはなぜですか) |
| バックエンドのプロトコルはどんなもの？ | [リファレンスマニュアルのプロトコル](REFERENCE_MANUAL.ja.md#プロトコル) | [既知の問題](REFERENCE_MANUAL.ja.md#既知の問題) |
| ネットワークで動かしても安全？ | [セキュリティポリシー](../SECURITY.ja.md) | [FAQ](FAQ.ja.md#モックのバックエンドをネットワークで動かしてよいですか) |
| この先は？ | [計画書](notes/plan.ja.md) | |

## kirimasim-fmi を使う

- [ユーザーマニュアル](USER_MANUAL.ja.md)：インストール、モックのバックエンド、サンプル、Python からの使い方、GUI、テスト、困ったとき。
- [リファレンスマニュアル](REFERENCE_MANUAL.ja.md)：パッケージ、`FmuInstance`、`MultiSimulation`、エラー、ロールバック、プロトコル、モック、GUI、既知の問題。
- [FAQ](FAQ.ja.md) と[用語集](GLOSSARY.ja.md)：よくある疑問と、文書で使う用語。
- [図](diagrams/README.ja.md)：これらの文書の図と、その保ち方。

## 計画

[notes/](notes/) の文書は、計画、提案、記録です。

- [計画書](notes/plan.ja.md)：出発点と、マイルストーン M0〜M7、完了条件、リスク、未決事項。
- [プロキシ FMU 計画書](notes/proxy-fmu.ja.md)：提案中の M8。ほかのインポーターが読み込み、`serve` を通して FMU を動かすための FMU と、見つかった関係するプロジェクト。
- [2026-12-07 のハンドオフ](notes/claude-code-handoff-2026-12-07.ja.md)：kirimasim シリーズのレビューがここに残したこと。

## 参加する

- [貢献の手引き](../CONTRIBUTING.ja.md)：受け付けているもの、変更を報告する前に走らせる検査、生成するコード、コミット。
- [セキュリティポリシー](../SECURITY.ja.md)：脆弱性の報告と、バックエンドをネットワークで動かす危険。
- [行動規範](../CODE_OF_CONDUCT.ja.md)：Contributor Covenant 2.1。
- [CLAUDE.md](../CLAUDE.ja.md) と [AGENTS.md](../AGENTS.ja.md)：人も縛る、コーディングエージェントの規則。

## 関連するプロジェクト

- [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams)：kirimasim と kirimaspice をつなぐブリッジ。その M14〜M16 が、このマスターで動かす FMU を作る予定。
- [kirimasim](https://github.com/kurochan001/kirimasim) と [kirimaspice](https://github.com/kurochan001/kirimaspice)：シリーズの SystemVerilog と SPICE のシミュレータ。
