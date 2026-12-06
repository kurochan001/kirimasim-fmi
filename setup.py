# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Generate the gRPC code from proto/ when the package is built.

The metadata is in pyproject.toml; this file only adds the generation step.
It runs before setuptools collects the modules, in a wheel, an sdist's build
and an editable install alike, so a user never runs protoc. The generated
files are written into src/kirimasim_fmi/proto/, which is not committed.
"""

from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent
PROTO_ROOT = ROOT / "proto"
PROTOS = [PROTO_ROOT / "kirimasim_fmi" / "proto" / "fmi3_remote.proto"]


def generate():
    import grpc_tools
    from grpc_tools import protoc

    well_known = Path(grpc_tools.__file__).resolve().parent / "_proto"
    out = ROOT / "src"
    for proto in PROTOS:
        args = [
            "grpc_tools.protoc",
            f"-I{PROTO_ROOT}",
            f"-I{well_known}",
            f"--python_out={out}",
            f"--grpc_python_out={out}",
            str(proto),
        ]
        if protoc.main(args) != 0:
            raise SystemExit(f"protoc failed on {proto.relative_to(ROOT)}")


class BuildPyWithProto(build_py):
    def run(self):
        generate()
        super().run()


setup(cmdclass={"build_py": BuildPyWithProto})
