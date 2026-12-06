# 用語集

[English](GLOSSARY.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

kirimasim-fmi の [README](../README.ja.md)、[ユーザーマニュアル](USER_MANUAL.ja.md)、[リファレンスマニュアル](REFERENCE_MANUAL.ja.md)などの文書で使う用語と、ここでの意味です。2026-12-06 にマイルストーン M0 に合わせて書きました。FMI の用語は FMI 3.0.2 に従い、そこで定義されている用語には節の番号を添えます。実際の疑問は [FAQ](FAQ.ja.md) を見てください。

- [FMI](#fmi) · [ステップとイベント](#ステップとイベント) · [このプロジェクト](#このプロジェクト) · [関連するプロジェクト](#関連するプロジェクト)

## FMI

| 用語 | 意味 |
| --- | --- |
| <a id="fmi"></a>FMI | Functional Mock-up Interface。シミュレーションのモデルを FMU として受け渡すための、Modelica Association の規格。このプロジェクトは FMI 3.0.2 を対象にする |
| <a id="fmu"></a>FMU | Functional Mock-up Unit。モデル記述（`modelDescription.xml`）と、FMI の C の関数を実装したモデルのネイティブのコードを収めた ZIP ファイル |
| <a id="co-simulation"></a>Co-Simulation | FMU が自分のソルバーを持ち、インポーターはどこまで進めるかだけを伝える FMI のインターフェース。このプロジェクトが使う唯一のインターフェース |
| <a id="importer"></a>インポーター | FMU を読み込んで、その関数を呼ぶプログラム。kirimasim-fmi はインポーターで、kirimasim-ams M14〜M16 が FMU を作る |
| <a id="master"></a>マスター | 複数の FMU をまとめて進め、その間で値を受け渡すインポーター。ここでは、それを行う Python のクラスも指す |
| <a id="instance"></a>インスタンス | インスタンス化で作る、FMU の動いている写し一つ。一つの FMU から複数作れる |
| <a id="value-reference"></a>値の参照番号 | FMI の呼び出しで変数を指す番号（value reference）。モデル記述に書かれている |
| <a id="initialization-mode"></a>Initialization Mode | インスタンス化と最初のステップの間の状態。開始値とパラメータをここで設定する |
| <a id="event-mode"></a>Event Mode | FMU がイベントを処理する状態。離散変数が落ち着くまで更新する。まだ実装していない（M3） |
| <a id="step-mode"></a>Step Mode | `fmi3DoStep` で FMU を進める状態 |
| <a id="fmu-state"></a>FMU の状態 | インスタンスの内部状態の写し。あとで復元でき、バイト列にシリアライズできる。`canGetAndSetFMUState` を宣言した FMU だけが対応する |
| <a id="capability-flags"></a>能力フラグ | FMU が何に対応するかを示すモデル記述の属性。`canGetAndSetFMUState` や `mightReturnEarlyFromDoStep` など |

## ステップとイベント

| 用語 | 意味 |
| --- | --- |
| <a id="communication-point"></a>通信点 | マスターと FMU が値を受け渡す時刻。tₙ、tₙ₊₁ など |
| <a id="communication-step"></a>通信ステップ | ある通信点から次の通信点までの区間。その大きさ H が `communicationStepSize` で、FMI 3.0.2 は 0 より大きいことを求める |
| <a id="dostep"></a>DoStep | `fmi3DoStep`。インスタンスを通信点から通信ステップ一つ分進める呼び出し。ここでは RPC と `FmuInstance.do_step` も指す |
| <a id="early-return"></a>早期リターン | マスターが許したときに、イベントでステップの終わりより前に終わる `DoStep`。FMI 3.0.2 の 4.2 節 |
| <a id="lastsuccessfultime"></a>`lastSuccessfulTime` | `DoStep` でインスタンスが到達した時刻。早期リターンのあとはステップの終わりより前で、通信点と等しいこともある |
| <a id="event"></a>イベント | しきい値を横切るなど、何かが不連続に変わる時刻。FMU がマスターに知らせる |
| <a id="rollback"></a>ロールバック | ステップをやり直せるように、インスタンスを保存した FMU の状態に戻すこと |
| <a id="coordinated-rollback"></a>協調ロールバック | 複数のインスタンスを戻し、どれかのイベントのうち最も早いものに全部をそろえて止めること。[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#ロールバック) |
| <a id="zero-step"></a>大きさ 0 のステップ | `communicationStepSize` = 0 の `DoStep`。FMI 3.0.2 が禁じている。通信点でのイベントへのロールバックはこれを必要とするので、マスターはその代わりにステップを呼ばない |

## このプロジェクト

| 用語 | 意味 |
| --- | --- |
| <a id="backend"></a>バックエンド | マスターのために FMU のインスタンスを動かし、[プロトコル](REFERENCE_MANUAL.ja.md#プロトコル)に答えるサーバ。M0 のマスターが動かせるのはバックエンドだけ |
| <a id="mock-backend"></a>モックのバックエンド | `python -m kirimasim_fmi.mock`。小さなモデルを組み込んだ、開発とテストのためのバックエンド |
| <a id="protocol"></a>プロトコル | `fmi3_remote.proto`。FMI の関数を写した、このプロジェクトの gRPC のサービス |
| <a id="grpc"></a>gRPC と Protobuf | プロトコルが使う RPC の枠組みと、そのメッセージの形式 |
| <a id="instance-id"></a>`instance_id` | バックエンドがインスタンスに付ける文字列。以後のリクエストはどれもこれを指定する |
| <a id="extra"></a>追加インストール | 求めたときだけ pip が入れる、パッケージの任意の部分（extra）。`gui` と `test` |

## 関連するプロジェクト

| 用語 | 意味 |
| --- | --- |
| kirimasim | SystemVerilog シミュレータ（[リポジトリ](https://github.com/kurochan001/kirimasim)） |
| kirimaspice | SPICE シミュレータ（[リポジトリ](https://github.com/kurochan001/kirimaspice)） |
| kirimasim-ams | kirimasim と kirimaspice をつなぐブリッジ。その M14〜M16 が FMU を作る予定（[リポジトリ](https://github.com/kurochan001/kirimasim-ams)） |
| FMPy | FMU を扱う Python のライブラリ。M1 で FMU の読み込みに使う予定（[リポジトリ](https://github.com/CATIA-Systems/FMPy)） |
| fmusim | Modelica Association のコマンドラインのインポーター。独立した基準（[リポジトリ](https://github.com/modelica/fmusim)） |
| Reference FMUs | BouncingBall や Dahlquist など、Modelica Association の例の FMU（[リポジトリ](https://github.com/modelica/Reference-FMUs)） |
| SSP | System Structure and Parameterization。FMU の組み合わせを記述する規格。M7 で読み込む予定 |
