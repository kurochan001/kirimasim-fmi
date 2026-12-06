# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The languages of the GUI: English, the text written in the code, and Japanese

tr(text) gives text in the current language. The English text is the key of
JAPANESE, so a text without an entry there is shown in English. A text with
values names them, such as "Connecting to {address}", and the caller fills
them in with str.format after tr.

This module does not import Qt, so that it can be tested without it.
"""

LANGUAGES = ("en", "ja")

JAPANESE = {
    # The window
    "Control panel": "コントロールパネル",
    "Connection": "接続設定",
    "Server address:": "サーバーアドレス:",
    "Instance name:": "インスタンス名:",
    "Simulation": "シミュレーション設定",
    "Start time [s]:": "開始時刻 [s]:",
    "Stop time [s]:": "終了時刻 [s]:",
    "Step size [s]:": "ステップサイズ [s]:",
    "Tolerance:": "許容誤差:",
    "Start": "開始",
    "Stop": "停止",
    "Clear": "クリア",
    "Variables": "変数モニター",
    "Name": "変数名",
    "Value": "値",
    "Live plot": "リアルタイムプロット",
    "Log": "ログ",
    # The status bar
    "Ready": "準備完了",
    "Running...": "シミュレーション実行中...",
    "Stopping...": "停止処理中...",
    "Error": "エラー",
    # The log and the result of a run
    "Simulation started": "シミュレーション開始",
    "Starting the simulation...": "シミュレーション開始...",
    "The step size must be greater than 0": "ステップサイズは 0 より大きくしてください",
    "Connecting to {address}": "接続中: {address}",
    "Connected": "接続成功",
    "Initialized": "初期化完了",
    "The FMU asked to terminate": "シミュレーション終了要求",
    "Simulation finished ({steps} steps)": "シミュレーション完了 ({steps} steps)",
    "Simulation stopped": "シミュレーション中断",
    "Error: {error}": "エラー: {error}",
    "Cannot free the instance: {error}": "インスタンスを解放できません: {error}",
    "Stop requested": "停止要求送信",
    "Display cleared": "表示をクリアしました",
}

_language = "en"


def set_language(language: str) -> None:
    """Make language, one of LANGUAGES, the language of tr"""
    global _language
    if language not in LANGUAGES:
        raise ValueError(f"unknown language {language!r}; use one of {', '.join(LANGUAGES)}")
    _language = language


def language() -> str:
    """The current language"""
    return _language


def tr(text: str) -> str:
    """text, given in English, in the current language"""
    if _language == "ja":
        return JAPANESE.get(text, text)
    return text


def language_of_locale(name: str) -> str:
    """The language for a locale name such as "ja_JP": Japanese for Japanese, English otherwise"""
    return "ja" if name.replace("-", "_").split("_")[0].lower() == "ja" else "en"
