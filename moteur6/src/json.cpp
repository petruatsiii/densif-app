#include "densif6/json.hpp"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <locale>
#include <sstream>

#if defined(__has_include)
#if __has_include(<charconv>)
#include <charconv>
#endif
#endif

namespace densif6 {

namespace {
const Json& nul_statique() {
  static const Json j;
  return j;
}
}  // namespace

Json::Json(const std::vector<double>& v) : type_(TABLEAU) {
  a_.reserve(v.size());
  for (double x : v) a_.emplace_back(x);
}

bool Json::booleen() const {
  if (type_ == BOOLEEN) return b_;
  if (type_ == NOMBRE) return x_ != 0.0;
  throw std::runtime_error("JSON : booléen attendu");
}
double Json::nombre() const {
  if (type_ == NOMBRE) return x_;
  if (type_ == BOOLEEN) return b_ ? 1.0 : 0.0;
  throw std::runtime_error("JSON : nombre attendu");
}
const std::string& Json::texte() const {
  if (type_ != TEXTE) throw std::runtime_error("JSON : texte attendu");
  return s_;
}
size_t Json::taille() const { return type_ == TABLEAU ? a_.size() : type_ == OBJET ? o_.size() : 0; }
const Json& Json::operator[](size_t i) const {
  if (type_ != TABLEAU || i >= a_.size()) throw std::runtime_error("JSON : indice hors du tableau");
  return a_[i];
}
const Json& Json::operator[](const std::string& cle) const {
  if (type_ != OBJET) return nul_statique();
  for (const auto& kv : o_)
    if (kv.first == cle) return kv.second;
  return nul_statique();
}
bool Json::contient(const std::string& cle) const {
  if (type_ != OBJET) return false;
  for (const auto& kv : o_)
    if (kv.first == cle) return true;
  return false;
}
double Json::nombre_ou(const std::string& cle, double defaut) const {
  const Json& j = (*this)[cle];
  return j.type_ == NOMBRE ? j.x_ : defaut;
}
bool Json::booleen_ou(const std::string& cle, bool defaut) const {
  const Json& j = (*this)[cle];
  if (j.type_ == BOOLEEN) return j.b_;
  if (j.type_ == NOMBRE) return j.x_ != 0.0;
  return defaut;
}
std::string Json::texte_ou(const std::string& cle, const std::string& defaut) const {
  const Json& j = (*this)[cle];
  return j.type_ == TEXTE ? j.s_ : defaut;
}
const std::vector<std::pair<std::string, Json>>& Json::membres() const {
  static const std::vector<std::pair<std::string, Json>> vide;
  return type_ == OBJET ? o_ : vide;
}
const std::vector<Json>& Json::elements() const {
  static const std::vector<Json> vide;
  return type_ == TABLEAU ? a_ : vide;
}
std::vector<double> Json::nombres() const {
  std::vector<double> v;
  v.reserve(a_.size());
  for (const auto& j : a_) v.push_back(j.nombre());
  return v;
}
Json& Json::ajouter(Json v) {
  if (type_ == NUL) type_ = TABLEAU;
  a_.push_back(std::move(v));
  return a_.back();
}
Json& Json::mettre(const std::string& cle, Json v) {
  if (type_ == NUL) type_ = OBJET;
  for (auto& kv : o_)
    if (kv.first == cle) {
      kv.second = std::move(v);
      return kv.second;
    }
  o_.emplace_back(cle, std::move(v));
  return o_.back().second;
}

double lire_nombre(const std::string& s) {
#if defined(__cpp_lib_to_chars) && __cpp_lib_to_chars >= 201611L
  double x = 0;
  const char* deb = s.data();
  if (!s.empty() && s[0] == '+') ++deb;
  auto r = std::from_chars(deb, s.data() + s.size(), x);
  if (r.ec != std::errc() || r.ptr != s.data() + s.size()) throw std::runtime_error("nombre illisible : " + s);
  return x;
#else
  std::istringstream is(s);
  is.imbue(std::locale::classic());
  double x = 0;
  is >> x;
  if (is.fail()) throw std::runtime_error("nombre illisible : " + s);
  return x;
#endif
}

std::string texte_nombre(double x) {
  if (std::isnan(x) || std::isinf(x)) return "null";
#if defined(__cpp_lib_to_chars) && __cpp_lib_to_chars >= 201611L
  char buf[64];
  auto r = std::to_chars(buf, buf + sizeof buf, x);
  return std::string(buf, r.ptr);
#else
  for (int prec = 15; prec <= 17; ++prec) {
    std::ostringstream os;
    os.imbue(std::locale::classic());
    os.precision(prec);
    os << x;
    if (prec == 17 || lire_nombre(os.str()) == x) return os.str();
  }
  return "0";
#endif
}

std::string format_nombre(const char* format, double x) {
  char b[64];
  std::snprintf(b, sizeof b, format, x);
  std::string s(b);
  for (char& c : s)
    if (c == ',') c = '.';
  return s;
}

class LecteurJson {
 public:
  explicit LecteurJson(const std::string& t) : t_(t) {}
  Json document() {
    Json j = valeur();
    blancs();
    if (i_ != t_.size()) erreur("texte après la fin du document");
    return j;
  }

 private:
  const std::string& t_;
  size_t i_ = 0;
  [[noreturn]] void erreur(const char* m) {
    throw std::runtime_error(std::string("JSON : ") + m + " (position " + std::to_string(i_) + ")");
  }
  void blancs() {
    while (i_ < t_.size() && (t_[i_] == ' ' || t_[i_] == '\n' || t_[i_] == '\r' || t_[i_] == '\t')) ++i_;
  }
  bool mot(const char* m) {
    const size_t n = std::strlen(m);
    if (t_.compare(i_, n, m) == 0) {
      i_ += n;
      return true;
    }
    return false;
  }
  static void utf8(std::string& out, unsigned c) {
    if (c < 0x80) out += static_cast<char>(c);
    else if (c < 0x800) {
      out += static_cast<char>(0xC0 | (c >> 6));
      out += static_cast<char>(0x80 | (c & 0x3F));
    } else if (c < 0x10000) {
      out += static_cast<char>(0xE0 | (c >> 12));
      out += static_cast<char>(0x80 | ((c >> 6) & 0x3F));
      out += static_cast<char>(0x80 | (c & 0x3F));
    } else {
      out += static_cast<char>(0xF0 | (c >> 18));
      out += static_cast<char>(0x80 | ((c >> 12) & 0x3F));
      out += static_cast<char>(0x80 | ((c >> 6) & 0x3F));
      out += static_cast<char>(0x80 | (c & 0x3F));
    }
  }
  unsigned hex4() {
    if (i_ + 4 > t_.size()) erreur("échappement \\u incomplet");
    unsigned c = 0;
    for (int k = 0; k < 4; ++k) {
      const char h = t_[i_++];
      c <<= 4;
      if (h >= '0' && h <= '9') c |= h - '0';
      else if (h >= 'a' && h <= 'f') c |= h - 'a' + 10;
      else if (h >= 'A' && h <= 'F') c |= h - 'A' + 10;
      else erreur("échappement \\u invalide");
    }
    return c;
  }
  std::string chaine() {
    ++i_;  // "
    std::string out;
    while (true) {
      if (i_ >= t_.size()) erreur("texte non terminé");
      const char c = t_[i_++];
      if (c == '"') break;
      if (c != '\\') {
        out += c;
        continue;
      }
      if (i_ >= t_.size()) erreur("échappement incomplet");
      const char e = t_[i_++];
      switch (e) {
        case '"': out += '"'; break;
        case '\\': out += '\\'; break;
        case '/': out += '/'; break;
        case 'b': out += '\b'; break;
        case 'f': out += '\f'; break;
        case 'n': out += '\n'; break;
        case 'r': out += '\r'; break;
        case 't': out += '\t'; break;
        case 'u': {
          unsigned c1 = hex4();
          if (c1 >= 0xD800 && c1 < 0xDC00 && t_.compare(i_, 2, "\\u") == 0) {
            i_ += 2;
            const unsigned c2 = hex4();
            c1 = 0x10000 + ((c1 - 0xD800) << 10) + (c2 - 0xDC00);
          }
          utf8(out, c1);
          break;
        }
        default: erreur("échappement inconnu");
      }
    }
    return out;
  }
  Json valeur() {
    blancs();
    if (i_ >= t_.size()) erreur("fin inattendue");
    const char c = t_[i_];
    if (c == '{') {
      ++i_;
      Json o = Json::objet();
      blancs();
      if (i_ < t_.size() && t_[i_] == '}') {
        ++i_;
        return o;
      }
      while (true) {
        blancs();
        if (i_ >= t_.size() || t_[i_] != '"') erreur("clé attendue");
        std::string k = chaine();
        blancs();
        if (i_ >= t_.size() || t_[i_] != ':') erreur("« : » attendu");
        ++i_;
        o.o_.emplace_back(std::move(k), valeur());
        blancs();
        if (i_ < t_.size() && t_[i_] == ',') {
          ++i_;
          continue;
        }
        if (i_ < t_.size() && t_[i_] == '}') {
          ++i_;
          return o;
        }
        erreur("« , » ou « } » attendu");
      }
    }
    if (c == '[') {
      ++i_;
      Json a = Json::tableau();
      blancs();
      if (i_ < t_.size() && t_[i_] == ']') {
        ++i_;
        return a;
      }
      while (true) {
        a.a_.push_back(valeur());
        blancs();
        if (i_ < t_.size() && t_[i_] == ',') {
          ++i_;
          continue;
        }
        if (i_ < t_.size() && t_[i_] == ']') {
          ++i_;
          return a;
        }
        erreur("« , » ou « ] » attendu");
      }
    }
    if (c == '"') return Json(chaine());
    if (mot("true")) return Json(true);
    if (mot("false")) return Json(false);
    if (mot("null")) return Json();
    if (mot("NaN")) return Json(std::nan(""));
    if (mot("Infinity")) return Json(HUGE_VAL);
    if (mot("-Infinity")) return Json(-HUGE_VAL);
    const size_t d = i_;
    while (i_ < t_.size() && (std::strchr("+-0123456789.eE", t_[i_]) != nullptr)) ++i_;
    if (d == i_) erreur("valeur attendue");
    return Json(lire_nombre(t_.substr(d, i_ - d)));
  }
};

Json Json::lire(const std::string& texte) {
  size_t debut = 0;
  if (texte.size() >= 3 && static_cast<unsigned char>(texte[0]) == 0xEF) debut = 3;  // BOM
  if (debut) {
    const std::string s = texte.substr(debut);
    return LecteurJson(s).document();
  }
  return LecteurJson(texte).document();
}

Json Json::lire_fichier(const std::string& chemin) {
  std::ifstream f(chemin, std::ios::binary);
  if (!f) throw std::runtime_error("fichier introuvable : " + chemin);
  std::ostringstream ss;
  ss << f.rdbuf();
  return lire(ss.str());
}

namespace {
void echapper(std::string& out, const std::string& s) {
  out += '"';
  for (const char c : s) {
    switch (c) {
      case '"': out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      default:
        if (static_cast<unsigned char>(c) < 0x20) {
          char b[8];
          std::snprintf(b, sizeof b, "\\u%04x", static_cast<unsigned>(static_cast<unsigned char>(c)));
          out += b;
        } else {
          out += c;
        }
    }
  }
  out += '"';
}
}  // namespace

void Json::ecrire_dans(std::string& out, int ind, int niveau) const {
  auto ligne = [&](int n) {
    if (ind < 0) return;
    out += '\n';
    out.append(static_cast<size_t>(ind * n), ' ');
  };
  switch (type_) {
    case NUL: out += "null"; break;
    case BOOLEEN: out += b_ ? "true" : "false"; break;
    case NOMBRE: out += texte_nombre(x_); break;
    case TEXTE: echapper(out, s_); break;
    case TABLEAU: {
      out += '[';
      bool tout_nombres = true;
      for (const auto& j : a_) tout_nombres = tout_nombres && j.type_ == NOMBRE;
      for (size_t k = 0; k < a_.size(); ++k) {
        if (k) out += ind >= 0 && tout_nombres ? ", " : ",";
        if (!tout_nombres) ligne(niveau + 1);
        a_[k].ecrire_dans(out, ind, niveau + 1);
      }
      if (!tout_nombres && !a_.empty()) ligne(niveau);
      out += ']';
      break;
    }
    case OBJET: {
      out += '{';
      for (size_t k = 0; k < o_.size(); ++k) {
        if (k) out += ',';
        ligne(niveau + 1);
        echapper(out, o_[k].first);
        out += ind >= 0 ? ": " : ":";
        o_[k].second.ecrire_dans(out, ind, niveau + 1);
      }
      if (!o_.empty()) ligne(niveau);
      out += '}';
      break;
    }
  }
}

std::string Json::ecrire(int indentation) const {
  std::string out;
  ecrire_dans(out, indentation, 0);
  return out;
}

}  // namespace densif6
