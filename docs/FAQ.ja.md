# FAQ

[English](FAQ.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

ツールを使う前に、[オープンソースツールと認められた用途](OPEN_SOURCE_TOOLS.ja.md)で、期待値の根拠にできる範囲や利用条件を確認してください。

2026-12-06 にマイルストーン M0 に合わせて書きました。答えは今の kirimasim-fmi について述べています。詳細は[ユーザーマニュアル](USER_MANUAL.ja.md)と[リファレンスマニュアル](REFERENCE_MANUAL.ja.md)に、用語は[用語集](GLOSSARY.ja.md)にあります。

- [使い始める前に](#使い始める前に)
- [動かすこと](#動かすこと)
- [GUI](#gui)
- [これからのこと](#これからのこと)
- [プロジェクトについて](#プロジェクトについて)

## 使い始める前に

### kirimasim-fmi は今何ができますか

バックエンドのサーバ上で動く FMU のインスタンスを、独自の gRPC プロトコルで動かします。一つでも複数でもまとめて進め、Float64・Int32・Boolean の変数を読み書きし、状態を保存・復元し、どれかがイベントで早期リターンしたら協調ロールバックします。今あるバックエンドは、小さなモデルを組み込んだモックだけです。[計画書](notes/plan.ja.md)のマイルストーン M0 は 2026-12-06 に完了しました。

### どうやってインストールしますか

まだ PyPI にはありません。最初のリリース 0.1.0 は M1 で出す予定です。リポジトリを clone し、仮想環境に入れてください。

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
```

`pip install -e .` だけなら、マスターとモックが grpcio・protobuf と一緒に入ります。追加インストールの `gui` で PySide6 と matplotlib が、`test` で pytest が加わります。インストールのときに gRPC のコードも生成します。詳しくは[ユーザーマニュアル](USER_MANUAL.ja.md#インストール)にあります。

### FMU ファイルを読み込めますか

まだです。M1 で、FMI 3 の Co-Simulation FMU を FMPy で読み込み、能力フラグを確かめ、FMU 一つを FMPy・fmusim と一致するように動かす予定です。それまでは、`modelDescription.xml` の読み込みも FMU のバイナリのロードもありません。

### Simulink など、ほかのツールで作った FMU を動かせますか

まだです。M0 は FMU ファイルを読み込みません。M1 からは、FMI 3.0.2 に従い Co-Simulation に対応した FMU であれば、作ったツールを問わず動かす計画です。kirimasim-fmi は標準が定めることだけに頼り、FMU は FMPy で読み込みます。これは計画で、確かめた結果ではありません。ここではまだ FMU ファイルを一つも動かしておらず、シリーズは商用ツールを実行しないので、特定のツールの FMU をここで試すこともありません。

次の条件を満たす FMU を動かせます。

- `modelDescription.xml` の `fmiVersion` が `3.` で始まり、`<CoSimulation>` 要素がある。FMI 2 の FMU と、Model Exchange だけの FMU は対象外。FMU は ZIP ファイルなので、展開すればこのファイルを読める。
- 動かすマシン用のバイナリ（`binaries/x86_64-linux/` や `binaries/aarch64-darwin/` など）がある。
- FMU の外にあって、そのマシンにないもの（作ったツールのランタイムやライセンスなど）を必要としない。そのツールの FMU が必要とするかどうかは、ツールの文書に書かれている。
- クロック、配列、Scheduled Execution を使わず、変数がその時点で対応している型である。まず Float64、Int32、Boolean に対応し、ほかの型はそのあと。

M1 で FMU を一つ動かせるようになり、M2 で複数の FMU をつなぎ、M3 で早期リターンとロールバックを含むイベントを扱います。それまでは、FMPy か fmusim で FMU を動かしてみるのが最初の確認になります。ここで動かない FMU があれば、[商用ツールについての答え](#商用ツールの出力を-issue-に載せてよいですか)のとおり、作ったツールの出力を含めずに報告してください。

### FMI 2、Model Exchange、クロック、配列に対応しますか

しません。計画書は、FMI 2、Model Exchange、Scheduled Execution、クロック、配列、FMI のレイヤード標準を対象外にしています。kirimasim-fmi が動かすのは FMI 3 の Co-Simulation FMU です。変数の型は、M1 でまず今と同じ Float64、Int32、Boolean に対応し、Float32、ほかの整数型、String、Binary はそのあとの予定です。対象を変える提案は、計画書への提案のフォームでできます（[CONTRIBUTING](../CONTRIBUTING.ja.md)）。

### FMPy や fmusim とどう違いますか

計画書は、FMU を一度に一つ動かす FMPy・fmusim と比べています。kirimasim-fmi はそれらに置き換わるのではなく、その上に作る予定です。M1 から FMU は FMPy で読み込み、FMU 一つの実行を FMPy・fmusim の結果と照らし合わせる予定です。加えるのは、複数の FMU をつなぐこと（M2）、早期リターン・Event Mode・ロールバックによる FMU をまたぐイベント（M3）、別プロセスや別マシンの FMU（M4）、そのようなシステムを動かす GUI（M6）です。つないだ FMU の独立した確認として計画書が考えている FMPy の Container FMU は、FMI 3 の FMU でまだ確かめていません（決めること E8）。

### どの版の Python に対応していますか

Python 3.12 以上です。CI は、最も古い 3.12 と最新の安定版の 3.15 を、Ubuntu 24.04 x86-64 と macOS 26 arm64 で動かします。Windows は試していません。計画書の決めること E10 は、M1 から入れることを提案しています。

### ほかの kirimasim のプロジェクトとはどういう関係ですか

シリーズのインポーターです。kirimasim-ams M14〜M16 が、kirimaspice で動くアナログブロック、kirimasim で動くデジタル設計、ミックスドシグナルブロックの FMU を作る予定です。ここの M5 でそれらを動かし、このマスターでつないだアナログとデジタルの FMU を、同じ設計を一つにまとめたミックスドシグナル FMU と比べます。リポジトリとそのつながりは、[シリーズの図](diagrams/series.ja.svg)にあります。

## 動かすこと

### モックのバックエンドは何を模擬していますか

インスタンスごとに、ステップのたびに変数が変わる小さなモデルを持っています。値の参照番号 0（Float64）は時刻 t、1 は t²、10（Int32）はステップ数、20（Boolean）は t > 0 かどうかです。`--events` を付けると 2.5、5.0、7.5 s に、`--event-times` を付けるとその時刻にイベントがあり、早期リターンを許したステップがイベントを越えると、最も早いイベントで早期リターンします。待ち受けるのは `127.0.0.1:50051` です。`--port` でポートを変え、`--port 0` なら空いているポートを選びます。オプションの一覧は `python -m kirimasim_fmi.mock --help` で出ます。

### イベントとロールバックを見るにはどうしますか

イベント付きでモックを起動し、別の端末で、三つのインスタンスをロールバックするサンプルを動かします。

```sh
python -m kirimasim_fmi.mock --events
python examples/parallel_rollback_simulation.py
```

イベントのたびにインスタンスが早期リターンし、マスターはステップの前に保存した状態に戻して、最も早いイベントまで全インスタンスを進め直します。サンプルはロールバックを 3 回報告し、t = 10 で終わります。`examples/rollback_simulation.py` は、同じことをインスタンス一つで見せます。各手順は[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#ロールバック)にあります。

### 並列実行は安全ですか

一般には安全ではありません。`MultiSimulation.do_step_parallel` は、一つのプロセスのスレッドから、複数のインスタンスの `DoStep` を同時に呼びます。バックエンドのサーバに対しては一つずつが別々の RPC で、モックはそれを自分のスレッドで処理します。しかし FMI 3.0.2 は FMU の関数がスレッドセーフであることを求めておらず、別々のインスタンスの関数を並列に呼べるのは別のプロセスから呼ぶ場合としています。M1 で FMU をマスターのプロセスに読み込むと、そこでの並列のステップはこの決まりを破るので、M4 では並列のステップを別のワーカープロセスでだけ行い、マスターのプロセス内の FMU は一つずつ進める予定です。

### ロールバックで大きさ 0 のステップをやり直さないのはなぜですか

FMI 3.0.2 は `communicationStepSize` が 0 より大きいことを求め、FMU が `lastSuccessfulTime` を通信点と等しくして早期リターンすることを認めています。その時刻までステップをやり直すと大きさ 0 のステップになり、これは禁じられた呼び出しです。戻したインスタンスはすでにその時刻にいるので、マスターは自分の時刻をそこへ動かすだけにしています（[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#ロールバック)）。

### モックのバックエンドをネットワークで動かしてよいですか

やめてください。認証も TLS もないので、ポートに届く人なら誰でも操作できます。既定では `127.0.0.1` で待ち受け、`--host` でほかのアドレスを指定すると警告を出します。状態は JSON なので、送られた状態でコードを実行されることはありませんが、それでもすべてのクライアントを信頼しています。[セキュリティポリシー](../SECURITY.ja.md)を見てください。

### プロトコルに FMI 2 の関数 `SetupExperiment` があるのはなぜですか

プロトコル `fmi3_remote.proto` には、計画書の[出発点](notes/plan.ja.md#出発点)の問題 2 のとおり、まだ FMI 2 が混ざっています。`SetupExperiment`、`Real` という名前の変数、FMI 3.0.2 では `eventHandlingNeeded` にあたる `event_encountered` です。これはバックエンドとやり取りするこのプロジェクト独自のプロトコルで、FMI の C API ではありません。M4 で FMI 3.0.2 に合わせて作り直す予定です。`SetupExperiment` をなくし、許容誤差と開始・終了時刻を `EnterInitializationMode` に渡し、`GetFloat64` のような型ごとの呼び出しと Event Mode の呼び出しを加えます。

### gRPC のコードがリポジトリにないのはなぜですか

パッケージのビルドのときに `fmi3_remote.proto` から生成するので、プロトコルとずれることがなく、利用者が protoc を実行する必要もありません。詳しくは [CONTRIBUTING](../CONTRIBUTING.ja.md#生成するコード) にあります。

## GUI

### GUI を英語や日本語で表示するにはどうしますか

`kirimasim-fmi-gui --lang ja` のように、`--lang en` か `--lang ja` を付けます。付けなければ、システムのロケールが日本語のときは日本語、それ以外は英語で表示します。プロットの軸のラベルと変数の名前は、どちらの言語でも英語です。

### GUI が画面に対して小さすぎる、または大きすぎるときは

GUI は Qt の高 DPI のスケーリングを切りますが、`QT_ENABLE_HIGHDPI_SCALING`、`QT_SCALE_FACTOR`、`QT_FONT_DPI`、`QT_AUTO_SCREEN_SCALE_FACTOR`、`XCURSOR_SIZE` は、すでに設定されていないときだけ設定します。拡大するには、`QT_SCALE_FACTOR=2 kirimasim-fmi-gui` のように自分で設定してください。`QT_SCALE_FACTOR=2` で Qt のデバイスピクセル比が 2 倍になることは、macOS 27.2.1 と PySide6 6.12.1 で、画面とオフスクリーンの両方で確かめました。Linux と Windows では確かめていません。

### GUI が起動しないのはなぜですか

- `The GUI needs the gui extra`：`pip install -e '.[gui]'` で入れてください。
- Linux で `ImportError: libEGL.so.1`：Qt が EGL のライブラリを必要としています。Debian や Ubuntu では `sudo apt-get install libegl1` を実行してください。
- Qt がプラットフォームのプラグイン `xcb` を読み込めない：ディスプレイがありません。GUI にはディスプレイが要ります。`QT_QPA_PLATFORM=offscreen` はテストのためだけのものです。

これらを含むエラーは、ユーザーマニュアルの[困ったときの表](USER_MANUAL.ja.md#困ったとき)にあります。

### GUI が PyQt5 ではなく PySide6 なのはなぜですか

PyQt5 のライセンスは GPL-3.0 か商用です。Qt プロジェクト自身のバインディングである PySide6 は LGPL-3.0 で、それに依存するだけの Apache-2.0 のプロジェクトに合います。GUI は任意の追加インストール `kirimasim-fmi[gui]` なので、マスターは Qt をまったく必要としません。

## これからのこと

### M0 の次は何ですか

次は M1 です。FMPy による FMI 3 の Co-Simulation FMU の読み込み、FMU 一つを動かして CSV を書くコマンド `kirimasim-fmi run`、リリース 0.1.0 です。そのあと、M2 で TOML ファイルから FMU をつないで結果を CSV に書き、M3 で Event Mode とロールバックによりイベントを扱い、M4 で別プロセスや別マシンの FMU を動かす予定です。M5 で kirimasim-ams の FMU を動かし、M6 で TOML のシステムを動かす GUI と VCD の出力を、M7 で SSP ファイルの読み込みを加える予定です。それぞれの前提は計画書の[ロードマップ](notes/plan.ja.md#ロードマップ)にあります。日付は決めていません。

### ほかの FMI インポーターから kirimasim-fmi を FMU として使えますか

今は使えず、使えるようにするかも決まっていません。[プロキシ FMU の計画書](notes/proxy-fmu.ja.md)は、M4 のあとの M8 として、kirimasim-fmi が FMU から作るプロキシ FMU を提案しています。FMPy や fmusim などほかのインポーターはそのプロキシを読み込み、プロキシは呼び出しを一つずつ、別のマシンの `kirimasim-fmi serve` で動く本物の FMU に転送します。kirimasim-fmi そのものが FMU になるわけではありません。作るのは、オーナーが E11 で作ると決めた場合だけです。E12〜E16 はその設計で決めることです。

## プロジェクトについて

### kirimasim-fmi はいつ作られたのですか

2026 年 12 月に新規に作成しました。

### ライセンスは何ですか

kirimasim-ams と同じく、LLVM 例外付きの Apache License 2.0（`Apache-2.0 WITH LLVM-exception`）です。[LICENSE](../LICENSE) と、参照訳の [LICENSE.ja.md](../LICENSE.ja.md) を見てください。追加インストールの `gui` は、LGPL-3.0 の PySide6 を別のパッケージとして入れます。そのコードはここに一切写していません。

### 商用ツールの出力を Issue に載せてよいですか

いいえ。商用のシミュレータや協調シミュレーションのツールの出力、ログ、診断、結果は、匿名化した抜粋や要約も含めて載せないでください。kirimasim シリーズは商用ツールを動かさず、それと比べもしません。期待したことは、FMI 3.0.2 の節、解析解、FMPy か fmusim の実行で、自分で作った FMU か Reference FMUs を使って説明してください。

### 脆弱性はどう報告しますか

Issue ではなく、非公開で報告してください。リポジトリの **Security** タブを開き、**Report a vulnerability** を選びます。これは GitHub の非公開の脆弱性報告の仕組みです。その後の流れは[セキュリティポリシー](../SECURITY.ja.md)にあります。

### どうすれば参加できますか

今のところプロジェクトが受け付けるのは Issue で、プルリクエストは受け付けていません。不具合の報告、機能の要望、計画書への提案です（[CONTRIBUTING](../CONTRIBUTING.ja.md)）。計画書の未決事項 E1〜E11 と、プロキシ FMU の計画書の E12〜E16 は、提案がとくに生きるところです。

### 開発に AI ツールを使っていますか

はい。AI ツールが手伝ったコミットには、`Assisted-by: Claude Code:Claude Opus 5.5` のような `Assisted-by:` のトレーラーで、そのことを書いています。AI ツールを使った貢献も、同じ決まりのもとで歓迎します（[CONTRIBUTING](../CONTRIBUTING.ja.md#ai-ツールの利用)）。どの変更も、人が指示したときにだけプッシュし、同じテストと検査を通します。
