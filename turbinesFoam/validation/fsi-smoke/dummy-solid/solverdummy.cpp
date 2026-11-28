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
                [--rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz] [--kspring k]

  --kspring sets the mock spring stiffness [m/N] (default 1e-6; u is still clamped
  to 1e-2 m): a larger k makes the elastic displacement non-rigid and large enough
  to discriminate the deformation copy of blades 2/3 (fsi-surface-pressure-forces T18).

  --rigid replaces the spring law by a rigid-body motion of the structure:
  u(X) = t + R(a, angle)(X - c) - (X - c) at every node X (translation t plus a
  rotation of `angle` radians about the axis a through c). The received force
  is then ignored for the displacement, so the consistent displacement map to
  the fluid can be checked (check_coupling.py --rigid).

  --contract femshell [--omega W] [--theta0 T] [--solid-axis ax,ay,az]
  switches to the fem-shell preCICE contract (participant "Solid", see
  precice-config-femshell.xml): the mesh of the meshes file is the blade in
  its frame f at theta = 0 (give it the name Solid-Mesh) and a single-vertex
  GlobalSolidMesh at (0 0 0) publishes Theta = theta0 + omega * t_end_of_window
  [rad] and AngularVelocity = omega [rad/s] (initial data at t = 0). The Force
  read is in inertial axes: F_body = R_s(th)^T F, u_body = kSpring * F_body
  (clamped; or the --rigid motion defined in the body frame) and the
  Displacement written is R_s(th) u_body (elastic part only, no translation).
  R_s is the right-handed Rodrigues rotation about --solid-axis (default
  0,1,0). Defaults: omega 0, theta0 0.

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

struct Contract
{
    bool femshell = false;
    double omega = 0.0;
    double theta0 = 0.0;
    double axis[3] = {0.0, 1.0, 0.0};
};

// Right-handed Rodrigues rotation of v about the unit axis a by angle
void rotate(const double* a, double angle, const double* v, double* out)
{
    const double cr[3] = {
        a[1] * v[2] - a[2] * v[1],
        a[2] * v[0] - a[0] * v[2],
        a[0] * v[1] - a[1] * v[0]};
    const double ad = a[0] * v[0] + a[1] * v[1] + a[2] * v[2];
    const double cs = std::cos(angle);
    const double sn = std::sin(angle);
    for (int d = 0; d < 3; d++)
    {
        out[d] = v[d] * cs + cr[d] * sn + a[d] * ad * (1.0 - cs);
    }
}

bool parseAxis(const std::string& spec, double* axis)
{
    std::vector<double> v;
    std::istringstream ss(spec);
    std::string tok;
    while (std::getline(ss, tok, ','))
    {
        v.push_back(std::stod(tok));
    }
    if (v.size() != 3)
    {
        return false;
    }
    const double n = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (n == 0.0)
    {
        return false;
    }
    for (int d = 0; d < 3; d++)
    {
        axis[d] = v[d] / n;
    }
    return true;
}

}  // namespace

int main(int argc, char** argv)
{
    // Split the optional "--rigid SPEC" out of the positional arguments
    RigidMotion rigid;
    Contract contract;
    double kSpringOption = 1.0e-6;
    std::vector<std::string> pos;
    for (int i = 0; i < argc; i++)
    {
        const std::string a(argv[i]);
        if (a == "--kspring")
        {
            if (i + 1 >= argc)
            {
                std::cerr << "DUMMY: --kspring needs a value [m/N]\n";
                return EXIT_FAILURE;
            }
            kSpringOption = std::stod(argv[i + 1]);
            i++;
            continue;
        }
        if (a == "--contract" || a == "--omega" || a == "--theta0"
            || a == "--solid-axis")
        {
            bool good = (i + 1 < argc);
            if (good && a == "--contract")
            {
                good = (std::string(argv[i + 1]) == "femshell"
                        || std::string(argv[i + 1]) == "legacy");
                contract.femshell = (std::string(argv[i + 1]) == "femshell");
            }
            else if (good && a == "--omega")
            {
                contract.omega = std::stod(argv[i + 1]);
            }
            else if (good && a == "--theta0")
            {
                contract.theta0 = std::stod(argv[i + 1]);
            }
            else if (good)
            {
                good = parseAxis(argv[i + 1], contract.axis);
            }
            if (!good)
            {
                std::cerr << "DUMMY: bad or missing value for " << a
                          << " (--contract femshell|legacy, --omega rad/s, "
                             "--theta0 rad, --solid-axis ax,ay,az)\n";
                return EXIT_FAILURE;
            }
            i++;
            continue;
        }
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
               "[--rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz] "
               "[--contract femshell [--omega W] [--theta0 T] "
               "[--solid-axis ax,ay,az]]\n";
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
        trace << "# step mesh point Fx Fy Fz ux uy uz x y z";
        if (contract.femshell)
        {
            trace << " th Fbx Fby Fbz ubx uby ubz";
        }
        trace << '\n';
    }

    // Fixed interface contract for this harness
    const std::string readDataName = "Force";
    const std::string writeDataName = "Displacement";
    const int dimensions = 3;

    // Mock spring stiffness [m/N] and a safety clamp on |u| [m]
    const double kSpring = kSpringOption;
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

    // fem-shell contract: single-vertex hub mesh publishing Theta/omega
    const std::string globalMesh = "GlobalSolidMesh";
    std::vector<int> globalIDs(1);
    if (contract.femshell)
    {
        const std::vector<double> hub = {0.0, 0.0, 0.0};
        participant.setMeshVertices(globalMesh, hub, globalIDs);
        std::cout << "DUMMY: fem-shell contract, omega " << contract.omega
                  << " rad/s, theta0 " << contract.theta0 << " rad, axis "
                  << contract.axis[0] << ' ' << contract.axis[1] << ' '
                  << contract.axis[2] << "\n";
    }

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
        if (contract.femshell)
        {
            participant.writeData(
                globalMesh, "Theta", globalIDs,
                std::vector<double>{contract.theta0});
            participant.writeData(
                globalMesh, "AngularVelocity", globalIDs,
                std::vector<double>{contract.omega});
        }
        else
        {
            for (auto& m : meshes)
            {
                participant.writeData(
                    m.name, writeDataName, m.vertexIDs, m.disp);
            }
        }
    }

    participant.initialize();

    int step = 0;
    double time = 0.0;
    double timeCheckpoint = 0.0;
    while (participant.isCouplingOngoing())
    {
        if (participant.requiresWritingCheckpoint())
        {
            std::cout << "DUMMY: writing checkpoint\n";
            timeCheckpoint = time;
        }

        const double dt = participant.getMaxTimeStepSize();

        // Rotor angle at the end of this window (fem-shell contract)
        const double theta = contract.theta0 + contract.omega * (timeCheckpoint + dt);
        std::vector<double> forceBody;
        std::vector<double> dispBody;

        double maxU = 0.0;

        for (auto& m : meshes)
        {
            participant.readData(
                m.name, readDataName, m.vertexIDs, dt, m.force);

            if (contract.femshell)
            {
                forceBody.assign(m.force.size(), 0.0);
                dispBody.assign(m.force.size(), 0.0);
                for (int i = 0; i < m.n; i++)
                {
                    double fb[3], ub[3], ud[3];
                    // F_body = R_s(th)^T F
                    rotate(contract.axis, -theta, &m.force.at(dimensions * i), fb);
                    double uRigid[3] = {0, 0, 0};
                    if (rigid.active)
                    {
                        rigid.displacement(&m.coords.at(dimensions * i), uRigid);
                    }
                    for (int d = 0; d < dimensions; d++)
                    {
                        ub[d] = rigid.active
                                    ? uRigid[d]
                                    : std::max(-uMax, std::min(uMax, kSpring * fb[d]));
                    }
                    // written Displacement = R_s(th) u_body
                    rotate(contract.axis, theta, ub, ud);
                    for (int d = 0; d < dimensions; d++)
                    {
                        forceBody.at(dimensions * i + d) = fb[d];
                        dispBody.at(dimensions * i + d) = ub[d];
                        m.disp.at(dimensions * i + d) = ud[d];
                        maxU = std::max(maxU, std::abs(ud[d]));
                    }
                }
                if (!traceFileName.empty())
                {
                    std::ofstream trace(traceFileName, std::ios::app);
                    trace.precision(17);
                    for (int i = 0; i < m.n; i++)
                    {
                        trace << step << ' ' << m.name << ' ' << i;
                        for (int d = 0; d < dimensions; d++)
                            trace << ' ' << m.force.at(dimensions * i + d);
                        for (int d = 0; d < dimensions; d++)
                            trace << ' ' << m.disp.at(dimensions * i + d);
                        for (int d = 0; d < dimensions; d++)
                            trace << ' ' << m.coords.at(dimensions * i + d);
                        trace << ' ' << theta;
                        for (int d = 0; d < dimensions; d++)
                            trace << ' ' << forceBody.at(dimensions * i + d);
                        for (int d = 0; d < dimensions; d++)
                            trace << ' ' << dispBody.at(dimensions * i + d);
                        trace << '\n';
                    }
                }
                continue;
            }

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

        if (contract.femshell)
        {
            participant.writeData(
                globalMesh, "Theta", globalIDs, std::vector<double>{theta});
            participant.writeData(
                globalMesh, "AngularVelocity", globalIDs,
                std::vector<double>{contract.omega});
        }

        if (!traceFileName.empty() && !contract.femshell)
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
            time = timeCheckpoint;
        }
        else
        {
            time = timeCheckpoint + dt;
            timeCheckpoint = time;
        }

        step++;
    }

    participant.finalize();

    std::cout << "DUMMY: closing after " << step << " steps\n";

    return 0;
}
