# Haïti : pourquoi un enfant sur dix-neuf meurt avant 5 ans

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-child-survival)

![Tableau de bord](../images/haiti-child-survival-fr.png)

Haïti comparé à 18 pays qui avaient une mortalité infantile et un revenu proches en 2000. Cette étude pourrait être utile au MSPP, à l'UNICEF, à l'OPS, à la Banque mondiale et à l'IHE.

## Résultats

- La mortalité avant 5 ans est passée de 103 à 53 pour 1 000 naissances entre 2000 et 2024. Au rythme médian des pays comparables, elle serait de 39.
- L'écart représente environ 73 000 décès de 2001 à 2024, sans compter 2010.
- 42 % des accouchements sont assistés par du personnel qualifié, moins que dans chacun des 18 pays (médiane : 76 %).
- Pneumonie, diarrhée, prématurité, asphyxie et infections du nouveau-né font 60 % des décès.
- L'objectif 2030 (25 pour 1 000) demande une baisse de 12,5 % par an, contre 2,9 % depuis 2014. Au rythme actuel, il serait atteint vers 2050.
- L'estimation 2024 de l'ONU va de 34 à 83, car la dernière enquête que nous avons trouvée date de 2016-2017.

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

`run.py` lit `data/` et écrit `output/haiti-child-survival.json`. Il s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue. `python extract.py` télécharge des données fraîches ; les résultats peuvent alors différer un peu du texte.

## Méthode

1. Pays comparables : de 75 à 130 décès pour 1 000 naissances en 2000, revenu par habitant entre la moitié et le double de celui d'Haïti, plus d'un million d'habitants.
2. Écart : le niveau d'Haïti en 2000 suit la baisse médiane de ces pays. La différence de chaque année est multipliée par les naissances. L'année 2010 (séisme) est retirée.
3. Avec des critères plus larges ou plus stricts (9 à 22 pays), le total reste entre 68 000 et 73 000.

## Limites

- Les valeurs récentes sont des estimations de l'ONU, pas des décès enregistrés.
- Comparer des pays ne prouve pas une cause.
- Les chiffres par département datent de 2016-2017 et leurs marges d'erreur se recoupent souvent.

## Données

Banque mondiale WDI (CC BY 4.0), dont les séries UN IGME, OMS/UNICEF et JMP. Observatoire mondial de la santé de l'OMS. The DHS Program, EMMUS-VI 2016-2017, via HDX.
