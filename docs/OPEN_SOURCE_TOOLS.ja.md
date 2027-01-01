# kirimasim-fmi が認めているオープンソースツールと用途

[English](OPEN_SOURCE_TOOLS.md) · [README](../README.ja.md) · [AI 開発方針](../AI_POLICY.ja.md)

M0 はモックでマスターを検査する段階です。FMI の版、ステップの意味、バックエンドを結果に添えます。モックの結果から実際の FMU の動作は判断できません。

表では最低要件（≥）、固定版、動作確認例を区別します。ツールは記載した用途に限って使います。

| ツール | 認められている用途 | 利用条件と制限 | 根拠 |
| --- | --- | --- | --- |
| kirimasim_fmi.mock | 制御可能なバックエンドでプロトコルを検査します。 | 早期復帰や巻き戻しのシナリオを含め、モックによる結果と明記します。 | [手引き](USER_MANUAL.ja.md) |
| FMPy、fmusim | FAQ に従い、単体の FMU を個別に確認します。 | FMU と設定を記録します。マスターとの連携は M1 の計画です。任意の FMU や出力の利用を認めるものではありません。 | [FAQ](FAQ.ja.md) |
| PySide6、Matplotlib | GUI とグラフの表示に使います。 | 任意の GUI 依存パッケージを使います。数値の期待値はグラフから決めません。 | [pyproject.toml](../pyproject.toml) · [手引き](USER_MANUAL.ja.md) |
| Python ≥ 3.12、pytest、Ruff | テストと静的検査を実行します。 | 公開前に文書とリポジトリの衛生検査も実施します。 | [開発規則](../CLAUDE.ja.md) · [ci.yml](../.github/workflows/ci.yml) |

## 一覧にない用途とソースコードの扱い

一覧にないツールや用途は、名前、版、目的、根拠にしたい情報を添えて事前に[保守者に確認](https://github.com/kurochan001/kirimasim-fmi/issues/new/choose)してください。CI で使用した実績だけで、出力を期待値の根拠にはできません。

ツールの実行許可はソースの閲覧や移植の許可を含みません。実装担当には GPL・LGPL のソースを渡しません。[商用 EDA ツールの制限と承認手順](../AI_POLICY.ja.md)に従ってください。
