# Haïti : ce que la gourde fait au prix de l'assiette

[English version](README.md) · [Tableau de bord et diapositives en ligne](https://mack-da.web.app/projets/haiti-food-prices)

![Tableau de bord](../images/haiti-food-prices-fr.png)

Quelle part d'une variation du change arrive dans les prix alimentaires en Haïti, en combien de temps, et où la même nourriture coûte-t-elle plus cher ? Cette étude pourrait être utile à la BRH, au MEF, à la CNSA et au PAM.

## Résultats

- Les prix alimentaires ont été multipliés par 4,8 entre 2015 et 2024, le dollar par 2,6. En dollars, la nourriture coûte 86 % de plus qu'en 2015.
- La transmission est de 35 % le même mois et de 67 % après trois mois (intervalle à 95 % : 51 à 83 %).
- La baisse de fin 2020 (−25 %) avait disparu en décembre 2021.
- En 2026, les marchés frontaliers et insulaires paient 13 à 18 % de plus que la moyenne de 59 marchés.
- L'effet du blocage de la route du Sud (juin 2021) est de +4,4 % et n'est pas statistiquement établi (p = 0,16).

## Exécuter

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

Le script s'arrête si un contrôle de `sql/02_quality_checks.sql` échoue. Il écrit `output/haiti-food-prices.json`.

## Méthode

1. `sql/01_staging.sql` : typage, classement local/importé, taux de change mensuel officiel de la BRH. Le taux implicite des données du PAM est écarté : il est faux de plus de 25 % pendant 9 mois et enregistre l'appréciation de 2020 avec un mois de retard.
2. Indice « time-product dummy », pour que les produits manquants et les unités locales ne faussent pas la tendance.
3. Régression à retards distribués pour la transmission, 2016 à 2024, erreurs groupées par mois.
4. Différence de différences avec test de permutation pour le blocage de la route.

## Limites

L'indice couvre 12 produits de base à poids égal et ne remplace pas l'IPC officiel. Sans le choc de 2020, la transmission à trois mois est de 79 %, avec un intervalle large (44 à 114 %). Les relevés de 2026 utilisent d'autres unités et servent seulement à comparer les lieux.

## Données

PAM / WFP Global Food Prices, CC BY 3.0 IGO (extrait Haïti, 18 663 relevés). Banque de la République d'Haïti, taux de change moyen mensuel. Banque mondiale, taux de change officiel (PA.NUS.FCRF), CC BY 4.0.
