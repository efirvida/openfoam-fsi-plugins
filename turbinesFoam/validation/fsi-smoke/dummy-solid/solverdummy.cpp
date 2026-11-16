/*
  Mock structural participant for the of-plugins ASM FSI smoke test.

  It mirrors the official preCICE C++ solverdummy (venv/share/precice/
  examples/solverdummies/cpp) but supports an arbitrary number of interface
  meshes (one per blade) and reads its vertices from coordinates files:

    - each mesh provides <name> (the participant's own mesh) and reads the
      aerodynamic Force on it;
    - it returns a mock Displacement following a simple linear spring law
      u = k * F (clamped), enough to exercise the coupling and observe the
      behaviour.

  Meshes file format (one entry per line, '#' starts a comment):

      <meshName> <coordinates.dat> [<triangles.dat>]

  The coordinates need not be the fluid point cloud (non-matching mesh, e.g.
  shell nodes from tools/shell_nodes.py). The optional triangles file ("i j k"
  per line, 0-based node ids) gives the mesh connectivity, which preCICE needs
  for nearest-projection mappings.

  Usage:
    solverdummy <precice-config.xml> <participant> <meshesFile> [traceFile]
                [--rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz]

  --rigid replaces the spring law by a rigid-body motion of the structure:
  u(X) = t + R(a, angle)(X - c) - (X - c) at every node X (translation t plus a
  rotation of `angle` radians about the axis a through c). The received force
  is then ignored for the displacement, so the consistent displacement map to
  the fluid can be checked (check_coupling.py --rigid).

  The optional traceFile receives, per time window and per point, the
  received force, the written displacement and the node position (the
  correctness checker compares it against the fluid-side trace).
*/

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "precice/precice.hpp"

namespace
{

struct MeshInterface
{
    std::string name;
    int n = 0;
    std::vector<int> vertexIDs;
    std::vector<double> coords;
    std::vector<int> triangles;  // 3 ids per triangle (optional)
    std::vector<double> force;  // read
    std::vector<double> disp;   // written
};

std::vector<double> readCoordinates(const std::string& fileName)
{
    std::ifstream f(fileName);
    if (!f)
    {
        throw std::runtime_error(
            "cannot open coordinates file \"" + fileName + "\"");
    }

    std::vector<double> coords;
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
            coords.push_back(x);
            coords.push_back(y);
            coords.push_back(z);
        }
    }
    return coords;
}

std::vector<int> readTriangles(const std::string& fileName)
{
    std::ifstream f(fileName);
    if (!f)
    {
        throw std::runtime_error(
            "cannot open triangles file \"" + fileName + "\"");
    }

    std::vector<int> ids;
    std::string line;
    while (std::getline(f, line))
    {
        if (line.empty() || line[0] == '#')
        {
            continue;
        }
        std::istringstream ss(line);
        int i, j, k;
        if (ss >> i >> j >> k)
        {
            ids.push_back(i);
            ids.push_back(j);
            ids.push_back(k);
        }
    }
    return ids;
}

struct RigidMotion
{
    bool active = false;
    double t[3] = {0, 0, 0};
    double a[3] = {0, 0, 1};
    double angle = 0;
    double c[3] = {0, 0, 0};

    // u(X) = t + R(X - c) - (X - c), Rodrigues rotation
    void displacement(const double* X, double* u) const
    {
        const double r[3] = {X[0] - c[0], X[1] - c[1], X[2] - c[2]};
        const double cr[3] = {
            a[1] * r[2] - a[2] * r[1],
            a[2] * r[0] - a[0] * r[2],
            a[0] * r[1] - a[1] * r[0]};
        const double ad = a[0] * r[0] + a[1] * r[1] + a[2] * r[2];
        const double cs = std::cos(angle);
        const double sn = std::sin(angle);
        for (int d = 0; d < 3; d++)
        {
            const double rot = r[d] * cs + cr[d] * sn + a[d] * ad * (1.0 - cs);
            u[d] = t[d] + rot - r[d];
        }
    }
};

bool parseRigid(const std::string& spec, RigidMotion& rm)
{
    std::vector<double> v;
    std::istringstream ss(spec);
    std::string tok;
    while (std::getline(ss, tok, ','))
    {
        v.push_back(std::stod(tok));
    }
    if (v.size() != 10)
    {
        return false;
    }
    for (int d = 0; d < 3; d++)
    {
        rm.t[d] = v[d];
        rm.a[d] = v[3 + d];
        rm.c[d] = v[7 + d];
    }
    rm.angle = v[6];
    const double n = std::sqrt(
        rm.a[0] * rm.a[0] + rm.a[1] * rm.a[1] + rm.a[2] * rm.a[2]);
    if (n == 0.0)
    {
        if (rm.angle != 0.0)
        {
            return false;
        }
        rm.a[2] = 1.0;
    }
    else
    {
        for (int d = 0; d < 3; d++)
        {
            rm.a[d] /= n;
        }
    }
    rm.active = true;
    return true;
}

}  // namespace

int main(int argc, char** argv)
{
    // Split the optional "--rigid SPEC" out of the positional arguments
    RigidMotion rigid;
    std::vector<std::string> pos;
    for (int i = 0; i < argc; i++)
    {
        const std::string a(argv[i]);
        if (a == "--rigid")
        {
            if (i + 1 >= argc || !parseRigid(argv[i + 1], rigid))
            {
                std::cerr << "DUMMY: --rigid needs "
                             "tx,ty,tz,ax,ay,az,angle,cx,cy,cz\n";
                return EXIT_FAILURE;
            }
            i++;
            continue;
        }
        pos.push_back(a);
    }

    if (pos.size() != 4 && pos.size() != 5)
    {
        std::cout
            << "Usage: solverdummy <precice-config.xml> <participant> "
               "<meshesFile> [traceFile] "
               "[--rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz]\n";
        return EXIT_FAILURE;
    }

    const std::string configFileName(pos[1]);
    const std::string solverName(pos[2]);
    const std::string meshesFileName(pos[3]);
    const std::string traceFileName = (pos.size() == 5) ? pos[4] : "";

    if (!traceFileName.empty())
    {
        // Truncate any previous trace
        std::ofstream trace(traceFileName, std::ios::trunc);
        trace << "# step mesh point Fx Fy Fz ux uy uz x y z\n";
    }

    // Fixed interface contract for this harness
    const std::string readDataName = "Force";
    const std::string writeDataName = "Displacement";
    const int dimensions = 3;

    // Mock spring stiffness [m/N] and a safety clamp on |u| [m]
    const double kSpring = 1.0e-6;
    const double uMax = 1.0e-2;

    std::cout << "DUMMY: participant \"" << solverName << "\" reading \""
              << readDataName << "\", writing \"" << writeDataName << "\"\n";
    if (rigid.active)
    {
        std::cout << "DUMMY: rigid-body displacement mode (angle "
                  << rigid.angle << " rad)\n";
    }

    // ---- Interface meshes --------------------------------------------------
    std::vector<MeshInterface> meshes;

    {
        std::ifstream f(meshesFileName);
        if (!f)
        {
            std::cerr << "DUMMY: cannot open meshes file \"" << meshesFileName
                      << "\"\n";
            return EXIT_FAILURE;
        }

        std::string line;
        while (std::getline(f, line))
        {
            if (line.empty() || line[0] == '#')
            {
                continue;
            }
            std::istringstream ss(line);
            std::string name, coordsFile, trianglesFile;
            if (!(ss >> name >> coordsFile))
            {
                continue;
            }
            ss >> trianglesFile;

            MeshInterface m;
            m.name = name;
            const std::vector<double> coords = readCoordinates(coordsFile);
            if (!trianglesFile.empty())
            {
                m.triangles = readTriangles(trianglesFile);
            }
            if (coords.empty() || coords.size() % dimensions != 0)
            {
                std::cerr << "DUMMY: bad coordinates for mesh \"" << name
                          << "\"\n";
                return EXIT_FAILURE;
            }
            m.n = static_cast<int>(coords.size()) / dimensions;
            m.vertexIDs.resize(m.n);
            m.coords = coords;
            m.force.assign(coords.size(), 0.0);
            m.disp.assign(coords.size(), 0.0);

            std::cout << "DUMMY: mesh \"" << m.name << "\" (" << m.n
                      << " vertices, " << m.triangles.size() / 3
                      << " triangles)\n";

            meshes.push_back(std::move(m));
        }
    }

    if (meshes.empty())
    {
        std::cerr << "DUMMY: no meshes\n";
        return EXIT_FAILURE;
    }

    precice::Participant participant(solverName, configFileName, 0, 1);

    // Register vertices (and the connectivity when preCICE asks for it)
    for (auto& m : meshes)
    {
        participant.setMeshVertices(m.name, m.coords, m.vertexIDs);
        if (!m.triangles.empty()
            && participant.requiresMeshConnectivityFor(m.name))
        {
            std::vector<int> ids(m.triangles.size());
            for (std::size_t k = 0; k < ids.size(); k++)
            {
                ids[k] = m.vertexIDs.at(m.triangles[k]);
            }
            participant.setMeshTriangles(m.name, ids);
        }
    }

    if (participant.requiresInitialData())
    {
        std::cout << "DUMMY: writing initial data\n";
        for (auto& m : meshes)
        {
            participant.writeData(m.name, writeDataName, m.vertexIDs, m.disp);
        }
    }

    participant.initialize();

    int step = 0;
    while (participant.isCouplingOngoing())
    {
        if (participant.requiresWritingCheckpoint())
        {
            std::cout << "DUMMY: writing checkpoint\n";
        }

        const double dt = participant.getMaxTimeStepSize();

        double maxU = 0.0;

        for (auto& m : meshes)
        {
            participant.readData(
                m.name, readDataName, m.vertexIDs, dt, m.force);

            for (int i = 0; i < m.n; i++)
            {
                double uRigid[3] = {0, 0, 0};
                if (rigid.active)
                {
                    rigid.displacement(&m.coords.at(dimensions * i), uRigid);
                }
                for (int d = 0; d < dimensions; d++)
                {
                    double u = kSpring * m.force.at(dimensions * i + d);
                    u = std::max(-uMax, std::min(uMax, u));
                    if (rigid.active)
                    {
                        u = uRigid[d];  // rigid-body mode: no clamp
                    }
                    m.disp.at(dimensions * i + d) = u;
                    maxU = std::max(maxU, std::abs(u));
                }
            }
        }

        for (auto& m : meshes)
        {
            participant.writeData(
                m.name, writeDataName, m.vertexIDs, m.disp);
        }

        if (!traceFileName.empty())
        {
            std::ofstream trace(traceFileName, std::ios::app);
            for (const auto& m : meshes)
            {
                for (int i = 0; i < m.n; i++)
                {
                    trace << step << ' ' << m.name << ' ' << i;
                    for (int d = 0; d < dimensions; d++)
                        trace << ' ' << m.force.at(dimensions * i + d);
                    for (int d = 0; d < dimensions; d++)
                        trace << ' ' << m.disp.at(dimensions * i + d);
                    for (int d = 0; d < dimensions; d++)
                        trace << ' ' << m.coords.at(dimensions * i + d);
                    trace << '\n';
                }
            }
        }

        if (step % 10 == 0)
        {
            std::cout << "DUMMY: step " << step << " max|u| = " << maxU
                      << " m\n";
        }

        participant.advance(dt);

        if (participant.requiresReadingCheckpoint())
        {
            std::cout << "DUMMY: reading checkpoint\n";
        }

        step++;
    }

    participant.finalize();

    std::cout << "DUMMY: closing after " << step << " steps\n";

    return 0;
}
