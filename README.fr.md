# Projets data pour Haïti et pour les entrepreneurs

[English version](README.md)

Huit projets avec des données publiques réelles : six en finance et en santé sur des questions concrètes des institutions haïtiennes, et deux pour les entrepreneurs, avec fichiers Excel et Tableau. Par Mackenson JOSEPH, data analyst. Tableaux de bord et diapositives : [mack-da.web.app](https://mack-da.web.app/portfolio).

![Tableau de bord de l'alerte choléra](images/haiti-cholera-alert-fr.png)

## Analyse de données

| Projet | Secteur | Résultat principal | Tableau de bord |
|---|---|---|---|
| [Ce que la gourde fait au prix de l'assiette](01-haiti-food-prices/README.fr.md) | Finance | Prix alimentaires multipliés par 4,8 entre 2015 et 2024 | [Voir](https://mack-da.web.app/projets/haiti-food-prices) |
| [Transferts de la diaspora et pouvoir d'achat](02-haiti-remittances/README.fr.md) | Finance | 5,2 milliards de dollars reçus, 31 % de pouvoir d'achat en moins qu'en 2022 | [Voir](https://mack-da.web.app/projets/haiti-remittances) |
| [Temps de trajet jusqu'à l'hôpital](03-haiti-hospital-access/README.fr.md) | Santé | 2,6 millions de personnes à plus d'une heure | [Voir](https://mack-da.web.app/projets/haiti-hospital-access) |
| [Survie des enfants face à 18 pays comparables](04-haiti-child-survival/README.fr.md) | Santé | 73 000 décès de plus depuis 2001 qu'à leur rythme | [Voir](https://mack-da.web.app/projets/haiti-child-survival) |

## Pour les entrepreneurs

| Projet | Question | Résultat principal | Fichiers | Tableau de bord |
|---|---|---|---|---|
| [Mon commerce : argent et clients perdus](07-retail-sales/README.fr.md) | Commerce existant | 733 clients réguliers silencieux depuis 6 mois | [Excel](07-retail-sales/excel/retail-sales.xlsx) · [Tableau](07-retail-sales/tableau/retail-sales.twbx) | [Voir](https://mack-da.web.app/projets/retail-sales) |
| [Où ouvrir une boulangerie](08-haiti-bakery/README.fr.md) | Avant de se lancer | 563 pains par jour pour ne rien perdre | [Excel](08-haiti-bakery/excel/haiti-bakery.xlsx) · [Tableau](08-haiti-bakery/tableau/haiti-bakery.twbx) | [Voir](https://mack-da.web.app/projets/haiti-bakery) |

## Data science

| Projet | Secteur | Résultat principal | Tableau de bord |
|---|---|---|---|
| [Prévoir l'inflation](05-haiti-inflation-forecast/README.fr.md) | Finance | Erreur réduite de 21 % à un mois, aucun gain à partir de six mois | [Voir](https://mack-da.web.app/projets/haiti-inflation-forecast) |
| [Alerte précoce des flambées de choléra](06-haiti-cholera-alert/README.fr.md) | Santé | 80 % des flambées repérées en suivant 5 départements sur 10 | [Voir](https://mack-da.web.app/projets/haiti-cholera-alert) |

## Outils

Python, SQL (DuckDB), pandas, statsmodels, scikit-learn, LightGBM, SciPy, Shapely, D3.js, Excel et Tableau.

## Exécuter un projet

Chaque dossier contient ses données, son SQL, son code Python et sa documentation. Par exemple :

```bash
cd 01-haiti-food-prices
```

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

Le script contrôle la qualité des données, s'arrête si un contrôle échoue, puis écrit ses résultats dans `output/`. Ces fichiers JSON alimentent les tableaux de bord.

## Données et licences

Chaque README cite ses sources et leurs licences. Les données restent sous la licence de leurs producteurs. En particulier, les fichiers tirés d'OpenStreetMap dans le projet 3 sont sous ODbL. Les limites sont indiquées dans chaque projet.
