"""Infobulles du glossaire (refonte R4) : les termes du glossaire deviennent des liens discrets dans les textes ;
survolés, ils montrent leur définition (contenu/explications/glossaire.json)."""
from __future__ import annotations

import html
import re

from .. import moteurs, theme

_INDEX: list[tuple[str, dict]] | None = None


def _index() -> list[tuple[str, dict]]:
    global _INDEX
    if _INDEX is None:
        paires = []
        for t in moteurs.glossaire():
            for s in t["symboles"]:
                if len(s) >= 2:                     # pas les lettres seules (E, M…) : trop de faux repérages
                    paires.append((s, t))
        _INDEX = sorted(paires, key=lambda p: -len(p[0]))
    return _INDEX


def infobulle(cle: str) -> str | None:
    """Définition (HTML court) du terme dont le nom ou un symbole vaut cle."""
    for t in moteurs.glossaire():
        if cle == t["terme"] or cle in t["symboles"]:
            return f"<b>{html.escape(t['terme'])}</b><br>{html.escape(t['definition'])}"
    return None


def enrichir(texte: str) -> str:
    """Texte brut → HTML où la première occurrence de chaque terme du glossaire est un lien « gl:<terme> »."""
    s = html.escape(texte)
    vus = set()
    for sym, t in _index():
        if t["terme"] in vus:
            continue
        e = re.escape(html.escape(sym))
        motif = re.compile(rf"(?<![\w>]){e}(?![\w<])")
        m = motif.search(s)
        if m and "<a " not in s[max(0, m.start() - 60):m.start()].split("</a>")[-1]:
            lien = (f"<a href='gl:{html.escape(t['terme'], quote=True)}' style='color:{theme.ENCRE}; "
                    f"text-decoration: none; border-bottom: 1px dotted {theme.DISCRET};'>{m.group(0)}</a>")
            s = s[:m.start()] + lien + s[m.end():]
            vus.add(t["terme"])
    return s


def relier_infobulles(label) -> None:
    """Un QLabel en texte riche affiche la définition quand on survole un lien « gl: »."""
    from PySide6.QtGui import QCursor
    from PySide6.QtWidgets import QToolTip

    def survol(lien: str):
        if lien.startswith("gl:"):
            d = infobulle(lien[3:])
            if d:
                QToolTip.showText(QCursor.pos(), d, label)
        else:
            QToolTip.hideText()

    from PySide6.QtCore import Qt
    label.setTextFormat(Qt.RichText)
    label.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.TextSelectableByMouse)
    label.linkHovered.connect(survol)
