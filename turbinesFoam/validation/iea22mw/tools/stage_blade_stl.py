#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage the committed IEA 22 MW blade STL into a prepared run directory.

Counterpart of ``validation/iea15mw/tools/stage_blade_stl.py`` (loaded by path,
not copied: the sha256 check, exit codes and CLI are that module's). Only the
committed artefacts and the case-relative destination differ. The shared runner
``iea15mw/scripts/run_iea15mw_case.sh --model asm-mesh`` (reached through
``iea22mw/scripts/run_iea22mw_case.sh``) calls ``tools/stage_blade_stl.py`` of the
package named by ``TURBINE_PKG_DIR``, so this file is what stages the IEA-22
surface; ``constant/triSurface/iea22mw_blade.stl`` is the path
``case/system/fvOptions.ASM-MESH`` references as ``surfaceGeometry``.

The staged STL carries the rated collective pitch in its section chord angles
(``make_blade_stl.py``, metadata ``inputs.collective_pitch_deg``); a run at another
``--pitch`` needs the surface regenerated with ``make_blade_stl.py --pitch-deg``.

The staged STL is converted to the fem-shell blade-root frame f like the IEA-15 one
(``surfaceFrame bladeRoot``; see that module), shifting by this package's hub radius.

Usage:
    stage_blade_stl.py --run-dir DIR [--stl PATH] [--metadata PATH]

Exit codes: 0 staged and sha256 matches the metadata; 3 staging failure.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
GEOMETRY = PACKAGE.parents[1] / "geometry"
_IEA15_STAGE = PACKAGE.parent / "iea15mw" / "tools" / "stage_blade_stl.py"

_spec = importlib.util.spec_from_file_location("_iea22mw_stage_impl", _IEA15_STAGE)
assert _spec is not None and _spec.loader is not None
_impl = importlib.util.module_from_spec(_spec)
sys.modules["_iea22mw_stage_impl"] = _impl
_spec.loader.exec_module(_impl)

DEFAULT_STL = GEOMETRY / "stl" / "iea22mw_blade.stl"
DEFAULT_METADATA = GEOMETRY / "metadata" / "iea22mw_blade.json"
STAGED_RELATIVE = Path("constant") / "triSurface" / "iea22mw_blade.stl"
EXIT_STAGING = _impl.EXIT_STAGING
sha256_file = _impl.sha256_file

_impl.DEFAULT_STL = DEFAULT_STL
_impl.DEFAULT_METADATA = DEFAULT_METADATA
_impl.STAGED_RELATIVE = STAGED_RELATIVE
# the conversion to the blade-root frame f shifts by this package's hub radius
_impl.HUB_RADIUS = _impl._load_hub_radius(PACKAGE / "tools" / "blade_geometry.py")


def main(argv: list[str] | None = None) -> int:
    return _impl.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
