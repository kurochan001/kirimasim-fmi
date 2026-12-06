# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The GUI, installed with the gui extra: pip install 'kirimasim-fmi[gui]'."""


def main():
    """Entry point of kirimasim-fmi-gui"""
    try:
        from .app import main as app_main
    except ImportError as e:
        if (e.name or "").split(".")[0] in ("PySide6", "matplotlib"):
            raise SystemExit(f"The GUI needs the gui extra: pip install 'kirimasim-fmi[gui]' ({e})") from None
        raise
    app_main()
