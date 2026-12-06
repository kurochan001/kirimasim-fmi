# kirimasim-fmi リファレンスマニュアル

[English](REFERENCE_MANUAL.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

2026-12-06 にマイルストーン M0 に合わせて書きました。今のコードを説明します。後のマイルストーンで変わることは[計画書](notes/plan.ja.md)にあります。用語は[用語集](GLOSSARY.ja.md)にあります。

## 目次

- [パッケージ](#パッケージ)
- [`FmuInstance`](#fmuinstance)
- [`MultiSimulation`](#multisimulation)
- [ステータスコードとエラー](#ステータスコードとエラー)
- [ロールバック](#ロールバック)
- [プロトコル](#プロトコル)
- [モックのバックエンド](#モックのバックエンド)
- [GUI](#gui)
- [既知の問題](#既知の問題)

## パッケージ

| 名前 | 内容 |
| --- | --- |
| `kirimasim_fmi.FmuInstance` | バックエンドのサーバ上の FMU のインスタンス一つ |
| `kirimasim_fmi.MultiSimulation` | まとめて進める複数の `FmuInstance` |
| `kirimasim_fmi.FmuStepResult` | `MultiSimulation` の中の一つのインスタンスのステップの結果 |
| `kirimasim_fmi.Fmi3Status` | FMI のステータスコード。`IntEnum` |
| `kirimasim_fmi.Fmi3Exception` | `ERROR` と `FATAL` のときに送出する例外 |
| `kirimasim_fmi.mock` | [モックのバックエンド](#モックのバックエンド) |
| `kirimasim_fmi.gui` | [GUI](#gui)。`gui` の追加インストールで入る |
| `kirimasim_fmi.proto` | パッケージのビルドのときに `fmi3_remote.proto` から生成するコード |

ログは標準の `logging` モジュールに、モジュール名（`kirimasim_fmi.fmu_instance` など）で出します。パッケージはハンドラを設定しません。

M0 での各部分のつながりは次のとおりです。

![kirimasim_fmi パッケージは Python のプロセスで動く。サンプル、GUI、スクリプトは FmuInstance を直接、または複数のインスタンスを進める MultiSimulation を通して使う。FmuInstance は、instance_id を指定した gRPC のリクエストを TLS なしでバックエンドのサーバに送り、base.status と値を受け取る。M0 のバックエンドはモックで、インスタンスごとに小さなモデルを一つ持つ。予定：M1 でサーバなしに FMU ファイルを読み込み、M4 で FMU ごとに別のプロセスで動かす。](diagrams/architecture.ja.svg)

## `FmuInstance`

`FmuInstance(server_address, instance_name="fmu_instance", instantiation_token="", resource_path="", visible=False, logging_on=True, extra_options=None)` は、インスタンス一つ分の設定を持ちます。`server_address` は `localhost:50051` のような gRPC の接続先です。`extra_options` は文字列の辞書で、そのままバックエンドに渡します。メソッドを呼ぶまでは何も送りません。

| メソッド | RPC | 戻り値、または動作 |
| --- | --- | --- |
| `connect()` | — | 暗号化なしの gRPC チャネルを開く。2 回目の呼び出しは警告をログに出すだけ |
| `disconnect()` | — | チャネルを閉じる |
| `instantiate_co_simulation()` | `InstantiateCoSimulation` | バックエンドが決めた `instance_id`。`instance_id` 属性にも保持する |
| `setup_experiment(start_time=0.0, stop_time=None, tolerance=None)` | `SetupExperiment` | `None` は「指定なし」 |
| `enter_initialization_mode()`、`exit_initialization_mode()` | 同名 | |
| `do_step(current_time, step_size, no_set_fmu_state_prior_to_current_point=True, no_set_fmu_state_prior_to_step=False, early_return_allowed=False)` | `DoStep` | `(status, event_encountered, terminate_simulation, early_return, last_successful_time)` |
| `set_real(value_refs, values)`、`get_real(value_refs)` | `SetReal`、`GetReal` | Float64 の値。`value_refs` の順 |
| `set_int32(...)`、`get_int32(...)` | `SetInt32`、`GetInt32` | Int32 の値 |
| `set_boolean(...)`、`get_boolean(...)` | `SetBoolean`、`GetBoolean` | Boolean の値 |
| `get_state()` | `GetState` | シリアライズした状態。`bytes` |
| `set_state(serialized_state)` | `SetState` | `get_state()` の状態を復元する |
| `terminate()`、`reset()` | `Terminate`、`Reset` | |
| `free_instance()` | `FreeInstance` | `instance_id` を `None` にする。インスタンスがなければ何もしない |

- チャネルやインスタンスが要るメソッドは、それがないと `RuntimeError` を送出します。設定のメソッドは、`value_refs` と `values` の長さが違うと `ValueError` を送出します。
- コンテキストマネージャとして `with FmuInstance(...) as fmu:` と使うと、入るときに接続し、出るときにインスタンスがあれば解放して切断します。解放中のエラーはログに出し、送出しません。

サンプルは、次の順にメソッドを呼びます。

![FmuInstance 一つの呼び出しの順：connect。instantiate_co_simulation でインスタンスは Instantiated になる。setup_experiment と、開始値の設定。enter_initialization_mode で Initialization Mode に、exit_initialization_mode で Step Mode になり、do_step、値の取得と設定、get_state と set_state をくり返す。terminate で Terminated になる。free_instance、disconnect。connect と disconnect 以外は、同じ名前の RPC を送る。](diagrams/instance-lifecycle.ja.svg)

## `MultiSimulation`

`MultiSimulation(max_workers=None)` は、インスタンスを名前で持ち、今の通信点を `current_time` に持ちます。`max_workers` は並列のステップのスレッド数の上限で、既定はインスタンスごとに一つです。

| メソッド | 動作 |
| --- | --- |
| `add_fmu(name, fmu)`、`remove_fmu(name)` | インスタンスを足す、取り除く。名前が重なると `ValueError` |
| `initialize_all(start_time=0.0, stop_time=10.0, tolerance=1e-6)` | `instance_id` のないインスタンスを接続してインスタンス化し、実験条件を設定して Initialization Mode に入って出る。エラーはその場で送出する。`current_time` を `start_time` にする |
| `do_step_parallel(step_size, early_return_allowed=False)` | 全インスタンスの `do_step` を、`current_time` から、スレッドで同時に呼ぶ |
| `do_step_sequential(step_size, early_return_allowed=False)` | 同じことを、一つずつ順に行う |
| `do_step_with_rollback(step_size)` | 協調[ロールバック](#ロールバック)付きの並列のステップ。`(results, had_rollback)` を返す |
| `check_results(results)` | `(has_errors, should_terminate, has_events)`。どれかの結果がそうなら、それぞれ真 |
| `save_all_states()`、`restore_all_states(states)` | 全インスタンスの `get_state` と `set_state`。名前で対応させる |
| `terminate_all()`、`cleanup_all()` | 全インスタンスを終了する、または解放して切断する。エラーはログに出し、残りを続ける。`cleanup_all` は、解放に失敗したインスタンスも切断する |

ステップのメソッドは、インスタンスごとに一つの `FmuStepResult` を、終わった順に返します。項目は `fmu_name`、`status`、`event_encountered`、`terminate_simulation`、`early_return`、`last_successful_time`、`error` です。一つのインスタンスのステップで例外が起きても、ほかは止まりません。その結果は、ステータスが `ERROR`、`error` にその例外、時刻が `current_time` になります。`current_time` は、どのインスタンスも早期リターンしなかったときだけ `step_size` 進みます。

## ステータスコードとエラー

2 種類の失敗を分けています。

- **gRPC のエラー**は、呼び出しそのものの失敗です。サーバがない、接続が切れた、時間切れなどです。スタブが `grpc.RpcError` を送出し、`FmuInstance` はそれを捕まえません。
- **FMI のステータス**は、届いた呼び出しへのバックエンドの答えです。どのレスポンスにも `base.status` と `base.status_msg` があります。`ERROR` と `FATAL` は `Fmi3Exception` を送出し、その `status` と `message` がステータスと `"<RPC>: <status_msg>"` です。`WARNING` はログに出します。ただし `do_step` はそれを返します。`OK` と `DISCARD` は何も言わずに通します。ただし `do_step` はそれを返します。

ステータスごと、また呼び出しが失敗したときの扱いは次のとおりです。

| ステータスや失敗 | `do_step` から | ほかのメソッドから | `MultiSimulation` のステップの結果 |
| --- | --- | --- | --- |
| `OK` | 返す | 何もせずに通す | `status` は `OK` |
| `WARNING` | 返す。ログには出さない | 警告としてログに出す | `status` は `WARNING`。`check_results` ではエラーでない |
| `DISCARD` | 返す | 何もせずに通す | `status` は `DISCARD`。`check_results` ではエラーでない |
| `ERROR`、`FATAL` | `Fmi3Exception` を送出する | `Fmi3Exception` を送出する | `status` は `FATAL` でも `ERROR`。例外は `error` に入る |
| gRPC の失敗 | `grpc.RpcError` を送出する | `grpc.RpcError` を送出する | `status` は `ERROR`。例外は `error` に入る |

## ロールバック

`do_step_with_rollback(H)` は全インスタンスを `current_time`（tₙ）から H だけ進め、どれかが早期リターンしたら、全部を最も早いイベントの時刻にそろえます。

1. 全インスタンスの状態を `get_state` で保存する。失敗したら送出する。
2. 早期リターンを許して、全インスタンスを並列に H だけ進める。
3. どのインスタンスも早期リターンしなければ、結果を返す。`current_time` は tₙ + H。
4. そうでなければ、早期リターンしたインスタンスの `last_successful_time` のうち最小のものを t* とする。
5. 全インスタンスを保存した状態に戻す。どれかの復元に失敗したら `RuntimeError` を送出する。
6. H′ = t* − tₙ とする。H′ ≤ 0 なら、ステップを呼ばない。`current_time` を t* にし、結果なしで返す。FMI 3.0.2 は `communicationStepSize` > 0 を求め、FMU は通信点そのもので早期リターンすることがあるので、H′ は 0 になりえます。大きさ 0 のステップは小さなステップではなく、禁じられた呼び出しです。
7. そうでなければ、早期リターンを許さずに全インスタンスを並列に H′ だけ進め、`current_time` を t* にし、その結果を返す。

![3 つのインスタンスが tₙ から始まる。手順 1〜3：すべての状態を保存し、早期リターンを許して全インスタンスを H だけ進める。A は tₙ + H に達し、B は t* で、C はそれより遅い t′ で早期リターンする。手順 4〜5：B も含め、全インスタンスを tₙ に戻す。手順 7：早期リターンを許さずに全インスタンスを H′ = t* − tₙ だけ進め、current_time は t* になる。手順 6：H′ ≤ 0 なら、ステップは呼ばない。](diagrams/coordinated-rollback.ja.svg)

場合ごとの呼び出しと戻り値は次のとおりです。

| 場合 | 各インスタンスへの呼び出し | `results` | `had_rollback` | 終わったあとの `current_time` |
| --- | --- | --- | --- | --- |
| どのインスタンスも早期リターンしない | `GetState`、H の `DoStep` | H のステップの結果 | `False` | tₙ + H |
| 最も早い早期リターンが t* > tₙ | `GetState`、H の `DoStep`、`SetState`、H′ の `DoStep` | H′ のステップの結果 | `True` | t* |
| 最も早い早期リターンが t* ≤ tₙ | `GetState`、H の `DoStep`、`SetState` | 空 | `True` | t* |

インスタンス一つのサンプル `examples/rollback_simulation.py` は、手順 6 も含めて同じ手順を手で書いています。

## プロトコル

`proto/kirimasim_fmi/proto/fmi3_remote.proto` が、パッケージ `fmi3remote` とサービス `Fmi3Remote` を定めます。各 RPC は FMI の関数一つを写し、その引数と結果を protobuf のメッセージにしています。

| RPC | `instance_id` 以外のリクエストの項目 | `base` 以外のレスポンスの項目 |
| --- | --- | --- |
| `InstantiateCoSimulation` | `instance_name`、`instantiation_token`、`resource_path`、`visible`、`logging_on`、`extra_options`（`instance_id` はない） | `instance_id` |
| `SetupExperiment` | `tolerance_defined`、`tolerance`、`start_time`、`stop_time_defined`、`stop_time` | |
| `EnterInitializationMode`、`ExitInitializationMode`、`Terminate`、`Reset`、`FreeInstance` | | |
| `DoStep` | `current_communication_point`、`communication_step_size`、`no_set_fmu_state_prior_to_current_point`、`no_set_fmu_state_prior_to_step`、`early_return_allowed` | `event_encountered`、`terminate_simulation`、`early_return`、`last_successful_time` |
| `SetReal`、`SetInt32`、`SetBoolean` | `value_refs`（uint32）と、同じ長さの `values` | |
| `GetReal`、`GetInt32`、`GetBoolean` | `value_refs` | `values`。同じ順 |
| `GetState` | | `serialized_state`。バイト列にした状態 |
| `SetState` | `serialized_state` | |

- `base` は `BaseResponse` で、`status` と `status_msg` を持ちます。`status` は `Fmi3Status` で、値 0〜4 が `OK`、`WARNING`、`DISCARD`、`ERROR`、`FATAL` です。`status_msg` は自由な文です。
- バックエンドはいくつでもインスタンスを持てます。`InstantiateCoSimulation` がバックエンドの決めた文字列 `instance_id` を返し、以後のリクエストはどれもそれを指定します。
- `GetState` は FMI の `fmi3GetFMUState` と `fmi3SerializeFMUState` を続けて呼ぶことに、`SetState` は `fmi3DeserializeFMUState` と `fmi3SetFMUState` を続けて呼ぶことに当たります。バイト列はバックエンド独自の形式で、マスターは中身を読みません。
- `extra_options` は、モデル名などバックエンドごとの設定を文字列で運びます。
- プロトコルにはまだ FMI 2 の名前と呼び出しが残っています。[既知の問題](#既知の問題)に挙げています。M4 で FMI 3.0.2 の用語に書き直します。

## モックのバックエンド

`python -m kirimasim_fmi.mock` は、開発とテストのためのバックエンドを起動します。各インスタンスは小さなモデルです。

| 値の参照番号 | 型 | 値 |
| --- | --- | --- |
| 0 | Float64 | 時刻 t |
| 1 | Float64 | t² |
| 10 | Int32 | 進めたステップの数 |
| 20 | Boolean | t > 0 かどうか |

- 大きさ h の `DoStep` は t を h 進め、4 つの値を書き直します。`Set*` はどの値の参照番号にも書けますが、0、1、10、20 は次のステップで書き直されます。知らない参照番号の `Get*` は 0 か偽を返します。`value_refs` と `values` の長さが違う `Set*` には `ERROR` を返し、何も書きません。
- `SetupExperiment` は t を開始時刻にします。`terminate_simulation` は、t が終了時刻（指定がなければ 10.0）に達すると真になります。
- 知らない `instance_id` のリクエストには `ERROR` を返します。ただし `FreeInstance` には `WARNING` を返します。
- `--events` を付けると、早期リターンを許した `DoStep` の区間 (t, t + h] にイベントの時刻があれば、その中で最も早い時刻（時刻を与えた順によらない）で早期リターンします。`event_encountered` と `early_return` が真になります。FMI 3.0.2 では `lastSuccessfulTime` が `fmi3DoStep` から戻るときの FMU の内部時刻なので、インスタンスはその時刻まで進んで止まります。通信点そのもののイベントでは、元の時刻にとどまります。
- 状態は UTF-8 の JSON のオブジェクトで、キーはちょうど `current_time`、`step_count`、`real_vars`、`int32_vars`、`boolean_vars` です。3 つの表は、10 進の文字列で書いた値の参照番号から値への対応です。`SetState` は何かを変える前に状態全体を確かめ、壊れた JSON、足りないキーや余分なキー、型の違う値や範囲外の値、uint32 でない参照番号には、メッセージ付きで `ERROR` を返します。モックは pickle を使いません。

| オプション | 意味 |
| --- | --- |
| `--host HOST` | 待ち受けるアドレス。既定は `127.0.0.1`。ループバックでないアドレスは警告をログに出す（[セキュリティ](../SECURITY.ja.md)） |
| `--port PORT` | ポート。既定は 50051。0 なら空いているポートを選び、ログに出す。使用中のポートはエラーにする。モックは gRPC が既定で有効にする `SO_REUSEPORT` を切る。有効なままだと、2 つ目のモックがポートを共有してしまう |
| `--events` | イベントを有効にする |
| `--event-times T1,T2,...` | イベントの時刻。既定は 2.5、5.0、7.5 |
| `--event-at-current-point` | テスト用の設定。通信点そのもののイベントも [t, t + h] で報告し、`last_successful_time` が通信点と等しくなりうるようにする。このとき各イベントはインスタンスごとに一度だけ報告し、状態を戻しても再び報告しない |
| `--debug` | 呼び出しごとにログを出す |

Python からは、`kirimasim_fmi.mock.create_server(servicer, host, port)` が、待ち受けを設定しただけでまだ起動していない `grpc.Server` とそのポートを返し（待ち受けられなければ `RuntimeError` を送出し）、`MockFmi3RemoteServicer(enable_events, event_times, event_at_current_point)` がサービスです。テストはこれらを使います。

## GUI

`kirimasim-fmi-gui` は、バックエンドに対してインスタンス一つを動かすウィンドウを開きます。左側で、サーバのアドレス、インスタンス名、開始時刻と終了時刻、ステップの大きさ、許容誤差を設定します。ステップの大きさは 0 より大きくなければなりません。通信点は開始時刻にステップの大きさの整数倍を足した時刻で、最後のステップは終了時刻で終わります。ステップの大きさで区間が割り切れなければ最後のステップは短くなり、終了時刻を越えるステップはありません。早期リターンを許さずに進め、各ステップのあとに値の参照番号 0 と 1（Float64）、10（Int32）、20（Boolean）を読み、表に出してプロットします。エラーが起きると実行を止め、バックエンドのインスタンスを解放します。実行中にウィンドウを閉じたときも、そのステップのあとで実行を止め、インスタンスを解放します。表示は英語で、`--lang ja` を付けると日本語になります。`--lang` がなければ、システムのロケール（`QLocale.system()`）が日本語のときは日本語、それ以外は英語です。`--lang` と `--help` 以外の引数は、`-style` のように Qt に渡します。日本語の文は `kirimasim_fmi.gui.i18n` に、コードに書いた英語の文を見出しにして入っており、ウィンドウが出す文にすべて日本語があることを `tests/test_gui_i18n.py` が確かめます。Qt の高 DPI のスケーリングを `QT_ENABLE_HIGHDPI_SCALING`、`QT_SCALE_FACTOR`、`QT_FONT_DPI`、`QT_AUTO_SCREEN_SCALE_FACTOR`、`XCURSOR_SIZE` で切りますが、それぞれ設定されていないときだけ設定するので、拡大の要る画面では `QT_SCALE_FACTOR=2` のように自分で設定できます。`gui` の追加インストールが要ります。ないときは、コマンドがそう言って終わります。

## 既知の問題

番号は計画書の[出発点のコードの問題の表](notes/plan.ja.md#出発点)のものです。

| # | 問題 | 直すところ |
| --- | --- | --- |
| 1 | FMU ファイルを読み込めない。動かせるのはバックエンドのサーバだけ | M1 |
| 2 | プロトコルに FMI 2 が混ざっている。`SetupExperiment` は FMI 2 の関数（FMI 3 では実験条件を `fmi3EnterInitializationMode` に渡す）、変数型が `Real`、`DoStep` の戻り値が `event_encountered`（FMI 3.0.2 では `eventHandlingNeeded`）、`fmi3DoStep` のフラグは一つなのに `noSetFMUStatePrior…` が二つ、Event Mode の呼び出しがない | M4 |
| 3 | `MultiSimulation` はインスタンスの間で値を受け渡さない。接続がない | M2 |
| 5 | ロールバックで全インスタンスを戻す。すでに t* にいるインスタンスも戻す。並列のステップは一つのプロセスのスレッドで動くが、FMI 3.0.2 が別々のインスタンスの関数を並列に呼べるとしているのは、別のプロセスから呼ぶ場合だけ | M3 と M4 |
| — | ロールバックの結果は、早期リターンを許さずにやり直したステップのもの。最初の試みでイベントに会ったかどうかはログにしか残らない | M3 |

計画書の問題 4、ロールバックのあとの大きさ 0 の `DoStep` は、M0 で `MultiSimulation` と `examples/rollback_simulation.py` の両方を直しました（[ロールバック](#ロールバック)の手順 6）。
