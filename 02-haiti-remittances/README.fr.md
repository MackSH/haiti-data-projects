# Diaspora : plus de dollars, moins de pouvoir d'achat

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-remittances)

![Tableau de bord](../images/haiti-remittances-fr.png)

Qu'achète vraiment l'argent envoyé en Haïti, et à quel point dépend-il des États-Unis ? Cette étude pourrait être utile à la BRH, au MEF, aux banques et aux maisons de transfert.

## Résultats

- Haïti a reçu 5,2 milliards de dollars en 2025-2026, un record, en hausse de 17 % sur un an.
- Entre 2022 et les 12 derniers mois, les dollars reçus ont augmenté de 58 %, mais le pouvoir d'achat total a baissé de 31 %. Un transfert moyen achète 51 % de moins.
- Les États-Unis représentent 80 % de l'argent, contre 69 % en 2017-2018. Une baisse de 10 % y représente environ 419 millions de dollars par an.
- Aucune rupture visible après la taxe américaine de 1 % sur les transferts en espèces (janvier 2026).
- Le frais fixe de 1,50 $ rapporte environ 43 millions de dollars par an et pèse surtout sur les petits envois.

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

Le script s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue. Il écrit `output/haiti-remittances.json`.

`extract.py` reconstruit les CSV à partir du classeur et des PDF de la BRH, enregistrés dans un même dossier sous les noms `tsc.xlsx`, `fx.pdf` et `ipc.pdf`.

## Méthode

1. Extraction de 10 feuilles Excel et 2 tableaux PDF vers des tables propres.
2. Contrôles : la somme des pays égale le total publié pour chacun des 109 mois, et les moyennes concordent.
3. Pouvoir d'achat : gourdes au taux moyen officiel, corrigées de l'indice des prix de l'IHSI. Les deux périodes durent douze mois, ce qui neutralise la saisonnalité.
4. Décomposition exacte de la variation : nombre, montant moyen, change et prix.
5. Saisonnalité : écart à une moyenne mobile centrée de douze mois.

## Limites

Les données couvrent les maisons de transfert, pas l'argent apporté en main propre. Le calcul suppose une conversion au taux officiel. Le total des frais est une estimation (nombre de transferts multiplié par 1,50 $). Le simulateur est mécanique et n'est pas une prévision.

## Données

Banque de la République d'Haïti : transferts par pays, taux de change, rapport sur les frais. IHSI : indice des prix à la consommation. Banque mondiale : importations de 2024 (BM.GSR.GNFS.CD).
