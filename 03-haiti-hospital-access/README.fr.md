# Haïti : à combien de temps est l'hôpital le plus proche ?

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-hospital-access)

![Tableau de bord](../images/haiti-hospital-access-fr.png)

Temps de trajet estimé par la route entre 37 983 zones habitées et l'hôpital le plus proche, et les dix centres de santé à renforcer en premier. Cette étude pourrait être utile au MSPP, à l'OPS, à l'UNICEF, à l'OIM et aux ONG médicales.

## Résultats

- Au mieux, 78 % de la population est à moins d'une heure d'un hôpital ; 2,6 millions de personnes ne le sont pas, dont 840 000 à plus de deux heures.
- Seuls 39 % du Sud-Est sont à moins d'une heure, contre 91 % de l'Ouest.
- Renforcer dix centres existants placerait 616 000 personnes de plus à moins d'une heure. Thiotte et Thomassique sont choisis dans tous les scénarios testés.
- Si les routes sont deux fois plus lentes, la couverture tombe à 58 %.
- Sans l'hôpital universitaire de Mirebalais, 280 000 personnes passent en moyenne de 53 à 79 minutes.

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

`run.py` utilise les fichiers de `data/` et écrit `output/haiti-hospital-access.json`. Il s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue.

Pour tout reconstruire à partir des sources brutes (environ 80 secondes), les enregistrer dans un même dossier sous les noms indiqués en tête de `prepare.py`, puis :

```bash
python prepare.py <dossier>
```

`make_map.py` simplifie les contours des communes pour la carte web.

## Méthode

1. Hôpitaux : 64 issus du fichier OPS et 20 ajoutés depuis OpenStreetMap après vérification (`data/hospital_additions.csv`). Les positions fausses sont corrigées ou écartées, avec la raison (`data/hospital_fixes.csv`).
2. Temps de trajet : plus courts chemins de Dijkstra sur 46 000 km de routes et sentiers OpenStreetMap, de 45 km/h sur les nationales à 4 km/h à pied, marche jusqu'à la première route comprise.
3. Population : grille Kontur de 400 m, ajustée à la population officielle 2024 de chaque commune.
4. Sites : sélection pas à pas parmi 117 centres, refaite avec des vitesses divisées par deux, multipliées par 1,5, et un seuil de deux heures.

## Limites

- Les vitesses sont des hypothèses. À vitesse réduite de moitié, seuls 2 des 10 sites restent les mêmes.
- La liste décrit les hôpitaux recensés, pas ceux qui sont ouverts aujourd'hui. Mirebalais est annoncé fermé depuis avril 2025 et l'hôpital général n'a rouvert, partiellement, qu'en décembre 2026.
- OpenStreetMap mentionne à Thiotte et à Belle-Anse des hôpitaux qu'aucune autre source ne confirme. Ils ne sont pas comptés. Si celui de Thiotte fonctionne, la couverture du Sud-Est serait d'environ 53 % au lieu de 39 %.
- Les barrages, le coût du transport, la qualité des soins et les hôpitaux dominicains ne sont pas pris en compte.

## Données

Établissements de santé OPS/OMS (CC BY). Contributeurs OpenStreetMap, export HOT de décembre 2026 (ODbL ; les fichiers dérivés de `data/` gardent cette licence). Kontur Population (CC BY). COD-PS et COD-AB, population 2024 et limites CNIGS (CC BY-IGO). OIM DTM, cycle 14, juillet 2026.
