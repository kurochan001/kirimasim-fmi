# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""A mock FMU backend for development and tests: python -m kirimasim_fmi.mock."""

from .server import (
    DEFAULT_HOST,
    MockFmi3RemoteServicer,
    MockFmuState,
    StateError,
    create_server,
    is_loopback,
    main,
    serve,
    warn_if_exposed,
)

__all__ = ['DEFAULT_HOST', 'MockFmi3RemoteServicer', 'MockFmuState', 'StateError',
           'create_server', 'is_loopback', 'main', 'serve', 'warn_if_exposed']
