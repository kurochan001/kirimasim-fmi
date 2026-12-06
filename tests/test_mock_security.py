# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""The mock restores states without pickle, rejects broken ones, listens on 127.0.0.1,
and does not share a port in use."""

import ast
import inspect
import json
import logging
import pickle
import re
import subprocess
import sys
from pathlib import Path

import pytest

import kirimasim_fmi.mock.server as mock_server
from kirimasim_fmi import Fmi3Exception, Fmi3Status, FmuInstance
from kirimasim_fmi.mock import MockFmi3RemoteServicer, create_server, is_loopback, serve, warn_if_exposed

STATE_KEYS = {"current_time", "step_count", "real_vars", "int32_vars", "boolean_vars"}


def test_mock_does_not_import_pickle():
    tree = ast.parse(Path(mock_server.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported.isdisjoint({"pickle", "_pickle", "cPickle", "dill", "marshal", "shelve"}), imported


@pytest.fixture
def fmu(mock_address):
    fmu = FmuInstance(server_address=mock_address, logging_on=False)
    fmu.connect()
    fmu.instantiate_co_simulation()
    fmu.set_real([0, 1], [1.5, 2.5])
    fmu.set_int32([10], [-7])
    fmu.set_boolean([20], [True])
    yield fmu
    fmu.free_instance()
    fmu.disconnect()


def test_state_is_json(fmu):
    state = json.loads(fmu.get_state().decode("utf-8"))
    assert set(state) == STATE_KEYS
    assert state["real_vars"] == {"0": 1.5, "1": 2.5}
    assert state["int32_vars"] == {"10": -7}
    assert state["boolean_vars"] == {"20": True}


def test_state_round_trip(fmu):
    saved = fmu.get_state()
    fmu.do_step(0.0, 1.0)
    fmu.set_real([3], [9.0])
    fmu.set_state(saved)
    assert fmu.get_real([0, 1, 3]) == [1.5, 2.5, 0.0]
    assert fmu.get_int32([10]) == [-7]
    assert fmu.get_boolean([20]) == [True]
    assert fmu.get_state() == saved


def edited(state, **changes):
    state = json.loads(state)
    state.update(changes)
    return json.dumps(state).encode("utf-8")


BROKEN = {
    "pickle": lambda good: pickle.dumps(json.loads(good)),
    "not utf-8": lambda good: b"\xff\xfe",
    "not json": lambda good: b"{'current_time': 0}",
    "truncated": lambda good: good[:-1],
    "empty": lambda good: b"",
    "a list": lambda good: b"[]",
    "missing key": lambda good: json.dumps({k: v for k, v in json.loads(good).items()
                                            if k != "step_count"}).encode(),
    "unexpected key": lambda good: edited(good, __reduce__="os.system"),
    "time is a string": lambda good: edited(good, current_time="0"),
    "time is infinite": lambda good: good.replace(b'"current_time": 0.0', b'"current_time": Infinity'),
    "negative step count": lambda good: edited(good, step_count=-1),
    "step count is a bool": lambda good: edited(good, step_count=True),
    "real is a string": lambda good: edited(good, real_vars={"0": "1.0"}),
    "int32 out of range": lambda good: edited(good, int32_vars={"10": 2**31}),
    "boolean is an int": lambda good: edited(good, boolean_vars={"20": 1}),
    "reference not a number": lambda good: edited(good, real_vars={"x": 1.0}),
    "reference negative": lambda good: edited(good, real_vars={"-1": 1.0}),
    "reference too large": lambda good: edited(good, real_vars={str(2**32): 1.0}),
    "table not an object": lambda good: edited(good, int32_vars=[1, 2]),
}


@pytest.mark.parametrize("kind", BROKEN)
def test_broken_state_is_an_error_and_changes_nothing(fmu, kind):
    good = fmu.get_state()
    broken = BROKEN[kind](good)
    assert broken != good
    with pytest.raises(Fmi3Exception) as raised:
        fmu.set_state(broken)
    assert raised.value.status == Fmi3Status.ERROR
    assert "Invalid state" in raised.value.message
    assert fmu.get_state() == good


def test_default_host_is_loopback():
    assert mock_server.DEFAULT_HOST == "127.0.0.1"
    assert mock_server.parse_args([]).host == "127.0.0.1"
    assert inspect.signature(serve).parameters["host"].default == "127.0.0.1"
    assert inspect.signature(create_server).parameters["host"].default == "127.0.0.1"


@pytest.mark.parametrize("host,loopback", [
    ("127.0.0.1", True), ("127.1.2.3", True), ("::1", True), ("[::1]", True), ("localhost", True),
    ("0.0.0.0", False), ("::", False), ("[::]", False), ("192.168.1.10", False), ("example.org", False),
])
def test_non_loopback_host_warns(caplog, host, loopback):
    assert is_loopback(host) == loopback
    with caplog.at_level(logging.WARNING, logger=mock_server.__name__):
        assert warn_if_exposed(host) == (not loopback)
    assert ("not a loopback address" in caplog.text) == (not loopback)


def test_port_in_use_is_an_error(start_mock):
    # gRPC's default SO_REUSEPORT would let a second mock share the port,
    # and the two would split the calls between them.
    address, _ = start_mock()
    port = int(address.rsplit(":", 1)[1])
    with pytest.raises(RuntimeError, match=f"Could not listen on 127.0.0.1:{port}"):
        server, _ = create_server(MockFmi3RemoteServicer(), "127.0.0.1", port)
        server.stop(None)  # reached only if the port was shared


def test_command_line_on_a_port_in_use_exits_with_an_error(start_mock):
    address, _ = start_mock()
    port = address.rsplit(":", 1)[1]
    run = subprocess.run([sys.executable, "-m", "kirimasim_fmi.mock", "--port", port],
                         capture_output=True, text=True, timeout=30)
    assert run.returncode == 1, run.stderr
    assert f"error: Could not listen on 127.0.0.1:{port}; is the port in use?" in run.stderr
    assert "Traceback" not in run.stderr


def test_command_line_listens_on_loopback_by_default():
    process = subprocess.Popen([sys.executable, "-m", "kirimasim_fmi.mock", "--port", "0"],
                               stderr=subprocess.PIPE, text=True)
    try:
        lines = []
        for line in process.stderr:
            lines.append(line)
            match = re.search(r"Listening on (\S+):(\d+)$", line.strip())
            if match:
                break
        assert match, "".join(lines)
        assert match.group(1) == "127.0.0.1"
        assert "not a loopback address" not in "".join(lines)
        with FmuInstance(server_address=f"127.0.0.1:{match.group(2)}") as fmu:
            assert fmu.instantiate_co_simulation()
    finally:
        process.terminate()
        process.wait(timeout=10)
        process.stderr.close()
