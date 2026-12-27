# Haiti: why one child in nineteen dies before age 5

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-child-survival)

![Dashboard](../images/haiti-child-survival.png)

Haiti compared with 18 countries that had similar child mortality and income in 2000. Could be useful to the health ministry (MSPP), UNICEF, PAHO, the World Bank and IHE.

## Results

- Mortality before age 5 fell from 103 to 53 per 1,000 births between 2000 and 2024. At the median pace of similar countries it would be 39.
- The gap amounts to about 73,000 deaths from 2001 to 2024, leaving out 2010.
- 42% of births have skilled care, below every one of the 18 countries (median 76%).
- Pneumonia, diarrhoea, prematurity, birth asphyxia and newborn infections account for 60% of deaths.
- The 2030 target (25 per 1,000) needs a 12.5% yearly decline, against 2.9% since 2014. At the current pace it is reached around 2050.
- The 2024 UN estimate ranges from 34 to 83, because the last survey we found dates from 2016-17.

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

`run.py` reads `data/` and writes `output/haiti-child-survival.json`. It stops if a check in `sql/02_quality_checks.sql` fails. `python extract.py` downloads fresh data; results can then differ slightly from the text.

## Method

1. Similar countries: 75 to 130 deaths per 1,000 births in 2000, income per person between half and twice Haiti's, over one million people.
2. Gap: Haiti's 2000 level follows the median decline of these countries. The yearly difference is multiplied by births. 2010 (earthquake) is left out.
3. With wider or stricter criteria (9 to 22 countries), the total stays between 68,000 and 73,000.

## Limits

- Recent values are UN estimates, not registered deaths.
- Comparing countries does not prove a cause.
- Department figures date from 2016-17 and their margins of error often overlap.

## Data

World Bank WDI (CC BY 4.0), including UN IGME, WHO/UNICEF and JMP series. WHO Global Health Observatory. The DHS Program, EMMUS-VI 2016-17, through HDX.
