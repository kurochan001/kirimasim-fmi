# kirimasim-fmi

本プロジェクトの開発に AI を利用しています。人が仕様と変更の採否を判断します。[AI 開発方針](AI_POLICY.ja.md)

[English](README.md)

[文書の案内](docs/README.ja.md) · [ユーザーマニュアル](docs/USER_MANUAL.ja.md) · [リファレンスマニュアル](docs/REFERENCE_MANUAL.ja.md) · [用語集](docs/GLOSSARY.ja.md) · [FAQ](docs/FAQ.ja.md) · [計画書](docs/notes/plan.ja.md)

[![CI](https://github.com/kurochan001/kirimasim-fmi/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-fmi/actions/workflows/ci.yml?query=branch%3Amain)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](#モックのバックエンドで試す)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

### 商用シミュレータおよびその他の商用EDAツールの取り扱い

商用製品のライセンス契約では、リバースエンジニアリング、競合製品の開発を目的とした利用、比較・評価結果の公開などが制限されている場合があります。

本プロジェクトでは、ライセンス契約への抵触を防ぎ、開発の独立性と検証の再現性を確保するため、個々の製品のライセンス条件にかかわらず、以下の行為を禁止します。

- 本プロジェクトの開発・調査・比較・検証を目的として、商用シミュレータやその他の商用EDAツールを実行すること
- これらの製品との動作・性能・実行結果の比較
- リバースエンジニアリングや内部動作の調査
- 上記の行為を第三者に依頼すること
- これらの製品の出力や診断情報を利用・投稿すること

第三者が取得した結果や、匿名化した抜粋・要約も禁止の対象です。ファイルの添付や外部リンクによる共有も禁止します。

実装や検証の根拠には、公開された規格・仕様、自作の最小再現例、解析解、独立した参照モデル、[プロジェクトが認めたオープンソースツール](docs/OPEN_SOURCE_TOOLS.ja.md)を使用してください。

## プロジェクトの概要

Python で書いた FMI 3 の協調シミュレーションのマスターです。FMI 3 の Co-Simulation FMU を動かし、まとめて進め、イベントには早期リターンとロールバックで対応します。kirimasim シリーズの中ではインポーター（FMU を読み込んで動かす側）を受け持ちます。[kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) のマイルストーン M14〜M16 がアナログ・デジタル・ミックスドシグナルの FMU を作り、kirimasim-fmi はそれらを、他のツールで作った FMU と組み合わせて動かす予定です。

FMI の両側で働くことを目指します。FMU を動かすインポーターとして働き、提案中の M8 が決まれば、ほかのインポーターから見た FMU の側にもなります。そのときほかのインポーターが読み込むのは kirimasim-fmi が作るプロキシ FMU で、その先で本物の FMU が別のマシンで動きます。kirimasim-fmi そのものが FMU になるわけではありません。

![2026-12-06 時点の kirimasim シリーズ。SystemVerilog シミュレータの kirimasim と SPICE 回路シミュレータの kirimaspice を、ミックスドシグナルのブリッジ kirimasim-ams が VPI と kirimaspice の C API でつなぎ、M1〜M5 を終えている。kirimasim-tests と kirimasim-uvm-tests は kirimasim を IEEE 1800-2023 と IEEE 1800.2-2020 に照らしてテストし、kirimasim-regress は検証計画から回帰テストを実行する。予定：kirimasim-ams の M14〜M16 がアナログ・デジタル・ミックスドシグナルの FMI 3 の FMU を作り、M0 を終えたこのリポジトリ kirimasim-fmi が M5 からそれらを、M1 からプラントモデルなどほかのツールの FMU を動かす。提案中で未決定：M8 として、プロキシ FMU により、FMPy や fmusim などほかの FMI 3 のインポーターが kirimasim-fmi を通して別のマシンの FMU を動かせるようにする。](docs/diagrams/series.ja.svg)

## 何に使えるか

kirimasim-fmi は、別々のツールで作ったモデルを、それぞれが FMI 3 の Co-Simulation FMU であれば、一つのシミュレーションとしてまとめて動かすためのものです。次の用途を計画しています。

- システム全体のシミュレーション：kirimasim-ams が FMU にした電子回路を、ほかのツールで作ったモーターや電源などのプラントモデルとつないで動かす（M2、M5）。
- 協調シミュレーションの誤差の確認：アナログの FMU とデジタルの FMU をこのマスターでつないだ結果を、同じ設計を一つにまとめたミックスドシグナルの FMU（PLL など）の結果と比べる（M5）。
- FMU をまたぐイベントの扱い：切り替えや衝突などのイベントを、早期リターン、Event Mode、ロールバックで扱う（M3）。
- FMU を一つコマンドで動かして結果を CSV に書くこと（M1）と、FMU を別プロセスや別マシンで動かすこと（M4）。
- 提案中で未決定：kirimasim-fmi が作るプロキシ FMU を通して、FMPy や fmusim などほかの FMI 3 のインポーターが、別のマシンの FMU を使えるようにする（M8、決めること E11）。

M0 の今は FMU ファイルを読み込めず、動かせるのはモックのバックエンドだけです。そのため今の用途は次のとおりです。

- FMI 3 の協調シミュレーションの呼び出しの流れ（インスタンス化、初期化、`doStep` のくり返し、終了）を、4 本のサンプルと GUI で動かして学ぶ。
- 早期リターンと、複数のインスタンスの協調ロールバックを、モックで試す。
- テストと CI の上で、マスター本体を開発する。

実際のモデルを使ったシミュレーションの作業には、まだ使えません。今のプロトコルに合わせてバックエンドを作ることもおすすめしません。M4 で作り直すためです。マイルストーンを書いた用途は計画で、まだ確かめていません。詳しくは下の[今の段階](#今の段階)と[計画書](docs/notes/plan.ja.md)にあります。

## 今の段階

[計画書](docs/notes/plan.ja.md)のマイルストーン M0 は 2026-12-06 に完了しました。M0 では、リポジトリを整え、テストと CI を入れました。次は FMU ファイルを読み込む M1 です。今動くもの：

- `FmuInstance` は、独自の gRPC プロトコル `fmi3_remote.proto` で、バックエンドのサーバ上の FMU のインスタンス一つを動かします。ライフサイクル、早期リターン付きの `DoStep`、Float64・Int32・Boolean の変数、状態の保存と復元です。
- `MultiSimulation` は複数のインスタンスを、スレッドで、または一つずつ進めます。どれかが早期リターンしたら、全体をそろえてロールバックします。
- 開発とテストのためのモックのバックエンド `python -m kirimasim_fmi.mock`。
- インスタンス一つを動かして変数をプロットする、英語と日本語の GUI `kirimasim-fmi-gui`。

![実行後の GUI。左に、サーバーのアドレスとインスタンス名、開始時刻・終了時刻・ステップサイズ・許容誤差、開始・停止・クリアのボタン、各変数の最後の値。右に、上段は Real[0] と Real[1]、下段は Int32[10] と Boolean[20] の時間変化のグラフと、実行のログ。](docs/images/gui.ja.png)

既定の設定（0〜10 s、ステップ 0.1 s）で、モックを相手に 1 回実行したあとの GUI です。モックは Real[0] を t、Real[1] を t²、Int32[10] をステップ数、Boolean[20] を t > 0 かどうかにします。表示は英語で、`--lang ja` を付けるか、ロケールが日本語のときは日本語になります（この画像は日本語）。2026-12-06 に、macOS 27.2.1、Python 3.14.7、PySide6 6.12.1、matplotlib 3.11.2 と Qt のオフスクリーンのプラットフォームで撮りました。Linux と Windows での見え方は確認していません。

![kirimasim_fmi パッケージは Python のプロセスで動く。サンプル、GUI、スクリプトは FmuInstance を直接、または複数のインスタンスを進める MultiSimulation を通して使う。FmuInstance は、instance_id を指定した gRPC のリクエストを TLS なしでバックエンドのサーバに送り、base.status と値を受け取る。M0 のバックエンドはモックで、インスタンスごとに小さなモデルを一つ持つ。予定：M1 でサーバなしに FMU ファイルを読み込み、M4 で FMU ごとに別のプロセスで動かす。](docs/diagrams/architecture.ja.svg)

[計画書](docs/notes/plan.ja.md)のマイルストーンごとの予定：

| まだないもの | マイルストーン |
| --- | --- |
| FMPy による FMU ファイルの読み込みと、各 FMU ができることの確認 | M1（リリース 0.1.0） |
| TOML ファイルによる複数の FMU の変数の接続と、CSV の出力 | M2 |
| Event Mode と、FMU をまたぐイベントの厳密な扱いと順次の扱い | M3 |
| FMI 3.0.2 の用語に直したプロトコル、`kirimasim-fmi serve`、別プロセスでの並列ステップ、TLS | M4 |
| kirimasim-ams M14〜M16 の FMU の実行 | M5 |
| TOML のシステムを動かす GUI と、VCD の出力 | M6 |
| SSP 2.0.1 ファイルからのシステムの読み込み | M7 |

M1 からは、FMI 3.0.2 に従い Co-Simulation に対応した FMU であれば、作ったツールを問わず動かす予定です。これは計画で、まだ確かめていません。条件は [FAQ](docs/FAQ.ja.md#simulink-などほかのツールで作った-fmu-を動かせますか) にあります。

プロトコルにはまだ FMI 2 の名前が残っています。既知の問題は[リファレンスマニュアル](docs/REFERENCE_MANUAL.ja.md#既知の問題)にまとめています。

提案中で、まだ決まっていないもの：M4 のあとのマイルストーン M8 として、プロキシ FMU を提案しています。FMI 3 のどのインポーターも、`kirimasim-fmi serve` を通して別のマシンの FMU を動かせるようにするものです。作るのは、オーナーが E11 で作ると決めた場合だけです。調査と設計は[プロキシ FMU 計画書](docs/notes/proxy-fmu.ja.md)にあります。

![提案で、まだ作っていない。インポーターのマシンでは、FMPy や fmusim など FMI 3 のどのインポーターも model-proxy.fmu を読み込み、いつもどおりほかの FMU とつなぐ。プロキシは、本物の FMU の modelDescription.xml、プラットフォームごとの転送用バイナリ、サーバのアドレスと CA 証明書を持つが、モデルもトークンも持たない。FMI の呼び出しは一つずつ TLS の上の gRPC の呼び出しとしてネットワークを越え、応答がステータス、値、ログのメッセージを持ち帰る。接続が切れたら fmi3Error になる。サーバのマシンでは、kirimasim-fmi serve model.fmu がトークンと instantiationToken を確かめ、インスタンスごとにワーカープロセスを起動する。ワーカーは本物の FMU を FMPy で読み込み、そのバイナリとリソースはサーバに残る。](docs/diagrams/proxy-fmu.ja.svg)

## モックのバックエンドで試す

Python 3.12 以上が要ります。インストールのときに `proto/` から gRPC のコードを生成するので、protoc を入れる必要はありません。

```sh
git clone https://github.com/kurochan001/kirimasim-fmi.git
cd kirimasim-fmi
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[gui,test]'
python -m kirimasim_fmi.mock --events      # 127.0.0.1:50051 で待ち受ける
```

別の端末で、同じ環境から：

```sh
python examples/parallel_rollback_simulation.py   # 3 つの FMU、イベントごとにロールバック
kirimasim-fmi-gui                                  # 同じモックに対する GUI
pytest                                             # テストは自分でモックを起動する
```

各手順とほかのサンプルは[ユーザーマニュアル](docs/USER_MANUAL.ja.md)で説明しています。

## セキュリティ

モックのバックエンドとプロトコルには、認証も TLS もありません。モックは既定で `127.0.0.1` で待ち受け、ほかのアドレスを指定されると警告を出します。ネットワークに出さないでください。ポートに届く人なら誰でも操作できます。保存した状態は JSON で、pickle は使いません。[セキュリティポリシー](SECURITY.ja.md)を見てください。

## 文書

[オープンソースツールと認められた用途](docs/OPEN_SOURCE_TOOLS.ja.md)

- [ユーザーマニュアル](docs/USER_MANUAL.ja.md)：インストール、モック、サンプル、GUI、テスト。
- [リファレンスマニュアル](docs/REFERENCE_MANUAL.ja.md)：Python の API、プロトコル、ロールバック、エラー、既知の問題。
- [用語集](docs/GLOSSARY.ja.md)と [FAQ](docs/FAQ.ja.md)。
- [計画書](docs/notes/plan.ja.md)：マイルストーン M0〜M7、完了条件、リスク、未決事項。
- [図](docs/diagrams/README.ja.md)：これらの文書の図の一覧。
- [貢献の手引き](CONTRIBUTING.ja.md)、[セキュリティポリシー](SECURITY.ja.md)、[行動規範](CODE_OF_CONDUCT.ja.md)、コーディングエージェントの規則 [CLAUDE.md](CLAUDE.ja.md) と [AGENTS.md](AGENTS.ja.md)。

## 由来

2026 年 12 月に新規に作成しました。

## kirimasim シリーズ

このリポジトリは kirimasim シリーズの一つです。リポジトリどうしの関係は [kirimasim の README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md#関連リポジトリ)に、互いにどの版で動かしたかは[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)にあります。

| リポジトリ | 内容 |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | SystemVerilog シミュレータ本体 |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | シミュレータ向けの IEEE 1800-2023 の適合テスト |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | シミュレータ向けの IEEE 1800.2-2020（UVM）の適合テスト |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | 検証計画からの回帰テストと Excel の報告書 |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | 文書にした方法での SystemVerilog シミュレータの速度比較 |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | 姉妹プロジェクトの SPICE 回路シミュレータ |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | kirimaspice とのミックスドシグナル・シミュレーションの VPI ブリッジ |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | FMI 3 の連成シミュレーションのマスター（このリポジトリ） |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | 実行できる例で kirimasim も確かめる LSI 検証のハンドブック |
| [kurochan001/slang](https://github.com/kurochan001/slang) | kirimasim がフロントエンドに使う slang のフォーク |

## ライセンス

kirimasim-fmi のライセンスは、kirimasim-ams と同じく LLVM 例外付きの Apache License 2.0（`Apache-2.0 WITH LLVM-exception`）です。[LICENSE](LICENSE) と、参照訳の [LICENSE.ja.md](LICENSE.ja.md) を見てください。追加インストールの GUI が使う PySide6 のライセンスは LGPL-3.0（または GPL）です。PySide6 は `gui` の追加インストールで別に入るもので、このリポジトリには含まれません。
