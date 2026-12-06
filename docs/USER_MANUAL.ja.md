# kirimasim-fmi ユーザーマニュアル

[English](USER_MANUAL.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

2026-12-06 にマイルストーン M0 に合わせて書きました。M0 の kirimasim-fmi は、バックエンドのサーバ上の FMU のインスタンスを動かします。FMU ファイルはまだ読み込めません（M1）。ここに書くことは、どれもモックのバックエンドに対して動きます。各コマンドとクラスの詳細は[リファレンスマニュアル](REFERENCE_MANUAL.ja.md)にあります。

## 目次

- [必要なもの](#必要なもの)
- [インストール](#インストール)
- [モックのバックエンドを起動する](#モックのバックエンドを起動する)
- [サンプルを動かす](#サンプルを動かす)
- [Python から使う](#python-から使う)
- [GUI を使う](#gui-を使う)
- [テストを走らせる](#テストを走らせる)
- [困ったとき](#困ったとき)
- [問題の報告](#問題の報告)

## 必要なもの

- Python 3.10 以上。CI は Ubuntu 24.04 x86-64 と macOS 26 arm64 で Python 3.10 と 3.15 を動かします。2026-12-06 には macOS 27.2.1 arm64 の Python 3.14.7 でもテストが通りました。Windows は試していません。
- pip。grpcio と protobuf を入れ、GUI には PySide6 と matplotlib を入れます。
- protoc は要りません。インストールのときに gRPC のコードを生成します。

## インストール

まだリリースがないので、チェックアウトから仮想環境にインストールします。

```sh
git clone https://github.com/kurochan001/kirimasim-fmi.git
cd kirimasim-fmi
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[gui,test]'
```

追加インストールは任意です。`gui` は GUI を、`test` は pytest を足します。`pip install -e .` ならマスターとモックだけが入ります。`-e`（編集可能）でインストールすると、入れ直さずにコードを変えられます。`proto/` を変えたら、同じ `pip install` をもう一度実行します。

## モックのバックエンドを起動する

```sh
python -m kirimasim_fmi.mock            # イベントなし
python -m kirimasim_fmi.mock --events   # t = 2.5、5.0、7.5 で早期リターン
```

モックは `127.0.0.1:50051` で待ち受け、作ったインスタンスをログに出します。止めるには Ctrl-C を押します。`--port` でポートを、`--event-times 1.0,4.0` でイベントの時刻を変え、`--debug` で呼び出しをすべてログに出します。`--host` でアドレスを変えられますが、先に[セキュリティポリシー](../SECURITY.ja.md)を読んでください。モックには認証がありません。

## サンプルを動かす

どのサンプルも `localhost:50051` に接続します。`--address HOST:PORT` でほかに接続します。

| コマンド | `--events` が要るか | 示すこと |
| --- | --- | --- |
| `python examples/simple_simulation.py` | 要らない | インスタンス一つのライフサイクル、変数の設定と読み出し、t = 10 まで 0.1 ずつのステップ |
| `python examples/simple_simulation.py --context` | 要らない | 同じことをコンテキストマネージャで。最後にインスタンスを解放する |
| `python examples/rollback_simulation.py` | 要る | 状態の保存、早期リターン、復元、イベントまでのステップのやり直し |
| `python examples/rollback_simulation.py --state-demo` | 要らない | 状態を保存し、進め、復元する |
| `python examples/parallel_simulation.py` | 要らない | 4 つのインスタンスをスレッドで、次に一つずつ進め、時間を比べる |
| `python examples/parallel_simulation.py --simple` | 要らない | 3 つのインスタンスをスレッドで進める |
| `python examples/parallel_rollback_simulation.py` | 要る | 3 つのインスタンス。イベントごとに協調ロールバック |
| `python examples/parallel_rollback_simulation.py --manual` | 要らない | 2 つのインスタンスの状態を手で保存し、復元する |

`--events` を付けたモックでは、`rollback_simulation.py` と `parallel_rollback_simulation.py` はどちらもロールバックを 3 回報告し、t = 10 で終わります。

## Python から使う

```python
from kirimasim_fmi import FmuInstance

with FmuInstance(server_address="localhost:50051", instance_name="demo") as fmu:
    fmu.instantiate_co_simulation()
    fmu.setup_experiment(start_time=0.0, stop_time=1.0)
    fmu.enter_initialization_mode()
    fmu.exit_initialization_mode()
    t = 0.0
    while t < 1.0:
        status, event, terminate, early, last = fmu.do_step(t, 0.25)
        t += 0.25
        print(t, fmu.get_real([0, 1]))   # モックの t と t²
    fmu.terminate()
```

呼び出しと、それが送る RPC、呼び出しのあとの FMI の状態は次のとおりです。

![FmuInstance 一つの呼び出しの順：connect。instantiate_co_simulation でインスタンスは Instantiated になる。setup_experiment と、開始値の設定。enter_initialization_mode で Initialization Mode に、exit_initialization_mode で Step Mode になり、do_step、値の取得と設定、get_state と set_state をくり返す。terminate で Terminated になる。free_instance、disconnect。connect と disconnect 以外は、同じ名前の RPC を送る。](diagrams/instance-lifecycle.ja.svg)

インスタンスが複数なら、並列のサンプルのように、それぞれを `MultiSimulation` に足して `initialize_all` を呼び、ループで `do_step_parallel` か `do_step_with_rollback` を呼びます。バックエンドからのエラーは `Fmi3Exception` を、サーバがないときは `grpc.RpcError` を送出します（[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#ステータスコードとエラー)）。

## GUI を使う

`gui` の追加インストールを入れ、モックを起動しておいてから：

```sh
kirimasim-fmi-gui
```

左側でサーバのアドレスを確かめ、時刻とステップの大きさを設定し、開始のボタンを押します。表には最新の値が、プロットには上に Float64 の値、下にそれ以外が出ます。停止のボタンで実行を終え、クリアのボタンでプロットとログを空にします。

ウィンドウの表示は英語で、システムのロケールが日本語なら日本語になります。選ぶときは、`kirimasim-fmi-gui --lang ja` のように `--lang en` か `--lang ja` を付けます。

## テストを走らせる

```sh
pytest
```

テストは `127.0.0.1` の空いているポートに自分でモックを起動するので、モックを動かしておく必要はありません。4 本のサンプルをすべてのモードで動かし、その結果を確かめ、ロールバックのあとに大きさ 0 のステップがないこと、サンプルと GUI が終了時刻を越えてステップしないこと、モックが早期リターンでイベントの時刻に止まり、壊れた状態を断り、既定で `127.0.0.1` で待ち受け、使用中のポートを断ること、GUI がウィンドウを作ってシミュレーションを動かせることを確かめます。`gui` の追加インストールがなければ、GUI のテストは飛ばします。画面のない Linux では `QT_QPA_PLATFORM=offscreen` を付けて走らせます。

## 困ったとき

| 症状 | 原因と対処 |
| --- | --- |
| `ModuleNotFoundError: No module named 'kirimasim_fmi.proto.fmi3_remote_pb2'` | 生成したコードがない。パッケージをインストールしていないか、インストールせずにチェックアウトを使っている。`pip install -e .` を実行する |
| `StatusCode.UNAVAILABLE` の `grpc.RpcError` | そのアドレスにバックエンドがいない。モックを起動するか、`--address` を確かめる |
| モックの起動時に `Could not listen on 127.0.0.1:50051; is the port in use?` と出る | ほかのプログラム（たいていは先に起動したモック）がそのポートで待ち受けている。それを止めるか、このモックに別の `--port` を与える |
| `Fmi3Exception: FMI Error [ERROR]: …: Invalid instance` | インスタンスを解放したか、モックを起動し直した。インスタンス化し直す |
| `The GUI needs the gui extra` | `pip install -e '.[gui]'` を実行する |
| PySide6 を読み込むときに `ImportError: libEGL.so.1: cannot open shared object file` と出る | Qt の GUI のライブラリは EGL のライブラリを必要とするが、最小構成の Linux には入っていないことがある。Debian や Ubuntu では `sudo apt-get install libegl1` を実行する |
| Qt がプラットフォームのプラグイン `xcb` を読み込めない | 画面のないマシンでは `QT_QPA_PLATFORM=offscreen` を設定する（テストだけ） |

## 問題の報告

[CONTRIBUTING](../CONTRIBUTING.ja.md) のとおり、[不具合の報告のフォーム](https://github.com/kurochan001/kirimasim-fmi/issues/new/choose)を使ってください。コマンド、バックエンドとそのオプション、版、期待したこと、ログを添えます。脆弱性は[セキュリティポリシー](../SECURITY.ja.md)のとおり、非公開で報告してください。
