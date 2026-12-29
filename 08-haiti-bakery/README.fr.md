# Avant de me lancer : où ouvrir une boulangerie en Haïti ?

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-bakery)

![Tableau de bord](../images/haiti-bakery-fr.png)

Une personne veut ouvrir une boulangerie : où la demande est-elle la plus grande, combien coûte un pain à fabriquer, combien faut-il en vendre par jour ? Cette étude pourrait être utile aux entrepreneurs, aux institutions de microfinance et aux incubateurs.

## Résultats

- La farine représente 82 % du coût des ingrédients.
- Les ingrédients d'un pain coûtent de 9,6 gourdes (Saint-Raphaël) à 20 gourdes (Anse-à-Pîtres).
- Avec les hypothèses de départ, il faut vendre 563 pains par jour pour couvrir les charges.
- Arcahaie, Léogâne et Tabarre ont le plus d'habitants par boulangerie recensée (à Arcahaie aucune n'est inscrite : probable manque de la carte).
- La farine importée a connu jusqu'à +161 % en un an.

## Fichiers à ouvrir

- **Excel** : [`excel/haiti-bakery.xlsx`](excel/haiti-bakery.xlsx), avec formules, graphiques, recommandations et simulateur (cases jaunes modifiables).
- **Tableau** : [`tableau/haiti-bakery.twbx`](tableau/haiti-bakery.twbx), tableau de bord prêt à ouvrir.

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

```bash
python excel.py
```

## Méthode

Coût d'un pain à partir d'une recette supposée et des prix médians de 2026 sur 44 marchés ; chaque commune est rattachée au marché le plus proche ; classement des communes d'au moins 100 000 habitants et suffisamment cartographiées. `run.py` contrôle les données puis écrit `output/haiti-bakery.json` ; `excel.py` construit le classeur. `prepare.py` recrée les tables de `data/` à partir des fichiers publics.

## Limites

OpenStreetMap ne recense que 254 boulangeries : la concurrence réelle, surtout informelle, est bien plus forte. Recette, prix de vente, charges, investissement et prix de la levure sont des hypothèses. Le classement sert à choisir où aller voir, pas où investir.

## Données

PAM / WFP Global Food Prices, CC BY 3.0 IGO. OCHA, population 2024 par commune, CC BY 3.0 IGO. Limites des communes : OCHA. © les contributeurs d'OpenStreetMap (export HOTOSM), ODbL : `data/points.csv.gz` est sous cette licence.
