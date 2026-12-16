#pragma once
// Lecture et écriture JSON minimales (fichiers de configuration, export des essais, résultats).
// Nombres lus et écrits indépendamment de la locale du système (point décimal), aller-retour exact des doubles.
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace densif6 {

class Json {
 public:
  enum Type { NUL, BOOLEEN, NOMBRE, TEXTE, TABLEAU, OBJET };
  Json() = default;
  Json(std::nullptr_t) {}
  Json(bool b) : type_(BOOLEEN), b_(b) {}
  Json(double x) : type_(NOMBRE), x_(x) {}
  Json(int x) : type_(NOMBRE), x_(x) {}
  Json(long x) : type_(NOMBRE), x_(static_cast<double>(x)) {}
  Json(const char* s) : type_(TEXTE), s_(s) {}
  Json(std::string s) : type_(TEXTE), s_(std::move(s)) {}
  Json(const std::vector<double>& v);
  static Json tableau() { Json j; j.type_ = TABLEAU; return j; }
  static Json objet() { Json j; j.type_ = OBJET; return j; }

  static Json lire(const std::string& texte);          // lève std::runtime_error
  static Json lire_fichier(const std::string& chemin);  // idem
  std::string ecrire(int indentation = -1) const;       // -1 : compact

  Type type() const { return type_; }
  bool nul() const { return type_ == NUL; }
  bool est_nombre() const { return type_ == NOMBRE; }
  bool est_texte() const { return type_ == TEXTE; }
  bool est_objet() const { return type_ == OBJET; }
  bool est_tableau() const { return type_ == TABLEAU; }
  bool booleen() const;
  double nombre() const;
  const std::string& texte() const;
  size_t taille() const;
  const Json& operator[](size_t i) const;
  const Json& operator[](int i) const { return (*this)[static_cast<size_t>(i)]; }
  const Json& operator[](const std::string& cle) const;  // Json nul si absente
  const Json& operator[](const char* cle) const { return (*this)[std::string(cle)]; }
  bool contient(const std::string& cle) const;
  double nombre_ou(const std::string& cle, double defaut) const;
  bool booleen_ou(const std::string& cle, bool defaut) const;
  std::string texte_ou(const std::string& cle, const std::string& defaut) const;
  const std::vector<std::pair<std::string, Json>>& membres() const;  // ordre du fichier
  const std::vector<Json>& elements() const;
  std::vector<double> nombres() const;

  Json& ajouter(Json v);                          // tableau
  Json& mettre(const std::string& cle, Json v);   // objet (remplace si la clé existe)

 private:
  Type type_ = NUL;
  bool b_ = false;
  double x_ = 0;
  std::string s_;
  std::vector<Json> a_;
  std::vector<std::pair<std::string, Json>> o_;
  friend class LecteurJson;
  void ecrire_dans(std::string& out, int ind, int niveau) const;
};

// Double → texte le plus court qui relit la même valeur (indépendant de la locale).
std::string texte_nombre(double x);
// printf d'un nombre (ex. « %.4g »), point décimal quelle que soit la locale.
std::string format_nombre(const char* format, double x);
// Texte → double (indépendant de la locale) ; lève std::runtime_error.
double lire_nombre(const std::string& s);

}  // namespace densif6
