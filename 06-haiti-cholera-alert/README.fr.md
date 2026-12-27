# Haïti : repérer les flambées de choléra quatre semaines avant

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-cholera-alert)

![Tableau de bord](../images/haiti-cholera-alert-fr.png)

Un modèle d'alerte précoce qui classe chaque semaine les dix départements d'Haïti selon leur risque de flambée de choléra, rejoué de 2013 à 2018. Ce projet pourrait être utile au MSPP / DELR, à l'OPS, à l'UNICEF, à la DINEPA et aux ONG médicales.

## Résultats

| | Modèle | Règle simple | Au hasard |
|---|---|---|---|
| Score de classement (AUC) | **0,79** | 0,68 | 0,50 |
| Flambées repérées, 3 départements suivis | **55 %** | 49 % | 30 % |
| Flambées repérées, 5 départements suivis | **80 %** | 64 % | 50 % |

- Le gain de score est de 0,11 (intervalle à 95 % : 0,05 à 0,18).
- Sous 5 % de risque annoncé (un tiers du temps), une flambée suit dans 2 % des cas. Au-dessus de 50 %, dans 46 %.
- La pluie n'apporte rien une fois connus les cas récents et la saison (0,79 avec ou sans).
- Après l'ouragan Matthew, le modèle plaçait en tête le Sud, le Sud-Est et la Grand'Anse. Les trois ont connu une flambée. Il a manqué l'Ouest.

Une flambée signifie que les cas des quatre semaines suivantes sont au moins le double de ceux des quatre dernières, avec au moins 20 cas. La règle simple classe les départements selon la hausse des deux dernières semaines.

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

Le calcul prend une dizaine de secondes et écrit `output/haiti-cholera-alert.json`. Il s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue. `prepare.py` reconstruit `data/` à partir des fichiers bruts.

## Méthode

1. `sql/01_features.sql` construit les cas récents, la tendance, les départements voisins, la pluie et la saison avec des fonctions fenêtres, en n'utilisant que ce qui était mesuré à la date de l'alerte.
2. Pour chaque année de 2013 à 2018, LightGBM est entraîné sur les seules années précédentes (3 110 prévisions au total).
3. L'incertitude vient d'un rééchantillonnage par blocs de 13 semaines.

## Limites

- Le modèle porte sur l'épidémie de 2010 à 2019. Il faut le réentraîner sur celle commencée en octobre 2022 avant tout usage réel.
- Le test suppose les cas connus à la fin de la semaine. Un retard de déclaration réduirait l'avance.
- Les cas sont suspects, pas confirmés en laboratoire. En 2017, la règle simple a fait légèrement mieux.

## Données

Cas suspects du MSPP par semaine et département, paquet R haitipkg (MIT). Pluie du PAM fondée sur CHIRPS, via HDX (CC BY). Population 2024 de COD-PS.
