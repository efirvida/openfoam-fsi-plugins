/*
  Fluid stand-in for the fem-shell contract (test bench of solverdummy
  --contract femshell, precice-config-femshell.xml): it is NOT the CFD.

  Registers Fluid-Mesh (the coordinates file) and the single-vertex
  GlobalFluidMesh, writes a synthetic Force on Fluid-Mesh every iteration
  (F_i = (1 + i, 0.5 - 0.1 i, 2 + 0.3 i) N, already "inertial axes expressed in
  f axes" as the contract defines), reads Displacement, Theta and
  AngularVelocity, and writes the fluid trace in the format of the OpenFOAM
  adapter ('# t <time> n <count>' + 'i x y z fx fy fz ux uy uz' per vertex).

  Usage: fluidstub <precice-config.xml> <coordinates.dat> <traceFile>
*/

#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "precice/precice.hpp"

int main(int argc, char** argv)
{
    if (argc != 4)
    {
        std::cout << "Usage: fluidstub <precice-config.xml> <coordinates.dat> "
                     "<traceFile>\n";
        return EXIT_FAILURE;
    }

    std::vector<double> coords;
    {
        std::ifstream f(argv[2]);
        std::string line;
        while (std::getline(f, line))
        {
            if (line.empty() || line[0] == '#')
            {
                continue;
            }
            std::istringstream ss(line);
            double x, y, z;
            if (ss >> x >> y >> z)
            {
                coords.insert(coords.end(), {x, y, z});
            }
        }
    }
    const int n = static_cast<int>(coords.size()) / 3;
    if (n == 0)
    {
        std::cerr << "FLUIDSTUB: no coordinates\n";
        return EXIT_FAILURE;
    }

    precice::Participant participant("Fluid", argv[1], 0, 1);

    std::vector<int> ids(n), hubID(1);
    participant.setMeshVertices("Fluid-Mesh", coords, ids);
    participant.setMeshVertices(
        "GlobalFluidMesh", std::vector<double>{0, 0, 0}, hubID);

    std::vector<double> force(3 * n), disp(3 * n, 0.0);
    for (int i = 0; i < n; i++)
    {
        force[3 * i + 0] = 1.0 + i;
        force[3 * i + 1] = 0.5 - 0.1 * i;
        force[3 * i + 2] = 2.0 + 0.3 * i;
    }

    std::ofstream trace(argv[3], std::ios::trunc);
    trace.precision(17);

    participant.initialize();

    double time = 0.0;
    double timeCheckpoint = 0.0;
    std::vector<double> theta(1, 0.0), omega(1, 0.0);

    while (participant.isCouplingOngoing())
    {
        if (participant.requiresWritingCheckpoint())
        {
            timeCheckpoint = time;
        }
        const double dt = participant.getMaxTimeStepSize();

        participant.readData("Fluid-Mesh", "Displacement", ids, dt, disp);
        participant.readData("GlobalFluidMesh", "Theta", hubID, dt, theta);
        participant.readData("GlobalFluidMesh", "AngularVelocity", hubID, dt, omega);

        participant.writeData("Fluid-Mesh", "Force", ids, force);

        trace << "# t " << timeCheckpoint + dt << " n " << n << "\n";
        for (int i = 0; i < n; i++)
        {
            trace << i;
            for (int d = 0; d < 3; d++) trace << ' ' << coords[3 * i + d];
            for (int d = 0; d < 3; d++) trace << ' ' << force[3 * i + d];
            for (int d = 0; d < 3; d++) trace << ' ' << disp[3 * i + d];
            trace << '\n';
        }

        participant.advance(dt);

        if (participant.requiresReadingCheckpoint())
        {
            time = timeCheckpoint;
        }
        else
        {
            time = timeCheckpoint + dt;
            timeCheckpoint = time;
        }
    }

    participant.finalize();
    std::cout << "FLUIDSTUB: theta " << theta[0] << " omega " << omega[0] << "\n";
    return 0;
}
