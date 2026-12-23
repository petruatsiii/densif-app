"""Construit le contenu du parcours (contenu6/parcours/) depuis le document du modèle, sans rien réécrire.

Source : reference_python_v6/documentation/modele_physique_v6.tex (version 6.7.0). Chaque texte affiché par
l'application est copié de ce document (converti en HTML simple pour Qt), chaque équation est son LaTeX tel quel,
rendu en SVG (thème clair et sombre) par matplotlib (mathtext). Rien n'est inventé : ce que le document ne dit pas,
l'application ne le dit pas.

Sorties :
  contenu6/parcours/document.json   sections (stations 0 à 9 et pages transversales), blocs dans l'ordre du texte
  contenu6/parcours/glossaire.json  symboles (section « Glossaire des symboles »)
  contenu6/parcours/sources.json    tableau de la section « Sources » (+ points à vérifier)
  contenu6/parcours/figures/        figures et schémas du document (copies)
  contenu6/equations/<id>_clair.svg, <id>_sombre.svg

  python outils/contenu.py             reconstruit
  python outils/contenu.py --verifier  vérifie que le contenu est à jour (code de sortie 1 sinon)
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
TEX = RACINE / "reference_python_v6" / "documentation" / "modele_physique_v6.tex"
FIG = TEX.parent / "fig"
SORTIE = RACINE / "contenu6" / "parcours"
EQ = RACINE / "contenu6" / "equations"
COULEURS = {"clair": "#1c1915", "sombre": "#ece6dc"}

SCHEMAS = [("La chaleur entre par les plateaux", "schema_presse.png"),
           ("Les stations 1 à 7 se répètent", "schema_stations.png"),
           ("Une cellule fléchit", "schema_cellule.png"),
           ("Même contrainte dans toutes les couches", "schema_couches.png"),
           ("La mémoire s'efface", "schema_memoire.png")]

GREC = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "Delta": "Δ", "varepsilon": "ε", "epsilon": "ε",
        "eta": "η", "theta": "θ", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π",
        "rho": "ρ", "sigma": "σ", "Sigma": "Σ", "tau": "τ", "phi": "φ", "varphi": "φ", "psi": "ψ", "omega": "ω",
        "chi": "χ", "zeta": "ζ", "Gamma": "Γ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "partial": "∂",
        "cdot": "·", "times": "×", "approx": "≈", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "infty": "∞",
        "propto": "∝", "to": "→", "rightarrow": "→", "langle": "⟨", "rangle": "⟩", "pm": "±", "circ": "°",
        "ln": "ln", "exp": "exp", "log": "log", "max": "max", "min": "min", "sum": "Σ", "int": "∫",
        "quad": "  ", "qquad": "    ", "lvert": "|", "rvert": "|", "ldots": "…", "dots": "…", "neq": "≠",
        "sqrt": "√", "nabla": "∇", "ell": "ℓ", "mid": "|", "vert": "|", "%": "%", "_": "_", "{": "{", "}": "}"}


def _accolade(s: str, i: int) -> tuple[str, int]:
    """Contenu entre accolades à partir de s[i] == '{' ; renvoie (contenu, indice après '}')."""
    assert s[i] == "{", s[i:i + 20]
    n, j = 1, i + 1
    while n:
        if s[j] == "\\":
            j += 2
            continue
        n += {"{": 1, "}": -1}.get(s[j], 0)
        j += 1
    return s[i + 1:j - 1], j


def _echap(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def maths(s: str) -> str:
    """LaTeX mathématique en ligne → HTML (Qt StyledText : <sub>, <sup>, <i>)."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:], re.S)
            if m is None:
                break
            cmd = m.group(1)
            i += len(m.group(0))
            if cmd in ("mathrm", "text", "mathit", "mathbf", "operatorname", "textrm", "mathcal"):
                a, i = _accolade(s, i)
                out.append(maths(a))
            elif cmd == "frac":
                a, i = _accolade(s, i)
                b, i = _accolade(s, i)
                out.append(f"{maths(a)}/{maths(b)}")
            elif cmd == "dot":
                while s[i] == " ":
                    i += 1
                if s[i] == "{":
                    a, i = _accolade(s, i)
                else:
                    a, i = s[i], i + 1
                out.append(maths(a) + "\u0307")
            elif cmd in ("left", "right", "big", "Big", "bigl", "bigr"):
                pass
            elif cmd in (",", ";", ":", " ", "!"):
                out.append(" " if cmd != "!" else "")
            elif cmd in GREC:
                out.append(GREC[cmd])
            else:
                out.append(cmd)
        elif c in "_^":
            i += 1
            if s[i] == "{":
                a, i = _accolade(s, i)
            elif s[i] == "\\":
                m = re.match(r"\\[A-Za-z]+", s[i:])
                a, i = m.group(0), i + len(m.group(0))
            else:
                a, i = s[i], i + 1
            t = "sub" if c == "_" else "sup"
            out.append(f"<{t}>{maths(a)}</{t}>")
        elif c in "{}":
            i += 1
        elif c == "~":
            out.append(" ")
            i += 1
        else:
            out.append(_echap(c))
            i += 1
    return "".join(out)


def html(s: str) -> str:
    """Texte LaTeX (paragraphe ou cellule) → HTML simple."""
    s = s.strip()
    out, i = [], 0
    while i < len(s):
        if s.startswith("\\(", i):
            j = s.index("\\)", i)
            out.append(maths(s[i + 2:j]))
            i = j + 2
            continue
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:], re.S)
            if m is None:
                break
            cmd = m.group(1)
            i += len(m.group(0))
            if cmd in ("textbf", "emph", "textit", "texttt", "rp", "textsuperscript", "textsubscript"):
                a, i = _accolade(s, i)
                tag = {"textbf": "b", "emph": "i", "textit": "i", "texttt": "tt", "textsuperscript": "sup",
                       "textsubscript": "sub"}.get(cmd)
                out.append(f"<{tag}>{html(a)}</{tag}>" if tag else html(a))
            elif cmd == "href":
                u, i = _accolade(s, i)
                u = re.sub(r"\\([%#&_])", r"\1", u)
                a, i = _accolade(s, i)
                out.append(f'<a href="{u}">{html(a)}</a>')
            elif cmd in ("%", "&", "_", "#", "$"):
                out.append(_echap(cmd))
            elif cmd == "\\":
                out.append("<br/>")
            elif cmd in ("ldots", "dots"):
                out.append("…")
            elif cmd in ("label", "hypertarget"):
                _, i = _accolade(s, i)
            elif cmd in (" ", ","):
                out.append(" ")
            else:
                out.append("")
        elif s.startswith("---", i):
            out.append("—")
            i += 3
        elif s.startswith("--", i):
            out.append("–")
            i += 2
        elif c == "~":
            out.append("\u00a0")
            i += 1
        elif c in "{}":
            i += 1
        else:
            out.append(_echap(c))
            i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


STATUTS = ("LIT", "DER", "CAL", "PROP", "HYP", "MES")


def statuts(texte: str) -> list[str]:
    return [s for s in STATUTS if re.search(rf"\b{s}\b", texte)]


def _longtable(corps: str) -> dict:
    """En-têtes (minipage) et lignes d'un longtable de pandoc."""
    entetes = [html(m) for m in re.findall(r"\\begin\{minipage\}\[b\]\{\\linewidth\}\\raggedright\s*(.*?)\s*\\end\{minipage\}",
                                          corps, re.S)]
    if "\\endlastfoot" in corps:
        lignes_txt = corps.split("\\endlastfoot", 1)[1]
    else:
        lignes_txt = corps.split("\\midrule\\noalign{}", 1)[1]
    if not entetes:                       # en-têtes sur une seule ligne, sans minipage
        t = re.search(r"\\toprule\\noalign\{\}\s*(.*?)\\\\\s*\\midrule", corps, re.S)
        entetes = [html(c) for c in re.split(r"(?<!\\)&", t.group(1))] if t else []
    lignes_txt = lignes_txt.replace("\\bottomrule\\noalign{}", "").replace("\\end{longtable}", "")
    lignes = []
    for brute in re.split(r"\\\\\s*\n", lignes_txt):
        brute = brute.strip()
        if not brute:
            continue
        cellules = re.split(r"(?<!\\)&", brute)
        lignes.append([html(c) for c in cellules])
    return {"entetes": entetes, "lignes": lignes}


def _liste(corps: str, ordonnee: bool) -> dict:
    corps = re.sub(r"\\def\\labelenumi\{.*?\}\n", "", corps)
    corps = corps.replace("\\tightlist", "")
    elements = [html(x) for x in re.split(r"\\item\s", corps)[1:]]
    return {"type": "liste", "ordonnee": ordonnee, "elements": elements}


def blocs_section(corps: str, id_section: str, compteur: list) -> list[dict]:
    """Découpe le corps d'une section en blocs, dans l'ordre."""
    jetons = re.split(r"(\\begin\{longtable\}.*?\\end\{longtable\}|\\\[.*?\\\]|\\begin\{enumerate\}.*?\\end\{enumerate\}"
                      r"|\\begin\{itemize\}.*?\\end\{itemize\}|\\begin\{figure\}.*?\\end\{figure\})", corps, flags=re.S)
    blocs = []
    for j in jetons:
        if not j.strip():
            continue
        if j.startswith("\\begin{longtable}"):
            t = _longtable(j)
            e = [x.lower() for x in t["entetes"]]
            if e[:3] == ["reçoit", "calcule", "transmet"]:
                blocs.append({"type": "chaine", "recoit": t["lignes"][0][0], "calcule": t["lignes"][0][1],
                              "transmet": t["lignes"][0][2]})
            elif e[:3] == ["terme", "sens", "origine"]:
                blocs.append({"type": "termes", "lignes": [{"terme": l[0], "sens": l[1], "origine": l[2],
                                                            "statuts": statuts(l[2])} for l in t["lignes"]]})
            else:
                blocs.append({"type": "tableau", **t})
        elif j.startswith("\\["):
            compteur[0] += 1
            latex = j[2:-2].strip()
            blocs.append({"type": "equation", "latex": latex, "id": f"{id_section}_{compteur[0]}"})
        elif j.startswith("\\begin{enumerate}"):
            blocs.append(_liste(j[len("\\begin{enumerate}"):-len("\\end{enumerate}")], True))
        elif j.startswith("\\begin{itemize}"):
            blocs.append(_liste(j[len("\\begin{itemize}"):-len("\\end{itemize}")], False))
        elif j.startswith("\\begin{figure}"):
            img = re.search(r"\\includegraphics\[.*?\]\{(.*?)\}", j).group(1)
            cap = re.search(r"\\caption\{(.*?)\}\\label", j, re.S)
            blocs.append({"type": "figure", "image": Path(img).name + ".png", "legende": html(re.sub(r"\$(.*?)\$", r"\\(\1\\)", cap.group(1))) if cap else ""})
        else:
            for p in re.split(r"\n\s*\n", j):
                p = p.strip()
                if not p or p.startswith("\\hypertarget") or p.startswith("%"):
                    continue
                m = re.match(r"\\emph\{Diagram: (.*)\}$", p, re.S)
                if m:
                    t = html(m.group(1))
                    image = next((f for cle, f in SCHEMAS if t.startswith(html(cle))), None)
                    blocs.append({"type": "schema", "image": image, "legende": t})
                    continue
                q = re.match(r"\\textbf\{Question\s*:\s*(.*)\}$", p, re.S)
                if q:
                    blocs.append({"type": "question", "html": html(q.group(1))})
                    continue
                titre = None
                if p.startswith("\\textbf{"):
                    a, k = _accolade(p, len("\\textbf"))
                    titre = html(a)
                    reste = p[k:].strip()
                    blocs.append({"type": "texte", "titre": titre, "html": html(reste)})
                else:
                    blocs.append({"type": "texte", "html": html(p)})
    return regrouper(blocs)


def regrouper(blocs: list[dict]) -> list[dict]:
    """Un titre gras suivi d'une équation = une loi (repliée dans l'application) avec ses phrases et ses termes."""
    out, i = [], 0
    while i < len(blocs):
        b = blocs[i]
        k = i + 1
        while k < len(blocs) and blocs[k]["type"] == "texte" and not blocs[k].get("titre"):
            k += 1
        if b["type"] == "texte" and b.get("titre") and k < len(blocs) and blocs[k]["type"] == "equation":
            loi = {"type": "loi", "titre": b["titre"], "intro": b["html"], "blocs": blocs[i + 1:k]}
            i = k
            while i < len(blocs) and (blocs[i]["type"] in ("equation", "termes")
                                      or (blocs[i]["type"] == "texte" and not blocs[i].get("titre"))):
                loi["blocs"].append(blocs[i])
                i += 1
                if loi["blocs"][-1]["type"] == "termes":
                    break
            loi["statuts"] = sorted({s for x in loi["blocs"] if x["type"] == "termes" for l in x["lignes"]
                                     for s in l["statuts"]}, key=STATUTS.index)
            if not any(x["type"] == "termes" for x in loi["blocs"]):   # loi sans tableau de termes : statuts du texte
                loi["statuts"] = statuts(" ".join(x.get("html", "") for x in loi["blocs"]))
            out.append(loi)
        else:
            out.append(b)
            i += 1
    return out


def lire_document() -> dict:
    tex = TEX.read_text(encoding="utf-8")
    corps = tex.split("\\begin{document}", 1)[1].split("\\end{document}", 1)[0]
    # commandes de mise en page seule (sauts, coupures autorisées), sans texte
    corps = re.sub(r"\\needspace\{[^}]*\}\n?", "", corps).replace("\\clearpage", "").replace("\\allowbreak{}", "")
    morceaux = re.split(r"\\section\{", corps)[1:]
    sections = []
    for m in morceaux:
        titre_brut, k = _accolade("{" + m, 0)
        titre = html(re.sub(r"\\label\{.*?\}", "", titre_brut))
        reste = m[k - 1:].lstrip("}").strip()
        reste = re.sub(r"^\}\s*", "", reste)
        reste = re.sub(r"\\hypertarget\{[^}]*\}\{%\s*$", "", reste, flags=re.M)
        st = re.match(r"Station (\d+) — (.*)", titre)
        if st:
            ident, num, nom = f"station{st.group(1)}", int(st.group(1)), st.group(2)
        else:
            ident = re.sub(r"[^a-z0-9]+", "_", titre.lower().translate(str.maketrans("éèêàçùôîâ", "eeeacuoia"))).strip("_")
            num, nom = None, titre
        c = [0]
        blocs = blocs_section(reste, ident, c)
        q = next((b["html"] for b in blocs if b["type"] == "question"), None)
        sections.append({"id": ident, "titre": titre, "nom": nom, "station": num, "question": q,
                         "blocs": [b for b in blocs if b["type"] != "question"]})
    return {"source": "reference_python_v6/documentation/modele_physique_v6.tex",
            "version_modele": re.search(r"version (6\.\d+\.\d+)", tex).group(1),
            "empreinte_source": hashlib.sha256(tex.encode("utf-8")).hexdigest(), "sections": sections}


def glossaire(doc: dict) -> list[dict]:
    s = next(x for x in doc["sections"] if x["id"] == "glossaire_des_symboles")
    t = next(b for b in s["blocs"] if b["type"] == "tableau")
    return [{"symbole": l[0], "sens": l[1], "unite": l[2], "stations": [int(v) for v in re.findall(r"\d+", l[3])]}
            for l in t["lignes"]]


def sources(doc: dict) -> dict:
    s = next(x for x in doc["sections"] if x["id"] == "sources")
    t = next(b for b in s["blocs"] if b["type"] == "tableau")
    col = {re.sub(r"\s+", " ", e).lower(): k for k, e in enumerate(t["entetes"])}
    def lire(l, *noms):
        k = next((col[n] for n in noms if n in col), None)
        return l[k] if k is not None else ""
    lignes = []
    for brute in t["lignes"]:
        l = [lire(brute, "équation ou mécanisme", "objet"), lire(brute, "station"), lire(brute, "source"),
             lire(brute, "statut")]
        doi = re.findall(r'href="https://doi\.org/([^"]+)"', l[2])
        lignes.append({"objet": l[0], "station": l[1], "source": l[2], "statut": l[3], "doi": doi,
                       "pourquoi": lire(brute, "pourquoi cette source"), "lecture": lire(brute, "lecture"),
                       "statuts": statuts(l[3]) or (["LIT"] if "LIT" in l[3] else [])})
    listes = {}                           # chaque liste, sous le titre qui la précède
    titre = ""
    for b in s["blocs"]:
        titre = b.get("titre", titre)
        if b["type"] == "liste":
            listes[titre] = b["elements"]
    return {"lignes": lignes, "a_verifier": next((v for k, v in listes.items() if "vérifier" in k), []),
            "lecture": next((v for k, v in listes.items() if "Lecture" in k), [])}


def ablation() -> dict:
    """Les briques de l'étude d'ablation (densif6/analyse/ablation.py) et les résultats de l'étude complète (v6.7)."""
    sys.path.insert(0, str(RACINE / "reference_python_v6"))
    from densif6.analyse import ablation as ab
    dossier = sorted((RACINE / "reference_python_v6" / "resultats").glob("*_ablation"))[-1]
    D = json.loads((dossier / "ablation.json").read_text(encoding="utf-8"))
    essais = json.loads((RACINE / "contenu6" / "donnees" / "essais.json").read_text(encoding="utf-8"))["essais"]
    planche = {e["code"]: e["echantillon"] for e in essais if e["code"] in D["reference"]["brut0"]["pieces"]}
    arr = lambda x: None if x is None else float(f"{x:.4g}")
    champs = {"courbe": "courbe_rms_log", "maintien": "maintien_rms", "eApres": "e_apres_rms_mm", "eau": "eau_rms_pts"}
    niveau = lambda s: {k: arr(s[c]) for k, c in champs.items()}
    def horsDomaine(d):
        x = ab.extrapolation(d)
        return None if x is None else {"courbe": arr(x["courbe"]), "maintien": arr(x["maintien"]), "eApres": arr(x["epaisseur"])}
    bilan = {b["cle"]: b["conclusion"] for b in ab.bilan(D, planche)}
    briques = []
    for cle, station, nom, rempl, reglages in ab.BRIQUES:
        d = D[cle]
        briques.append({"cle": cle, "station": station, "nom": nom, "remplacement": rempl, "reglages": reglages,
                        "conclusion": bilan[cle], "recalibre": niveau(d["recalibre0"]), "extrapole": horsDomaine(d),
                        "compensation": ab.compensation(d, D["reference"])})
    ref = D["reference"]
    return {"source": f"reference_python_v6/densif6/analyse/ablation.py et resultats/{dossier.name}", "n_couches": 20,
            "reference": {"recalibre": niveau(ref["recalibre0"]), "extrapole": horsDomaine(ref)}, "briques": briques}


def equations(doc: dict) -> list[tuple[str, str]]:
    return [(b["id"], b["latex"]) for s in doc["sections"] for b in _tous(s["blocs"]) if b["type"] == "equation"]


def _tous(blocs):
    for b in blocs:
        yield b
        if b["type"] == "loi":
            yield from _tous(b["blocs"])


def latex_mathtext(latex: str) -> str:
    """Adapte le LaTeX du document à mathtext (sans changer ce qu'il dit)."""
    t = latex.replace("\\text{", "\\mathrm{").replace("\\operatorname{", "\\mathrm{")
    t = t.replace("\\;", "\\ ").replace("\\langle", "\\langle ").replace("\\rangle", "\\rangle ")
    t = re.sub(r"\\mathrm\{([^}]*)\}", lambda m: "\\mathrm{" + m.group(1).replace(" ", "\\ ") + "}", t)
    t = t.replace("isolé", "isol\\acute{e}")
    t = t.replace("\\lvert", "|").replace("\\rvert", "|").replace("\\tfrac", "\\frac").replace("\\dfrac", "\\frac")
    return t


def rendre_svg(latex: str, couleur: str) -> bytes:
    import io
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams.update({"mathtext.fontset": "cm", "svg.fonttype": "path", "svg.hashsalt": "densif6",
                                "svg.id": None})
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${latex_mathtext(latex)}$", fontsize=17, color=couleur)
    tampon = io.BytesIO()
    fig.savefig(tampon, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.04,
                metadata={"Date": None, "Creator": None})
    plt.close(fig)
    return tampon.getvalue()


def construire(verifier: bool = False) -> int:
    doc = lire_document()
    fichiers = {
        SORTIE / "document.json": json.dumps(doc, ensure_ascii=False, indent=1).encode("utf-8"),
        SORTIE / "glossaire.json": json.dumps({"symboles": glossaire(doc)}, ensure_ascii=False, indent=1).encode("utf-8"),
        SORTIE / "sources.json": json.dumps(sources(doc), ensure_ascii=False, indent=1).encode("utf-8"),
    }
    fichiers[SORTIE / "ablation.json"] = json.dumps(ablation(), ensure_ascii=False, indent=1).encode("utf-8")
    for f in FIG.glob("*.png"):
        fichiers[SORTIE / "figures" / f.name] = f.read_bytes()
    for ident, latex in equations(doc):
        for nom, c in COULEURS.items():
            fichiers[EQ / f"{ident}_{nom}.svg"] = rendre_svg(latex, c)
    if verifier:
        diff = [p for p, b in fichiers.items() if not p.exists() or p.read_bytes() != b]
        for p in diff:
            print(f"pas à jour : {p.relative_to(RACINE)}")
        print("contenu à jour" if not diff else f"{len(diff)} fichier(s) à reconstruire : python outils/contenu.py")
        return 1 if diff else 0
    for p, b in fichiers.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    n_eq = len(equations(doc))
    print(f"{len(doc['sections'])} sections, {n_eq} équations ({2 * n_eq} SVG), "
          f"{len(glossaire(doc))} symboles, {len(sources(doc)['lignes'])} sources")
    return 0


if __name__ == "__main__":
    sys.exit(construire("--verifier" in sys.argv))
