# CLAUDE.md：kirimasim-fmi で作業する Claude Code の規則

[English](CLAUDE.md) · この英語版が正本です。日本語版はその訳で、食い違ったときは英語版に従います。

## プロジェクトの目的

kirimasim-fmi は Python で書いた FMI 3 の協調シミュレーションのマスターです。kirimasim シリーズのインポーターで、kirimasim-ams M14〜M16 が作る FMU を、他のツールの FMU と組み合わせて動かします。[計画書](docs/notes/plan.ja.md)の M0 を終えた段階で、独自の gRPC プロトコルでバックエンドのサーバ上の FMU のインスタンスを動かせますが、FMU ファイルはまだ読み込めません。状況は [README](README.ja.md) にあります。

## 構成

| パス | 内容 |
| --- | --- |
| `src/kirimasim_fmi/` | パッケージ本体。`FmuInstance`、`MultiSimulation`、ステータスコード |
| `src/kirimasim_fmi/mock/` | 開発とテストのためのモックのバックエンド。`python -m kirimasim_fmi.mock` |
| `src/kirimasim_fmi/gui/` | PySide6 の GUI `kirimasim-fmi-gui`。`gui` の追加インストールで入る |
| `src/kirimasim_fmi/proto/` | `proto/` から生成したコードをビルドが書き込む場所。コミットするのは `__init__.py` だけ |
| `proto/kirimasim_fmi/proto/fmi3_remote.proto` | gRPC のプロトコル |
| `setup.py` | gRPC のコードを生成するビルドの手順。メタデータは `pyproject.toml` にある |
| `examples/` | モックに対して動く 4 本のサンプル |
| `tests/` | pytest のテスト。`127.0.0.1` の空いているポートにモックを起動する |
| `tools/` | 文書の検査、リポジトリに入れてはいけないものの検査、ruff の固定した版 |
| `docs/` | ユーザーマニュアルとリファレンスマニュアル、FAQ と用語集、`docs/notes/` の計画書 |

## ビルドとテストのコマンド

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
pytest
ruff check .
python3 tools/check_docs.py
python3 tools/check_hygiene.py
```

- `fmi3_remote.proto` を変えたら、`pip install -e .` をもう一度実行してコードを生成し直します。生成した `*_pb2.py` と `*_pb2_grpc.py` は編集もコミットもしません。
- 画面のない Linux では、GUI のテストのために `QT_QPA_PLATFORM=offscreen` を設定します。
- CI は GitHub の標準ランナー、Ubuntu 24.04 x86-64 と macOS 26 arm64 で、Python 3.12 と最新の安定版の Python で動きます。ワークフローはセルフホストのランナーを使いません。ジョブの公開ログに、実行したマシンの名前が出るからです。

## テスト

- 動作を変えるときは、テストを添えます。新しいテストは、対象のコードを取り除くと失敗しなければなりません。そのコードを取り除くか変えて確かめ、コミットにそう書きます。
- テストは自分でモックを起動します。手で起動したサーバや、`127.0.0.1` より外のネットワークを必要としてはいけません。
- テストを通すために期待値やテストを書き換えないでください。コードとテストが食い違うときは、まずどちらが FMI 3.0.2 か解析解に従っているかを示します。

## 文書

- 英語の文書が正本です。英語と日本語の対は、構成と行数を揃えます。`tools/check_docs.py` が行数、リンク、アンカーを確かめ、CI もこれを走らせます。
- 測定には環境と版を書き、走らせなかったものはそう書きます。
- 確かめたことと予定とを分けて書きます。

## コミットの書き方

- 項目ごとに 1 コミットにし、英語で、1 行目は命令形で 72 文字以内、本文に理由を書きます。
- Claude Code が手伝ったときは、kirimasim と同じく、トレーラー `Assisted-by: Claude Code:<model name and version>` を付けます。ほかのツールは `Assisted-by: <tool>:<model and version>` を付けます。`Co-Authored-By` は付けません。
- `Signed-off-by` は付けません。このプロジェクトは DCO を使いません。
- コミットの作者とコミッターのメールアドレスは GitHub の noreply アドレスです。`tools/check_hygiene.py` が全コミットを確かめます。
- 変更は `main` に直接入れ、人が言ったときにだけプッシュします。プッシュしたら CI が Ubuntu と macOS の両方で通る必要があり、報告にその結果を書きます。

## GPL や LGPL のコード

- GPL や LGPL（どの版も）のコードは取り込みません。LGPL-3.0 の PySide6 は、`gui` の追加インストールで入る任意の依存にすぎず、そのコードはここに写しません。
- ほかのプロジェクトのテストや、その Issue の再現コードを写さないでください。テストは、何が不具合なのかから新しく書きます。

## 公開リポジトリに入れてはいけないもの

- 以前の二つのシミュレータの名前と、それらに関すること。ファイル、パス、コミットメッセージのどこにも入れません。`tools/check_hygiene.py` が名前を確かめます。
- `proto/` から生成したコード。
- ホームディレクトリの絶対パス、ユーザー名、マシン名、メールアドレス（GitHub の noreply アドレスと `CODE_OF_CONDUCT.md` の連絡先を除く）。
- 勤務先や業務の情報。
- 商用のシミュレータや協調シミュレーションのツールの出力、ログ、結果。それらは動かしません。
- 規格、論文、マニュアルの文章や図の写し。節の番号と、自分の言葉での要約はかまいません。
- ビルドの出力。

## わからないことは「未確認」と書く

確かめていないことを推測で埋めないでください。版、FMU や FMPy やほかのツールの振る舞い、性能の数字などです。「未確認」と書き、確かめ方を添えます。

## 先に人に聞くこと

次のことの前には、提案とその差分を見せて待ちます。既存の期待値を変える、依存関係や入れるツールを足す、CI の方針や公開する文章を変える、ほかのプロジェクトの Issue に書き込む、リポジトリを公開する、リリースやタグを作る、プッシュする。正式な文言のある文書（ライセンス、行動規範）は、記憶から書かず、公式の出典から取ってきます。

英語版は [AGENTS.md](AGENTS.ja.md) を取り込みます。[AI 開発方針](AI_POLICY.ja.md)も参照してください。
