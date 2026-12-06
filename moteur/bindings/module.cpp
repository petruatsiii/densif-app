// Module Python densif_core : seule porte d'entrée de l'interface vers le moteur C++.
// L'interface n'effectue aucun calcul physique : elle appelle ces fonctions.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "densif/numerique/tridiagonal.hpp"
#include "densif/version.hpp"

namespace py = pybind11;
using Tab = py::array_t<double, py::array::c_style | py::array::forcecast>;

static Tab tridiagonal(Tab a, Tab b, Tab c, Tab d) {
  const auto n = static_cast<std::size_t>(b.size());
  if (static_cast<std::size_t>(a.size()) != n || static_cast<std::size_t>(c.size()) != n ||
      static_cast<std::size_t>(d.size()) != n)
    throw std::invalid_argument("tridiagonal : a, b, c et d doivent avoir la même taille");
  Tab x(static_cast<py::ssize_t>(n));
  std::vector<double> w(n);
  {
    py::gil_scoped_release libre;
    densif::numerique::resoudre_tridiagonal(a.data(), b.data(), c.data(), d.data(), x.mutable_data(), w.data(), n);
  }
  return x;
}

PYBIND11_MODULE(densif_core, m) {
  m.doc() = "Moteur C++ du modèle de densification du peuplier";
  m.def("version", &densif::version, "Version du moteur C++");
  m.def("version_modele", &densif::version_modele, "Version du modèle physique reproduit");
  m.def("tridiagonal", &tridiagonal, py::arg("a"), py::arg("b"), py::arg("c"), py::arg("d"),
        "Résout un système tridiagonal (Thomas). a : sous-diagonale (a[0] ignoré), b : diagonale, c : "
        "sur-diagonale (c[-1] ignoré), d : second membre.");
}
