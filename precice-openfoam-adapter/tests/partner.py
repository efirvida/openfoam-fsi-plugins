#!/usr/bin/env python3
"""Dummy "Solid" participant: receives Force on the face centres of the
top patch of the case written by check-config.sh and prints it."""

import sys

import numpy as np
import precice

participant = precice.Participant("Solid", sys.argv[1], 0, 1)
points = np.array([[x, y, 1.0] for y in (0.25, 0.75) for x in (0.25, 0.75)])
ids = participant.set_mesh_vertices("Solid-Mesh", points)
participant.initialize()
while participant.is_coupling_ongoing():
    dt = participant.get_max_time_step_size()
    force = participant.read_data("Solid-Mesh", "Force", ids, dt)
    print("FORCE " + " ".join(f"{v:.12g}" for v in force.ravel()), flush=True)
    participant.advance(dt)
participant.finalize()
