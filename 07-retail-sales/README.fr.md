# Mon commerce : d'où vient l'argent, et quels clients je perds ?

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/retail-sales)

![Tableau de bord](../images/retail-sales-fr.png)

Un commerçant voit ses ventes stagner et veut savoir ce qui les porte, qui est en train de partir et quoi stocker. Faute de ventes publiques d'un commerce haïtien, l'étude utilise celles d'un commerçant en ligne britannique. La méthode pourrait être utile à tout commerçant qui note ses ventes.

## Résultats

- Les ventes n'ont progressé que de 1,6 % d'une année sur l'autre.
- 22 % des produits et 24 % des clients identifiés font 80 % des ventes.
- 733 clients réguliers n'ont rien commandé depuis 6 mois ; ils pesaient 1,25 million de livres l'année précédente.
- Sur les 100 meilleurs produits d'un automne, 53 restent dans les 100 premiers l'automne suivant.
- 38 % des ventes annuelles se font de septembre à novembre.

## Fichiers à ouvrir

- **Excel** : [`excel/retail-sales.xlsx`](excel/retail-sales.xlsx), avec formules, graphiques, recommandations et simulateur (cases jaunes modifiables).
- **Tableau** : [`tableau/retail-sales.twbx`](tableau/retail-sales.twbx), tableau de bord prêt à ouvrir.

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

Nettoyage (jours en double, frais et ajustements, commandes annulées en totalité), segments par récence, fréquence et montant, cohortes par mois de première commande, test de la saison suivante. `run.py` contrôle les données puis écrit `output/retail-sales.json` ; `excel.py` construit le classeur. `prepare.py` recrée `data/sales.csv.gz` à partir du fichier d'origine.

## Limites

Ce n'est pas un commerce haïtien et les données datent de 2009 à 2011. Le fichier ne contient ni coûts ni marges : la marge du simulateur est une hypothèse.

## Données

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (Daqing Chen), 1 067 371 lignes de factures, CC BY 4.0.
