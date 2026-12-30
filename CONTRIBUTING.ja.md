# kirimasim-fmi への貢献

[English](CONTRIBUTING.md) · この英語版が正本です。日本語版はその訳で、食い違ったときは英語版に従います。

関心を持っていただきありがとうございます。kirimasim-fmi は Python で書いた FMI 3 の協調シミュレーションのマスターで、開発の初期段階にあります。状況は [README](README.ja.md) に、この先のことは[計画書](docs/notes/plan.ja.md)にあります。

## 今受け付けているもの

今のところ、kirimasim-fmi が受け付けるのは、3 つのフォームからの **Issue だけ**です。プルリクエストは受け付けず、共同作業者が `main` にプッシュします。受け付けるものが増えるときは、このファイルと README に書きます。

- **バグ報告**：できるだけ小さくしたコマンドか Python のコード、バックエンドとそのオプション、kirimasim-fmi のコミット、Python・grpcio・protobuf の版、期待した結果とその根拠、ログ。
- **機能の要望**：マスターの機能。計画書にあれば、そのマイルストーンも。
- **計画の提案**：[計画書](docs/notes/plan.ja.md)のマイルストーンや決定事項の変更。

脆弱性は Issue ではなく、[セキュリティポリシー](SECURITY.ja.md)のとおりに報告してください。kirimasim-ams が作った FMU の問題で、FMPy や fmusim でも起きるものは、[kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) へどうぞ。

商用のシミュレータや協調シミュレーションのツールの出力、ログ、結果は、匿名化した抜粋や要約も含めて載せないでください（[FAQ](docs/FAQ.ja.md#商用ツールの出力を-issue-に載せてよいですか)）。規格、論文、マニュアル、他人の書いたコードの文章や図、勤務先の秘密情報も貼らないでください。節の番号を挙げ、自分の言葉で説明し、自分で作った FMU か Reference FMUs を使ってください。

## AI ツールの利用

AI ツールは歓迎します。AI ツールが手伝ったコミットには、kirimasim と同じく `Assisted-by: <tool>:<model and version>` のトレーラーでそう書きます。例：`Assisted-by: Claude Code:Claude Opus 5.5`。AI ツールに `Co-Authored-By` は使いません。提出する行のすべてに責任を持つのはあなたです。読み直し、テストし、説明できるようにしてください。

## ビルドとテスト

[ユーザーマニュアル](docs/USER_MANUAL.ja.md#インストール)のとおりにインストールします。変更を報告する前に、テスト、lint、2 つの検査を走らせ、その結果を添えてください。

```sh
pytest
ruff check .
python3 tools/check_docs.py
python3 tools/check_hygiene.py
```

CI は ruff を `tools/ruff-requirements.txt` から入れます。このファイルが版とハッシュを固定しています。

## 生成するコード

gRPC のプロトコルの Python のコードは、パッケージをビルドするときに `setup.py` が `proto/kirimasim_fmi/proto/fmi3_remote.proto` から生成し、コミットはしません。ビルドは版を固定した `grpcio-tools` を要求するので、pip がそれを隔離したビルド環境に入れます。パッケージをインストールする人は、ホイールからでも sdist からでもチェックアウトからでも、protoc を実行しません。ほかの方法ではなくこれを選んだ理由は次のとおりです。

- 生成したファイルをコミットすると、`.proto` ファイルとずれていくおそれがあり、どのチェックアウトも最後に生成した grpcio-tools の版に縛られます。
- 利用者や貢献者に protoc を実行してもらうと、忘れたときに気づきにくい失敗になります。
- import のときに生成すると、大きなパッケージである grpcio-tools が実行時に要ります。

`.proto` ファイルは `proto/kirimasim_fmi/proto/` に置き、`-Iproto` でコンパイルします。こうすると生成したモジュールは互いを `kirimasim_fmi.proto` から import し、パッケージの中に収まります。`.proto` ファイルを変えたら、`pip install -e .` をもう一度実行してください。`pyproject.toml` の grpcio と protobuf の実行時の下限は、固定した grpcio-tools に合わせています。生成したコードがそれより古い版を断るからです。動かすときは一緒に動かしてください。

## コード

- プロジェクト自身のコードの各ファイルには、著作権の行 `Copyright (c) 2026 The kirimasim-fmi Authors` に続けて SPDX の行 `Apache-2.0 WITH LLVM-exception` を入れます。kirimasim-ams から持ってきたコードは、その著作権の行も残します。
- 対応する最も古い版は Python 3.10 です。それより新しい構文は使わないでください。`pyproject.toml` で決めた規則で `ruff check .` が通る必要があります。
- パッケージの公開する名前は、docstring を付けて `src/kirimasim_fmi/__init__.py` から出します。
- GPL や LGPL のコードは取り込みません。PySide6 は任意の依存にすぎません。
- 人もエージェントも縛る [CLAUDE.md](CLAUDE.ja.md) に従ってください。

## 文書

- 英語の文書が正本です。それぞれに日本語の訳 `<name>.ja.md` があり、構成と行数を揃えます。
- `python3 tools/check_docs.py` が行数、リンク、アンカーを確かめ、CI もこれを走らせます。
- 測定には環境と版を書き、走らせなかったものはそう書きます。

## コミット

- 目的ごとに 1 コミットにし、英語で、1 行目は命令形で 72 文字以内、本文に理由を書きます。
- 作者のメールアドレスは、あなたの GitHub の noreply アドレスにします。
- `Signed-off-by` は付けません。このプロジェクトは DCO を使いません。

## AI の利用と検証資料

AI が作成を支援した変更には [AI 開発方針](AI_POLICY.ja.md)に従って `Assisted-by: <ツール>:<モデルと版>` を付けます。AI を共同著者にせず、既存の期待値の変更は実装と分けてください。

商用シミュレータや比較・検証用の商用プログラムは実行・比較・リバースエンジニアリング・内部調査をせず、他者にも依頼しません。出力や診断は、第三者の結果、匿名化した要約、添付やリンクを含め、利用も投稿もしません。 規格の節番号と自作の最小例を示してください。
