# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Fixtures: the mock backend, in this process, on a free port of 127.0.0.1."""

import pytest

from kirimasim_fmi.mock import MockFmi3RemoteServicer, create_server


@pytest.fixture
def start_mock():
    """Start a mock; returns (address, servicer). Stopped after the test."""
    servers = []

    def start(servicer=None, **options):
        servicer = servicer or MockFmi3RemoteServicer(**options)
        server, port = create_server(servicer, "127.0.0.1", 0)
        server.start()
        servers.append(server)
        return f"127.0.0.1:{port}", servicer

    yield start
    for server in servers:
        server.stop(None)


@pytest.fixture
def mock_address(start_mock):
    """A mock without events, as python -m kirimasim_fmi.mock"""
    return start_mock()[0]


@pytest.fixture
def event_mock_address(start_mock):
    """A mock with events at 2.5, 5.0 and 7.5, as python -m kirimasim_fmi.mock --events"""
    return start_mock(enable_events=True)[0]
