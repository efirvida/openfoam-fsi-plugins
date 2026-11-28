#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the IEA 3.4-130-RWT rated-point case from the committed data.

Counterpart of ``validation/iea22mw/tools/generate_case.py`` (same mechanism): the
IEA-15 generator (mesh, solver, ALM/ASM ``fvOptions``, snappyHexMesh, nacelle,
every ``--flag`` and ``TURBINE_*`` environment bridge incl. ``--near-tip-correction``,
``--velocity-sample-radius`` / ``--n-velocity-samples``, ``--tip-correction``,
``--tip-effects`` / ``--root-effects`` / ``--end-effects``) is loaded from its
source file into a private module in which

- ``import blade_geometry`` resolves to the IEA-3.4 geometry module
  (``tools/blade_geometry.py``: 30 stations, R = 64.9085 m, hub 2.0 m), and
- the module-level turbine constants are replaced by the IEA-3.4 values below
  (operating point, rotor radius/diameter, hub height, element count, data and
  output paths, castellated-mesh extents scaled with R).

No solver, model or force-kernel setting is changed, so a fix in the IEA-15
generator reaches this case as well. The domain extents are multiples of
``ROTOR_DIAMETER`` and rescale automatically.

Operating point (published CCBlade table ``performance_ccblade.dat``, the row at
which the electrical power first reaches the rated 3.37 MW): ``V = 9.812675 m/s``,
``Omega = 11.558109 rpm``, collective pitch ``0 deg`` (fine pitch);
TSR = ``Omega*R/V = 8.0063``, the design TSR of the turbine (control
``optimal_tsr`` 8.0175). See PROVENANCE.md.

Precone: ``elementData`` radius is the along-blade radius (``HubRad + BlSpn``, tip
64.9085 m) and the rotor is rendered with ``coneAngle 3``. No shaft tilt (as the
IEA-22 package, owner decision 2026-11-02): the rotor axis is horizontal; the
OpenFAST references are built the same way (``ShftTilt = 0``).

Mesh proportions: the castellated extents and the near-ground cell are the IEA-15
constants times ``R34/R15`` (identical in units of R); the tower box is extended to
the real ground (see ``TOWER_BOX_GROUND_MARGIN_R15``), README "Mesh".

Usage: same flags as ``iea15mw/tools/generate_case.py`` (``--help``); defaults are
the IEA-3.4 values. ``--check`` re-renders in memory and fails when a file on disk
is missing or stale, without writing anything.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
PACKAGE = TOOLS_DIR.parent
_IEA15_GENERATOR = PACKAGE.parent / "iea15mw" / "tools" / "generate_case.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


blade_geometry = _load_module("_iea34mw_blade_geometry", TOOLS_DIR / "blade_geometry.py")

# --- IEA-3.4 turbine constants (single source of truth for this package) -------
RATED_SPEED = 9.812675420388173
RATED_RPM = 11.558109469927391
RATED_PITCH_DEG = 0.0
#: 30 stations -> 29 segments; 87 = 3 elements per segment (0.72 m per element).
N_ELEMENTS = 87
#: Mesh proportions (as the IEA-22 package): every castellated extent and the
#: near-ground cell are the IEA-15 values multiplied by ``R34/R15``, i.e. identical
#: in rotor-radius units. They are computed from the IEA-15 generator constants in
#: ``_build_module`` (single source of truth, nothing re-typed); the domain
#: extents, base cell (``D/32``) and time step already scale with R / D.
SNAPPY_SCALED = (
    "SNAPPY_DISK_RADIUS",
    "SNAPPY_DISK_HALF_THICKNESS",
    "SNAPPY_WAKE_RADIUS",
    "SNAPPY_WAKE_UPSTREAM",
    "SNAPPY_WAKE_DOWNSTREAM",
    "SNAPPY_TOWER_UPSTREAM",
    "SNAPPY_TOWER_DOWNSTREAM",
    "SNAPPY_TOWER_Z_MAX",
    "Z_GROUND_CELL",
)
#: Shaft tilt is off by default (owner decision); ``--shaft-tilt on`` opts in.
DEFAULT_SHAFT_TILT = "off"
#: IEA-15 margin [m] of the tower refinement box below the ground (hub 150 m, box
#: floor -170 m relative to the hub). In R units the real IEA-3.4 hub is higher
#: (110/64.9 = 1.69 R against 1.24 R), so scaling the floor with R would stop the
#: box 18 m above the ground; the box floor is therefore placed the same margin
#: (times R34/R15) below the real ground instead, so the whole tower is refined.
TOWER_BOX_GROUND_MARGIN_R15 = 20.0


def _tower_n_elements(iea15_geometry, iea15_n_elements: int, scale: float) -> int:
    """Tower ALM elements: IEA-15 element length in rotor-radius units, rounded up
    to a multiple of the tower geometry segments.

    ``actuatorLineSource`` requires ``nElements`` to be a multiple of the number of
    geometry segments (10 for the IEA-3.4 and IEA-15 tower tables), so the
    fixed IEA-15 count cannot be carried over.
    """
    def height_and_segments(geometry):
        stations = geometry.read_tower_table()
        return stations[-1]["z"] - stations[0]["z"], len(stations) - 1

    height15, _ = height_and_segments(iea15_geometry)
    height34, segments = height_and_segments(blade_geometry)
    element_length = height15 / iea15_n_elements * scale  # same size in R units
    wanted = height34 / element_length
    return segments * max(1, math.ceil(wanted / segments))


def _impl_lateral_half_width(module, iea15_geometry) -> float:
    """IEA-15 tower-box lateral half-width [m]: factor x largest tower diameter."""
    return module.ASM_TOWER_LATERAL_FACTOR * max(
        s["diameter"] for s in iea15_geometry.read_tower_table()
    )


def _build_module():
    """Load the IEA-15 generator bound to the IEA-3.4 geometry and constants."""
    previous = sys.modules.get("blade_geometry")
    sys.modules["blade_geometry"] = blade_geometry
    try:
        module = _load_module("_iea34mw_generate_case_impl", _IEA15_GENERATOR)
    finally:
        if previous is None:
            sys.modules.pop("blade_geometry", None)
        else:
            sys.modules["blade_geometry"] = previous

    module.PACKAGE = PACKAGE
    module.BLADE_CSV = blade_geometry.BLADE_CSV
    module.POLARS_DIR = PACKAGE / "data" / "polars"
    module.DEFAULT_CASE_DIR = PACKAGE / "case"
    module.RATED_SPEED = RATED_SPEED
    module.RATED_RPM = RATED_RPM
    module.RATED_PITCH_DEG = RATED_PITCH_DEG
    module.ROTOR_RADIUS = blade_geometry.ROTOR_RADIUS_PUBLISHED
    module.ROTOR_DIAMETER = 2.0 * module.ROTOR_RADIUS
    module.HUB_HEIGHT = blade_geometry.HUB_HEIGHT
    module.N_ELEMENTS = N_ELEMENTS
    module.PRECONE_DEG = blade_geometry.PRECONE_DEG
    module.DEFAULT_DOMAIN_TOP = 2.5 * module.ROTOR_DIAMETER
    module.Z_HUB_CELL = module.ROTOR_DIAMETER / 32.0
    module.SURFACE_GEOMETRY = "constant/triSurface/iea34mw_blade.stl"
    module.NACELLE_STL = "constant/triSurface/iea34mw_nacelle.stl"
    # R-proportional extents: IEA-15 value / R15 * R34 (read before any patching).
    iea15_geometry = _load_module(
        "_iea15mw_blade_geometry_ref", _IEA15_GENERATOR.parent / "blade_geometry.py"
    )
    scale = module.ROTOR_RADIUS / iea15_geometry.ROTOR_RADIUS_PUBLISHED
    for key in SNAPPY_SCALED:
        setattr(module, key, getattr(module, key) * scale)
    module.SNAPPY_TOWER_Z_MIN = -(
        module.HUB_HEIGHT + TOWER_BOX_GROUND_MARGIN_R15 * scale
    )
    # The lateral half-width of the tower box is ``factor * max(tower diameter)``; the factor
    # is chosen so that the half-width is the IEA-15 one in rotor-radius units (the tower
    # diameter itself is real geometry and does not scale with R).
    module.ASM_TOWER_LATERAL_FACTOR = (
        _impl_lateral_half_width(module, iea15_geometry) * scale
        / max(s["diameter"] for s in blade_geometry.read_tower_table())
    )
    module.TOWER_N_ELEMENTS = _tower_n_elements(
        iea15_geometry, module.TOWER_N_ELEMENTS, scale
    )
    module.DEFAULT_SHAFT_TILT = DEFAULT_SHAFT_TILT
    module.EXPECTED_CELL_COUNT = module.cell_count()
    return module


_impl = _build_module()

#: Public surface: everything of the IEA-15 generator, rebound to IEA-3.4.
globals().update(
    {k: v for k, v in vars(_impl).items() if not k.startswith("__")}
)
impl = _impl


def outputs(*args, **kwargs):
    """``outputs`` with the IEA-3.4 defaults (the IEA-15 defaults are bound at
    function-definition time and cannot be rebound by patching the module)."""
    if args:
        raise TypeError("outputs() takes keyword arguments only")
    kwargs.setdefault("speed", RATED_SPEED)
    kwargs.setdefault("rpm", RATED_RPM)
    kwargs.setdefault("pitch_deg", RATED_PITCH_DEG)
    kwargs.setdefault("case_dir", PACKAGE / "case")
    kwargs.setdefault("n_elements", N_ELEMENTS)
    kwargs.setdefault("cone_angle", blade_geometry.PRECONE_DEG)
    for key in SNAPPY_SCALED[:8] + ("SNAPPY_TOWER_Z_MIN",):  # IEA-15 defaults are bound at definition time
        kwargs.setdefault(key.lower(), getattr(_impl, key))
    kwargs.setdefault("snappy_tower_lateral_factor", _impl.ASM_TOWER_LATERAL_FACTOR)
    return _impl.outputs(**kwargs)


def main(argv: list[str] | None = None) -> int:
    return _impl.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
