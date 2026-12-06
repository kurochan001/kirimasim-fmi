# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""kirimasim-fmi: an FMI 3 co-simulation master.

- FmuInstance: one FMU instance on a backend server, through the gRPC protocol.
- MultiSimulation: several FmuInstance objects stepped together.
- Fmi3Status and Fmi3Exception: FMI status codes and the error they raise.
"""

from .fmu_instance import FmuInstance
from .multi_simulation import FmuStepResult, MultiSimulation
from .status import Fmi3Exception, Fmi3Status

__all__ = ['Fmi3Status', 'Fmi3Exception', 'FmuInstance', 'MultiSimulation', 'FmuStepResult']
