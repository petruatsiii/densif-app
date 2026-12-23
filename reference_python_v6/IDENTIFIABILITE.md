### Sensibilité de chaque bloc de données (variation relative pour +1 % sur la constante)

| Constante | courbes | maintiens | épaisseurs après sortie | incertitude relative |
|---|---|---|---|---|
| volume_activation_nm3 | 0.0190 | 0.0297 | 0.0242 | 1.0 % |
| rapport_caoutchouc_paroi | 0.0410 | 0.0166 | 0.0467 | 0.9 % |
| facteur_eau_en_place | 0.1617 | 0.0969 | 0.0966 | 0.2 % |
| tau_fixation_vapeur_180C_s | 0.0002 | 0.0146 | 0.0269 | 2.1 % |
| fraction_contacts_elastiques | 0.0061 | 0.0631 | 0.2528 | 0.3 % |

### Corrélations entre constantes (|r| > 0.9 : elles se compensent)

| | volume_activation_nm3 | rapport_caoutchouc_paroi | facteur_eau_en_place | tau_fixation_vapeur_180C_s | fraction_contacts_elastiques |
|---|---|---|---|---|---|
| volume_activation_nm3 | +1.00 | +0.03 | +0.02 | +0.47 | -0.16 |
| rapport_caoutchouc_paroi | +0.03 | +1.00 | +0.49 | +0.16 | -0.70 |
| facteur_eau_en_place | +0.02 | +0.49 | +1.00 | +0.12 | -0.53 |
| tau_fixation_vapeur_180C_s | +0.47 | +0.16 | +0.12 | +1.00 | -0.61 |
| fraction_contacts_elastiques | -0.16 | -0.70 | -0.53 | -0.61 | +1.00 |

Conditionnement de J^T J : 277