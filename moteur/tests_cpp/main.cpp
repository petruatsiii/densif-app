#include "verif.hpp"

int main() {
  int n_echecs_cas = 0;
  for (auto& c : verif::registre()) {
    const int avant = verif::echecs();
    try {
      c.f();
    } catch (const std::exception& e) {
      verif::echec("?", 0, std::string("exception : ") + e.what());
    }
    const bool ok = verif::echecs() == avant;
    n_echecs_cas += ok ? 0 : 1;
    std::cout << (ok ? "OK     " : "ÉCHEC  ") << c.nom << "\n";
  }
  std::cout << verif::registre().size() - n_echecs_cas << " OK, " << n_echecs_cas << " ÉCHEC\n";
  return n_echecs_cas == 0 ? 0 : 1;
}
