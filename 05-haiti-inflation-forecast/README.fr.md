# Haïti : prévoir l'inflation, et savoir quand douter

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-inflation-forecast)

![Tableau de bord](../images/haiti-inflation-forecast-fr.png)

Un modèle entraîné sur 172 pays prévoit l'inflation haïtienne de 1 à 12 mois, avec un test strict depuis 2016. Ce projet pourrait être utile à la BRH, au MEF, à l'IHSI et aux entreprises.

## Résultats

| Erreur moyenne, en points d'inflation (Haïti, 2016 à 2026) | 1 mois | 3 mois | 6 mois | 12 mois |
|---|---|---|---|---|
| Modèle mondial (LightGBM) | **0,76** | **2,34** | 4,63 | 8,79 |
| Méthode simple (le rythme des 12 derniers mois continue) | 0,96 | 2,58 | 4,69 | **8,25** |
| Autorégressif | 0,81 | 2,54 | 4,74 | 8,55 |
| SARIMA | 0,86 | 2,54 | 5,06 | 9,68 |

- Seul le gain à un mois sur la méthode simple est statistiquement établi (p = 0,04).
- Dans 94 autres pays à inflation de 10 à 60 %, le modèle réduit l'erreur de 15 à 27 % à tous les horizons.
- Prévision : environ 20 % en février et mars 2027, puis 16 % en novembre 2027 (fourchette à 80 % : 8 à 25 %).
- Une hausse de 10 % du dollar ajoute environ 2,3 points aux prix en six mois (intervalle à 95 % : 0,9 à 3,7).

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

Le calcul prend environ une minute sur 4 cœurs et écrit `output/haiti-inflation-forecast.json`. Il s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue. `python extract.py` télécharge des données mondiales fraîches.

## Méthode

1. `sql/01_staging.sql` raccorde les séries de prix d'Haïti de la Banque mondiale et de la BRH, qui sont le même indice à un facteur constant près.
2. `model.py` : un modèle LightGBM quantile par horizon. Chaque variable est centrée sur le rythme des 12 derniers mois et divisée par la volatilité du pays.
3. Test : le modèle est réentraîné chaque janvier avec les seules données antérieures, puis appliqué à chaque mois de l'année. Les réglages n'ont pas été ajustés sur Haïti.
4. Effet du dollar : régression à retards échelonnés sur Haïti, 1998 à 2026, erreurs types HAC.

## Limites

- À 12 mois, la fourchette à 80 % n'a contenu la vraie valeur que 60 % du temps en Haïti, et les surprises vont surtout vers le haut.
- Aucune méthode testée n'a vu venir le pic de 2022. Le prix à la pompe, l'insécurité et les décisions politiques ne sont pas dans le modèle.
- Le test utilise les séries d'aujourd'hui, pas leur première publication.

## Données

Indice des prix et taux de change BRH et IHSI. Banque mondiale, Global Economic Monitor (CC BY 4.0).
