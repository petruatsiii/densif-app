### Sensibilité de chaque bloc de données (variation relative pour +1 % sur la constante)

| Constante | courbes | maintiens | épaisseurs après sortie | incertitude relative |
|---|---|---|---|---|
| seuil_paroi_MPa | 0.0157 | 0.0076 | 0.0113 | 2.3 % |
| rapport_caoutchouc_paroi | 0.0297 | 0.0154 | 0.0262 | 2.2 % |
| lignine_k | 0.1188 | 0.0934 | 0.0713 | 0.4 % |
| facteur_matrice_en_place | 0.0314 | 0.0055 | 0.0104 | 2.0 % |
| tau_fixation_vapeur_180C_s | 0.0009 | 0.0173 | 0.0163 | 3.9 % |
| volume_activation_nm3 | 0.0020 | 0.0219 | 0.0231 | 1.4 % |
| dispersion_fixation | 0.0018 | 0.0090 | 0.0158 | 3.5 % |
| fraction_contacts_elastiques | 0.0054 | 0.0666 | 0.1250 | 0.9 % |

### Corrélations entre constantes (|r| > 0.9 : elles se compensent)

| | seuil_paroi_MPa | rapport_caoutchouc_paroi | lignine_k | facteur_matrice_en_place | tau_fixation_vapeur_180C_s | volume_activation_nm3 | dispersion_fixation | fraction_contacts_elastiques |
|---|---|---|---|---|---|---|---|---|
| seuil_paroi_MPa | +1.00 | -0.19 | +0.15 | -0.06 | +0.29 | -0.29 | -0.20 | -0.13 |
| rapport_caoutchouc_paroi | -0.19 | +1.00 | +0.45 | -0.60 | -0.06 | -0.11 | +0.15 | -0.45 |
| lignine_k | +0.15 | +0.45 | +1.00 | +0.11 | +0.06 | -0.19 | -0.00 | -0.51 |
| facteur_matrice_en_place | -0.06 | -0.60 | +0.11 | +1.00 | -0.17 | +0.14 | +0.08 | +0.28 |
| tau_fixation_vapeur_180C_s | +0.29 | -0.06 | +0.06 | -0.17 | +1.00 | -0.29 | -0.69 | -0.73 |
| volume_activation_nm3 | -0.29 | -0.11 | -0.19 | +0.14 | -0.29 | +1.00 | +0.21 | +0.43 |
| dispersion_fixation | -0.20 | +0.15 | -0.00 | +0.08 | -0.69 | +0.21 | +1.00 | +0.60 |
| fraction_contacts_elastiques | -0.13 | -0.45 | -0.51 | +0.28 | -0.73 | +0.43 | +0.60 | +1.00 |

Conditionnement de J^T J : 641