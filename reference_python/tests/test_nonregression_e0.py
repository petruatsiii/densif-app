"""Non-régression : les chiffres clés de l'exploration E0 ne changent pas sans qu'on le sache.
Référence : tests/reference_E0.json (régénérer avec `python test.py --nouvelle-reference`
UNIQUEMENT après un changement voulu, et le noter dans JOURNAL_V5.md)."""
import json
from pathlib import Path

import pytest

REF = Path(__file__).with_name("reference_E0.json")


def chiffres_cles(R) -> dict:
    out = {f"sigma_pl_{H}_{T:.0f}": g["sigma_pl_MPa"] for (H, T), g in R["groupes"].items()}
    out.update({f"E_app_{H}_{T:.0f}": g["E_app_MPa"] for (H, T), g in R["groupes"].items()})
    out["relax_tau_kww_s"] = R["relaxation_maitresse"]["tau_kww_s"]
    out["relax_beta_kww"] = R["relaxation_maitresse"]["beta_kww"]
    out["k_sys_max"] = R["machine"]["k_sys_max"]
    out.update({f"T_front_{H}_{T:.0f}": g["T_front_C"] for (H, T), g in R["groupes"].items()})
    return out


@pytest.mark.lent
def test_chiffres_cles_e0(exploration):
    if not REF.exists():
        pytest.skip("pas de référence enregistrée")
    ref = json.loads(REF.read_text(encoding="utf-8"))
    act = chiffres_cles(exploration)
    ecarts = {k: (ref[k], act.get(k)) for k in ref if act.get(k) is None or abs(act[k] / ref[k] - 1) > 0.005}
    assert not ecarts, (f"valeurs modifiées (référence, actuel) : {ecarts}. Normal si tu as changé un réglage "
                        f"(ex. raideur de la presse) : relance « python test.py --nouvelle-reference » et note-le "
                        f"dans JOURNAL_V5.md. Sinon, une modification du code a changé les résultats.")
