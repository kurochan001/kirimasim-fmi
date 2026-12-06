# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""FMI 3.0 status codes."""

from enum import IntEnum

from .proto.fmi3_remote_pb2 import Fmi3Status as ProtoFmi3Status


class Fmi3Status(IntEnum):
    """FMI 3.0 Status codes"""
    OK = ProtoFmi3Status.FMI3_STATUS_OK
    WARNING = ProtoFmi3Status.FMI3_STATUS_WARNING
    DISCARD = ProtoFmi3Status.FMI3_STATUS_DISCARD
    ERROR = ProtoFmi3Status.FMI3_STATUS_ERROR
    FATAL = ProtoFmi3Status.FMI3_STATUS_FATAL

    def is_ok(self) -> bool:
        """Check if status is OK"""
        return self == Fmi3Status.OK

    def is_error(self) -> bool:
        """Check if status indicates an error"""
        return self in (Fmi3Status.ERROR, Fmi3Status.FATAL)

    def __str__(self) -> str:
        return self.name


class Fmi3Exception(Exception):
    """Exception for FMI errors"""
    def __init__(self, status: Fmi3Status, message: str = ""):
        self.status = status
        self.message = message
        super().__init__(f"FMI Error [{status.name}]: {message}")
