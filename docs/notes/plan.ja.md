# kirimasim-fmi 計画書

[English](plan.md) · 正本は英語版です。この日本語版はその翻訳で、食い違うときは英語版に従います。

この計画書は 2026-12-06 に、kirimasim-ams `bb9722b` を参照して書きました。kirimasim-fmi を kirimasim シリーズの公開リポジトリとして始める手順と、その後に kirimasim-fmi が何をするかを定めます。マイルストーンはこのリポジトリの中で M0〜M7 と数えます。kirimasim-ams のマイルストーンは、kirimasim-ams M14 のように必ずリポジトリ名を付けて書きます。

## 目次

- [概要](#概要)
- [出発点](#出発点)
- [方針](#方針)
- [ロードマップ](#ロードマップ)
- [マイルストーンの詳細](#マイルストーンの詳細)
- [テストと検証](#テストと検証)
- [リスクと未決事項](#リスクと未決事項)
- [次の作業](#次の作業)
- [情報源](#情報源)

## 概要

kirimasim-fmi は Python で書いた協調シミュレーションのマスターです。FMI 3 の Co-Simulation FMU を読み込み、TOML ファイルの記述どおりに変数をつないで、まとめて動かします。シリーズの中ではインポーター（FMU を読み込んで動かす側）を受け持ちます。kirimasim-ams M14〜M16 がアナログブロック・デジタル設計・ミックスドシグナルブロックを FMU にし、kirimasim-fmi はそれらを、モーターや電源のプラントモデルなど他のツールで作った FMU と組み合わせて動かします。

- M0 で、新しい履歴の公開リポジトリを作り、出発点のコードのセキュリティとライセンスの問題を直し、テストと CI を入れます。
- M1〜M3 でマスター本体を作ります。FMPy による FMU の読み込み、変数の接続、そして早期リターン・Event Mode・協調ロールバックによるイベント処理です。
- M4 では、M0 の gRPC プロトコルを FMI 3.0.2 の用語に直して残し、FMU を別プロセスや別マシンで動かす手段にします。並列ステップもこれを通します。
- M5 で kirimasim-ams M14〜M16 の FMU を動かし、アナログ FMU とデジタル FMU をこのマスターでつないだ結果を、同じ設計を一つにまとめたミックスドシグナル FMU の結果と比べます。
- M6 で GUI と波形出力、M7 で SSP ファイルの読み込みを入れます。
- どの機能も、解析解か独立したインポーターと一致したら完了とします。FMI 3 対応が実験段階のインポーターに頼る結果は記録だけにし、合否には使いません（kirimasim-ams の E18 と同じ扱い）。

## 出発点

kirimasim-fmi が出発点とするコードは、約 3,100 行の Python です。内訳はマスター（797 行）、モックのバックエンド（538 行）、4 本のサンプル（957 行）、PyQt5 の GUI（794 行）です。バックエンドとは、FMI の関数を写した独自の gRPC プロトコル `fmi3_remote.proto` で話します。

2026-12-06 に、Ubuntu 24.04.5 LTS x86-64、Python 3.13.18、grpcio 1.86.0、protobuf 7.36.2 で、モックのバックエンド（`--events` 付き）と 4 本のサンプルを動かしました。4 本とも終了コード 0 で終わりました。

足りない点と誤り：

| # | 内容 | 場所 |
|---|---|---|
| 1 | FMU を読み込めない。`modelDescription.xml` の読み込みも FMU のバイナリのロードもなく、動かせるのは gRPC のバックエンドだけ | `fmu_instance.py` |
| 2 | プロトコルに FMI 2 が混ざっている。`SetupExperiment` は FMI 2 の関数（FMI 3 では実験条件を `fmi3EnterInitializationMode` に渡す）、変数型が `Real`、`DoStep` の戻り値が `event_encountered`（FMI 3.0.2 では `eventHandlingNeeded`）。`fmi3DoStep` のフラグは一つなのに、`no_set_fmu_state_prior_to_current_point` と `no_set_fmu_state_prior_to_step` の二つがある。Event Mode の呼び出しがない | `fmi3_remote.proto` |
| 3 | `MultiSimulation` は複数の FMU を進めるが、FMU 間で値を受け渡さない。接続の仕組みがない | `multi_simulation.py` |
| 4 | `do_step_with_rollback` は、調整後のステップ `H' = t* − tₙ` が 0 でも `DoStep` を呼ぶ。FMI 3.0.2 は `communicationStepSize > 0.0` を求めており、`lastSuccessfulTime` は通信点と等しいことがある | `multi_simulation.py` |
| 5 | ロールバックで全 FMU を戻している。早期リターンしてすでに `t*` にいる FMU も戻す。ステップはスレッドで並列に実行する。FMI 3.0.2 は、一つのインスタンスの関数がスレッドセーフであることを求めておらず、別々のインスタンスの関数を並列に呼べるのは別プロセスから呼ぶ場合としている | `multi_simulation.py` |
| 6 | モックのバックエンドは、`SetState` で受け取ったバイト列を `pickle.loads` で復元し、TLS なしで全インターフェース（`[::]`）で待ち受ける。ポートに届く人なら誰でも、そのマシンでコードを実行できる | モックのバックエンド |
| 7 | GUI が PyQt5 を使っている。PyQt5 のライセンスは GPL-3.0 か商用 | GUI |
| 8 | ライセンスも自動テストも CI もない | リポジトリ全体 |

## 方針

kirimasim-fmi がインポーターで、kirimasim-ams M14〜M16 が FMU を作ります。両者は FMI 3.0.2 だけで接するので、どちらも独立したツールで確かめられます。FMU は FMPy と fmusim で、このマスターは Reference FMUs で確かめます。

イベントの扱いは二通りで、実行ごとに FMU の能力フラグから選びます。

- 厳密モード：早期リターンしうる FMU（`mightReturnEarlyFromDoStep`）がすべて `canGetAndSetFMUState` を宣言している場合。マスターはそれらの状態を保存してから進めます。どれかが早期リターンしたら、最も早い `lastSuccessfulTime` を `t*` とします。`t*` を越えて進んだ FMU は状態を戻して `t*` まで進め直し、すでに `t*` にいる FMU には触れません。大きさ 0 のステップは呼びません。早期リターンしない FMU は `t*` が決まってから進めるので、状態の保存は要りません。そのあと、イベント処理を求めた FMU があれば Event Mode に入ります。
- 順次モード：それ以外の場合。早期リターンしうる FMU を一つずつ、前の FMU が到達した時刻まで進め、残りの FMU は最後に到達した時刻まで進めます。早期リターンしうる FMU が一つだけなら、これで厳密です。複数あると、後の FMU のイベントより先まで進んでしまった FMU は戻れないので、そのイベントを遅れて受け取ります。マスターはこの遅れをすべて、長さとともにログに残します。遅れは最大で通信ステップ一つ分です。kirimasim-ams M14〜M16 の FMU は、kirimaspice の状態保存 API と kirimasim の P11 ができるまで `canGetAndSetFMUState="false"` を宣言するので、このモードで動きます。

一度に一つの FMU を動かす FMPy や fmusim と比べて、kirimasim-fmi が足すのは、接続した複数の FMU の実行、FMU をまたぐイベント処理、プロセス分離とリモートの FMU、そして GUI です。

## ロードマップ

| マイルストーン | 名前 | 内容 | 前提 | 規模 |
|---|---|---|---|---|
| M0 | 新しいリポジトリ | 新しい履歴の公開リポジトリ、整理、Apache-2.0 WITH LLVM-exception、セキュリティとライセンスの修正、モックのバックエンドでのテストと CI | — | M |
| M1 | FMU の読み込み | バックエンドのインターフェース、FMPy によるローカルの FMU、能力フラグの確認、FMPy・fmusim と一致する単体 FMU の実行。リリース 0.1.0 | M0 | M |
| M2 | 接続 | TOML によるシステム記述、型と因果性を確かめる接続、Jacobi と Gauss–Seidel の進め方、CSV の結果 | M1 | M |
| M3 | イベント | 早期リターン、Event Mode、協調ロールバックによる厳密モード、遅れをログに残す順次モード | M2 | L |
| M4 | プロセスとリモートの FMU | FMI 3.0.2 の用語に直した gRPC プロトコル、`serve` コマンド、別プロセスでの並列ステップ、TLS とトークン | M3 | L |
| M5 | kirimasim-ams の FMU | kirimasim-ams M14〜M16 の FMU の実行、ここでつないだ M14 と M15 を M16 と比較、PLL の例 | M3、kirimasim-ams M14〜M16 | M |
| M6 | GUI と波形 | TOML のシステムを動かす PySide6 の GUI、Surfer 向けの VCD 出力 | M2 | M |
| M7 | SSP | SSP 2.0.1 ファイルからのシステムの読み込み | M2 | M |

![完了した M0 から、M1（FMU の読み込み）、M2（接続）、M3（イベント）、M4（プロセスとリモートの FMU）と続く。M6（GUI と波形）と M7（SSP）は、それぞれ M2 を前提とする。M5（kirimasim-ams の FMU）は、M3 と kirimasim-ams M14〜M16 を前提とする。](../diagrams/roadmap.ja.svg)

## マイルストーンの詳細

### M0: 新しいリポジトリ

1. `kurochan001/kirimasim-fmi` を、新しい履歴の非公開リポジトリとして作ります。公開は、オーナーが M0 を確認してからです。
2. 出発点のコードのうち、残すものと書き直すものだけを取り込み、文書は取り込みません。以前の二つのシミュレータの名前が現れたら、CI のチェックで失敗させます。
3. パッケージの構成：`pyproject.toml`、`src/kirimasim_fmi/`、`tests/`、`proto/` 以下のプロトコル。Python は FMPy 0.3.32 の最低要件に合わせて 3.10 以上。生成した gRPC のコードはビルドで作り、コミットしません。
4. セキュリティ：モックのバックエンドは状態を JSON で保存し、pickle は使いません。指定がなければ `127.0.0.1` で待ち受け、ほかのアドレスで待ち受けるときは警告を出します。リスクは `SECURITY.md` に書きます。
5. ライセンス：kirimasim-ams と同じ Apache-2.0 WITH LLVM-exception。同じく `LICENSE`、`LICENSE.md`、`LICENSE.ja.md` を置き、各ソースファイルの先頭に SPDX の行を入れます。GUI は PyQt5 から PySide6（LGPL-3.0）に移し、追加インストールの `kirimasim-fmi[gui]` にします。
6. 表の 4 を直します（大きさ 0 のステップを呼ばない）。表の 5 のロールバックは M3 で作り直します。
7. 4 本のサンプルを、モックのバックエンドに対する pytest のテストにします。CI は kirimasim-ams と同じプラットフォーム（Ubuntu 24.04 x86-64 と macOS arm64）で、対応する最も古い Python と最も新しい Python で動かします。
8. 文書は kirimasim-ams と同じく英語と日本語で用意します。README、AGENTS、CLAUDE、CONTRIBUTING、CODE_OF_CONDUCT、SECURITY と、`docs/` の GLOSSARY、FAQ、USER_MANUAL、REFERENCE_MANUAL です。この計画書は `docs/notes/plan.md` と `docs/notes/plan.ja.md` に置きます。

完了条件：両プラットフォームで CI が通り、名前のチェックで何も見つからず、オーナーが公開前にリポジトリを確認したこと。

### M1: FMU の読み込み

1. FMU のインスタンス一つ分のバックエンドのインターフェースを、FMI 3.0.2 の名前で定めます。インスタンス化、Initialization Mode への出入り（許容誤差・開始時刻・終了時刻付き）、型ごとの変数の取得と設定、`doStep`、状態の取得・設定・シリアライズ・デシリアライズ、Event Mode への移行、離散状態の更新、Step Mode への移行、終了、リセット、解放です。
2. FMPy の `FMU3Slave` を使うローカルのバックエンド。`modelDescription.xml` を読み、実行できない指定は断ります。たとえば `canGetAndSetFMUState` のない FMU でのロールバックです。
3. 変数型は、M0 と同じ Float64・Int32・Boolean から始め、Float32、ほかの整数型、String、Binary をその後に足します。
4. FMU を一つ動かして CSV を書くコマンド `kirimasim-fmi run`。

完了条件：Reference FMUs の結果が FMPy・fmusim と一致し、Dahlquist が解析解と一致すること。

### M2: 接続

1. TOML によるシステム記述。FMU（インスタンス名、開始値、パラメータ）、変数名による出力から入力への接続、通信ステップ・開始時刻・終了時刻、記録する変数を書きます。
2. 読み込み時の確認：各入力の接続元は一つまで、型が一致すること、因果性が合うこと（出力またはパラメータから入力へ）。
3. 進め方：既定は Jacobi（全 FMU が同じ値から進む）、オプションで Gauss–Seidel（指定の順に進む）。
4. 結果は CSV で、記録する変数ごとに 1 列。

完了条件：Feedthrough と Dahlquist の FMU をつないだ系が解析解と一致し、FMPy の Container FMU が FMI 3 の FMU を構成要素にできるなら（先に確かめる。E8）、固定ステップでその結果とも一致すること。

### M3: イベント

1. `earlyReturnAllowed` と `eventModeUsed` を、FMU のフラグと TOML ファイルから決めてインスタンス化します。
2. [方針](#方針)のとおりの厳密モードと順次モード。`noSetFMUStatePriorToCurrentPoint` を正しく渡し、FMU が古い状態を捨てられるようにします。
3. Event Mode：`eventHandlingNeeded` のあと全 FMU を Event Mode に入れ、どの FMU も繰り返しを求めなくなるまで `fmi3UpdateDiscreteStates` と接続値の受け渡しを繰り返し、Step Mode に移ります。
4. 早期リターン、ロールバック、順次モードの遅れ（長さ付き）をすべて記録する実行ログ。

完了条件：BouncingBall の接地時刻が両モードで解析解と一致し、高さの違う 2 個の BouncingBall を Feedthrough でつないだ系で、厳密モードとの差がすべて順次モードのログの遅れで説明できること。

### M4: プロセスとリモートの FMU

1. `fmi3_remote.proto` を FMI 3.0.2 に合わせて作り直します。`SetupExperiment` を削り、`EnterInitializationMode` に許容誤差・開始時刻・終了時刻を持たせ、`noSetFMUStatePriorToCurrentPoint` を一つにし、`eventHandlingNeeded` を返し、型ごとの呼び出し（`GetFloat64` など）と Event Mode の呼び出しを足します。状態は `fmi3SerializeFMUState` が返すバイト列のまま送ります。
2. `kirimasim-fmi serve model.fmu` は、ローカルのバックエンドで FMU を一つ自分のプロセスで動かし、gRPC で提供します。マスターは、ローカルと同じインターフェースのリモートのバックエンドからこれを使います。
3. 並列ステップは、同じマシン上の `serve` ワーカーを使い、別プロセスでだけ行います。マスター自身のプロセス内の FMU は一つずつ進めます。
4. セキュリティ：`serve` は既定で Unix ドメインソケットか `127.0.0.1` で待ち受けます。ネットワークで待ち受けるには TLS とトークンが必要です。状態のバイト列は Python で解釈せず、そのまま `fmi3DeserializeFMUState` に渡しますが、FMU のデシリアライザは C のコードなので、送れるのは認証したクライアントだけにします。
5. モックのバックエンドはテスト用サーバとして残します。

完了条件：M3 のケースが、ローカルの FMU、並列に進める `serve` ワーカー、TLS 越しのリモートの `serve` で同一の結果になり、CI で並列のケースが動くこと。

### M5: kirimasim-ams の FMU

1. kirimasim-ams M14〜M16 のアナログ・デジタル・ミックスドシグナルの FMU を動かします。これらは `canGetAndSetFMUState="false"` を宣言するので順次モードです。
2. アナログ FMU（kirimasim-ams M14）とデジタル FMU（kirimasim-ams M15）をここでつなぎ、同じ設計を一つのミックスドシグナル FMU（kirimasim-ams M16）にしたものと比べます。差はすべて実行ログの遅れで説明できなければなりません。許容差は E9 で決めます。
3. PLL の例。デジタルの位相比較器と分周器を kirimasim で、VCO とループフィルタを kirimaspice で動かします。公開のシミュレータ向けに新しく書きます。
4. kirimasim-ams の FMU が `canGetAndSetFMUState="true"` を宣言するようになったら、同じケースを厳密モードでも流します。

完了条件：kirimasim-ams・kirimaspice・kirimasim の固定したコミットから作った FMU で、これらのケースが CI で動くこと。

### M6: GUI と波形

1. GUI で TOML のシステムを開いて動かし、選んだ変数を実行中にプロットします。
2. 実数の変数も含めて VCD を出力し、結果を Surfer（kirimasim の P13 で連携する波形ビューア）で開けるようにします。FST は必要になったら足します（E7）。

完了条件：GUI で M3 のケースが動き、そのケースの VCD を Surfer で開くと CSV と同じ値が見えること。

### M7: SSP

1. TOML ファイルの代わりに、SSP 2.0.1 のファイル（`SystemStructure.ssd`）からシステムの構造を読みます。
2. SSP ファイルと同じ内容の TOML を書き出し、両者を比べられるようにします。

完了条件：SSP ファイルと、それと同じ内容の TOML で同一の結果になること。同じ SSP ファイルを OMSimulator でも動かし、結果を記録します。

## テストと検証

| 確認 | 基準 | 開始 |
|---|---|---|
| 単体の FMU | 解析解（Dahlquist、BouncingBall）、Reference FMUs 0.0.42 での FMPy 0.3.32 と fmusim 0.17.0 | M1 |
| 固定ステップの接続 | 解析解、FMI 3 の構成要素を動かせるなら FMPy の Container FMU（E8） | M2 |
| イベントとロールバック | 解析的な接地時刻、ステップを半分にした厳密モード自身、順次モードは厳密モードとの差をログの遅れで説明 | M3 |
| 通信経路 | ローカル、`serve`、TLS 越しのリモートで同一の結果 | M4 |
| kirimasim-ams の FMU | ここでつないだ M14 と M15 を M16 と比較し、差をログの遅れで説明 | M5 |
| 3 つ目のインポーター | OMSimulator。OpenModelica が FMI 3.0.2 対応を実験段階としているので記録のみ（kirimasim-ams の E18 と同じ） | M3 |
| リポジトリの衛生 | 以前の二つのシミュレータの名前がないこと、コミットに個人のメールアドレスがないこと | M0 |

CI は、M0 のテストを毎プッシュで、Reference FMUs のケースを M1 から流します。kirimasim-ams の FMU を使うケースは三つのリポジトリをビルドするので、夜間に流します。

## リスクと未決事項

| リスク | 影響 | 対応 |
|---|---|---|
| kirimasim-ams の FMU が状態を戻せない | M5 は順次モードだけになり、遅れが出る | 遅れをすべてログに残す。FMU が状態保存に対応したら厳密モードで流し直す |
| FMPy の FMI 3 API が変わる | M1 が壊れる | FMPy の版を固定し、バックエンドのインターフェースで FMPy を一つのモジュールに閉じ込める |
| 一つのプロセス内でのスレッド並列 | FMI 3.0.2 では動作が保証されない | 並列ステップは別プロセスだけ（M4） |
| FMU の状態デシリアライザへの攻撃 | `serve` でのコード実行 | 既定はローカルのソケット、ネットワークでは TLS とトークン（M4） |

| # | 決めること | 選択肢 | おすすめ |
|---|---|---|---|
| E1 | 名前 | kirimasim-fmi、kirimasim-cosim | kirimasim-fmi（kirimasim-tests、kirimasim-regress、kirimasim-ams に合わせる） |
| E2 | 履歴 | 新しい履歴、以前の履歴の引き継ぎ | 新しい履歴。非公開のものを何も公開しないため |
| E3 | FMU の読み込み | FMPy（BSD-2-Clause）、自前の ctypes バインディング | FMPy をバックエンドのインターフェースの裏に置く |
| E4 | GUI のツールキット | PySide6（LGPL-3.0）、GUI をやめる、Web UI | PySide6 を追加インストールで |
| E5 | 状態保存のない FMU | 遅れをログに残す順次モード、実行を断る | 遅れをログに残す順次モード |
| E6 | システム記述 | TOML、SSP、両方 | まず TOML（kirimasim-ams と同じ）、SSP は M7 |
| E7 | 波形の形式 | CSV と VCD、FST | CSV と VCD。FST は必要になったら |
| E8 | 複数 FMU の独立した基準 | FMPy の Container FMU、記録のみの OMSimulator | 両方。Container FMU が FMI 3 の構成要素を動かせることを先に確かめる |
| E9 | M14 と M15 の組み合わせを M16 と比べるときの許容差 | 固定、ケースごと | ケースごとに、ログの遅れから決める |
| E10 | CI に Windows を入れるか | M1 から入れる、入れない | M1 から入れる。FMPy と Reference FMUs が対応している |
| E11 | ほかのインポーターが `serve` を通して FMU を動かせるプロキシ FMU | M4 のあとの M8 で作る、作らない | M4 のあとの M8 で作る。[プロキシ FMU 計画書](proxy-fmu.ja.md)が E12〜E16 とともに提案している |

対象外：Model Exchange、Scheduled Execution、クロック、配列、FMI 2、FMI のレイヤード標準。ほかのインポーターからリモートの FMU を使えるようにするプロキシ FMU は、[プロキシ FMU 計画書](proxy-fmu.ja.md)で M8 として提案しています。ロードマップに入るのは、オーナーが E11 で作ると決めた場合だけです。

## 次の作業

- [ ] オーナーが E1〜E11 を決める（おすすめは上のとおり）
- [x] M0 を行う（2026-12-06）
- [x] オーナーが新しいリポジトリを確認して公開する（2026-12-06）
- [ ] FMPy の Container FMU が FMI 3 の構成要素を動かせるか確かめる（E8）
- [ ] リポジトリの公開後、kirimasim-ams の拡張計画からこの計画書へリンクするかを確認する

## 情報源

以下のリポジトリは 2026-12-06 に、括弧内のコミットで読みました。

- [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams)（`bb9722b`）：[拡張計画](https://github.com/kurochan001/kirimasim-ams/blob/main/docs/notes/extension-plan.md)の M14〜M16 と E18。FMU の能力フラグを含む
- FMI：[FMI 3.0.2 仕様](https://fmi-standard.org/docs/3.0.2/)と[そのソース](https://github.com/modelica/fmi-standard)（`v3.0.2`）。2.2 節（スレッドセーフ）、4.2 節（`fmi3DoStep`、早期リターン、`lastSuccessfulTime`）、`headers/fmi3FunctionTypes.h`、`schema/fmi3InterfaceType.xsd`
- [FMPy](https://github.com/CATIA-Systems/FMPy)（`v0.3.32`、BSD-2-Clause）：`fmi3.py`（`FMU3Slave`）、`container_fmu`、FMI 1 と 2 の FMU だけを動かす `ssp/simulation.py`。Python 3.10 以上
- [Reference FMUs](https://github.com/modelica/Reference-FMUs)（`v0.0.42`、BSD-2-Clause）：BouncingBall、Dahlquist、Feedthrough、Stair の FMI 3 のモデル記述と `examples/cs_early_return.c`
- [fmusim](https://github.com/modelica/fmusim)（`v0.17.0`）
- [SSP 2.0.1](https://ssp-standard.org/docs/main/)（2026-05-05）
