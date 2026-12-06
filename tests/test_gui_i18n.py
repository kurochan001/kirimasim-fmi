# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The GUI's languages: the table of Japanese texts and the choice of language.

Needs neither Qt nor matplotlib: the i18n module and the GUI's source are
read as they are.
"""

import ast
import re
import string
from pathlib import Path

import pytest

from kirimasim_fmi.gui import i18n

APP = Path(i18n.__file__).with_name("app.py")
JAPANESE_TEXT = re.compile(r"[぀-ヿ㐀-鿿＀-￯]")


@pytest.fixture
def language():
    """Sets the GUI's language for one test; English again after it"""
    yield i18n.set_language
    i18n.set_language("en")


def texts_given_to_tr():
    """The literal texts of the tr(...) calls in the GUI's source"""
    texts = set()
    for node in ast.walk(ast.parse(APP.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr":
            assert len(node.args) == 1 and isinstance(node.args[0], ast.Constant), \
                f"line {node.lineno}: tr takes one literal text"
            texts.add(node.args[0].value)
    return texts


def test_every_text_of_the_gui_has_japanese():
    # A text without an entry would be shown in English in the Japanese
    # window; an entry no tr call uses is left over from a changed text.
    texts = texts_given_to_tr()
    assert texts, "the GUI calls tr"
    assert sorted(texts - set(i18n.JAPANESE)) == []
    assert sorted(set(i18n.JAPANESE) - texts) == []


def test_the_gui_code_has_no_japanese_text():
    # Every Japanese text is in i18n.JAPANESE, so the English window has none.
    for number, line in enumerate(APP.read_text(encoding="utf-8").splitlines(), 1):
        assert not JAPANESE_TEXT.search(line), f"app.py:{number}: {line.strip()}"


def test_translations_keep_their_values():
    def names(text):
        return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name is not None)

    for english, japanese in i18n.JAPANESE.items():
        assert names(japanese) == names(english), english
        assert JAPANESE_TEXT.search(japanese), english


def test_tr_follows_the_language(language):
    assert i18n.language() == "en"
    assert i18n.tr("Start") == "Start"
    language("ja")
    assert i18n.language() == "ja"
    assert i18n.tr("Start") == "開始"
    assert i18n.tr("Connecting to {address}").format(address="127.0.0.1:1") == "接続中: 127.0.0.1:1"
    assert i18n.tr("No such text") == "No such text"
    language("en")
    assert i18n.tr("Start") == "Start"


def test_set_language_refuses_an_unknown_language(language):
    with pytest.raises(ValueError, match="unknown language 'fr'"):
        i18n.set_language("fr")
    assert i18n.language() == "en"


@pytest.mark.parametrize("name, expected", [
    ("ja_JP", "ja"), ("ja", "ja"), ("ja-JP", "ja"), ("JA_jp", "ja"),
    ("en_US", "en"), ("de_DE", "en"), ("C", "en"), ("", "en"), ("jv_ID", "en"),
])
def test_language_of_locale(name, expected):
    assert i18n.language_of_locale(name) == expected
