#include <precice/Participant.hpp>
#include <array>
#include <fstream>
#include <string>

int main(int argc, char **argv) {
  if (argc != 3) return 1;
  bool sender = std::string(argv[1]) == "Heater";
  precice::Participant participant(argv[1], "exchange.xml", 0, 1);
  std::array<int, 1> ids{};
  std::array<double, 2> xy{0., 0.};
  std::array<double, 4> bounds{-1., 1., -1., 1.};
  if (sender) participant.setMeshVertices("Contact", xy, ids);
  else participant.setMeshAccessRegion("Contact", bounds);
  participant.initialize();
  std::ofstream file;
  if (!sender) {
    participant.getMeshVertexIDsAndCoordinates("Contact", ids, xy);
    file.open("body.txt");
    file << "0 0\n";
  }
  double time = 0, rise = 0;
  std::array<double, 1> power{sender ? std::stod(argv[2]) : 0.};
  while (participant.isCouplingOngoing()) {
    double dt = participant.getMaxTimeStepSize();
    if (sender) participant.writeData("Contact", "Watts", ids, power);
    else {
      participant.readData("Contact", "Watts", ids, dt, power);
      rise += power[0] * dt / 10.;
      time += dt;
      file << time << " " << rise << "\n";
    }
    participant.advance(dt);
  }
  participant.finalize();
}
