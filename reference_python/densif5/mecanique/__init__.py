"""Mécanique d'une couche : élastique, effondrement (plateau), densification, assemblage.

Une couche est un solide cellulaire (🔵 Gibson & Ashby 1997) de densité relative
ρr = ρ0 / ρs, dont la paroi a le module transverse Es(T, M) (materiau/paroi.py).
Contraintes en MPa (compression > 0), déformations nominales.
"""
