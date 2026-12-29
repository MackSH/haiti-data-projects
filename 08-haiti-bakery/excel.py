"""Builds the Excel workbook from the results of run.py.

Usage: python excel.py      (writes excel/haiti-bakery.xlsx)
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from xlsx_style import INPUT_FILL, chart, fr, printable, recommendations, table, title  # noqa: E402

d = json.loads((HERE.parent / "output/haiti-bakery.json").read_text())
f, a = d["facts"], d["assumptions"]
STATUS = {"ok": "Comparable", "thin": "À vérifier : peu cartographiée", "small": "Moins de 100 000 habitants"}
num = lambda v: f"{v:,}".replace(",", " ")

wb = Workbook()
ws = wb.active
ws.title = "Synthèse"
title(ws, "Où ouvrir une boulangerie en Haïti, et combien de pains faut-il vendre ?", "Avant de se lancer. Prix : PAM 2026. Population : OCHA 2024. Boulangeries : OpenStreetMap (liste incomplète).")
first = ", ".join(t["commune"] for t in d["top"][:3])
recommendations(ws, 4, [
    (f"La farine fait {fr(f['flour_share'])} % du coût des ingrédients.", "Négocier la farine avant tout : fournisseur, achat groupé, stock de sécurité.", "Prix du kilo payé chaque semaine."),
    (f"Le coût des ingrédients va du simple au double selon le marché ({f['cheap_market']} à {f['dear_market']}).", "Comparer les prix des marchés proches avant de choisir le local.", "Coût des ingrédients pour 100 pains."),
    (f"Il faut environ {f['breakeven']} pains par jour pour couvrir les charges, avec les hypothèses du simulateur.", "Tester la demande (précommandes, revendeurs, écoles) avant d'investir.", "Pains vendus par jour, invendus."),
    (f"Parmi les communes comparables, les plus peuplées par boulangerie recensée sont {first}.", "Visiter ces communes et compter les boulangeries réelles avant de signer un bail.", "Nombre de concurrents à 15 minutes à pied."),
    (f"La farine a connu jusqu'à +{f['flour_max_change']} % en un an.", "Garder 2 à 3 mois de trésorerie et revoir le prix ou le poids du pain chaque mois.", "Marge par pain."),
])

s = wb.create_sheet("Simulateur")
title(s, "Simulateur de rentabilité", "Modifier les cases jaunes : ce sont des hypothèses à remplacer par vos propres chiffres.")
n, r = d["national"], a["recipe"]
rows = [  # row: label, value or formula, format, is it an input
    (4, "Prix de la farine (HTG/kg)", n["flour"], "#,##0.0", True), (5, "Prix du sucre (HTG/kg)", n["sugar"], "#,##0.0", True),
    (6, "Prix du sel (HTG/kg)", n["salt"], "#,##0.0", True), (7, "Prix de l'huile (HTG/gallon)", n["oil"], "#,##0", True), (8, "Prix de la levure (HTG/kg)", a["yeast_htg_kg"], "#,##0", True),
    (9, "Farine pour 100 pains (kg)", r["flour_kg"], "0.00", True), (10, "Sucre pour 100 pains (kg)", r["sugar_kg"], "0.00", True), (11, "Sel pour 100 pains (kg)", r["salt_kg"], "0.00", True),
    (12, "Huile pour 100 pains (litres)", r["oil_l"], "0.00", True), (13, "Levure pour 100 pains (kg)", r["yeast_kg"], "0.00", True),
    (14, "Prix de vente d'un pain (HTG)", a["price_htg"], "#,##0", True), (15, "Jours d'ouverture par mois", a["days"], "0", True),
    (16, "Loyer par mois (HTG)", a["fixed"]["rent"], "#,##0", True), (17, "Salaires par mois (HTG)", a["fixed"]["salaries"], "#,##0", True),
    (18, "Énergie par mois (HTG)", a["fixed"]["energy"], "#,##0", True), (19, "Autres frais par mois (HTG)", a["fixed"]["other"], "#,##0", True),
    (20, "Investissement de départ (HTG)", a["investment"], "#,##0", True), (21, "Pains vendus par jour", 800, "#,##0", True),
    (23, "Coût des ingrédients d'un pain (HTG)", "=(B9*B4+B10*B5+B11*B6+B12*B7/3.785+B13*B8)/100", "#,##0.00", False),
    (24, "Marge par pain avant charges (HTG)", "=B14-B23", "#,##0.00", False), (25, "Charges fixes par mois (HTG)", "=SUM(B16:B19)", "#,##0", False),
    (26, "Pains par jour pour ne rien perdre", '=IF(B24>0,ROUNDUP(B25/B15/B24,0),"Impossible")', "#,##0", False),
    (27, "Résultat par mois (HTG)", "=B21*B15*B24-B25", "#,##0", False), (28, "Mois pour récupérer l'investissement", '=IF(B27>0,B20/B27,"Jamais")', "0.0", False)]
for row, label, value, fmt, is_input in rows:
    s.cell(row, 1, label).font = Font(bold=True)
    c = s.cell(row, 2, value)
    c.number_format = fmt
    if is_input:
        c.fill = INPUT_FILL
s["A30"], s["A30"].font = "Pains par jour nécessaires selon le prix de vente (lignes) et le prix de la farine (colonnes)", Font(bold=True)
factors = [0.8, 0.9, 1, 1.15, 1.3, 1.5]
for j, k in enumerate(factors, 2):
    c = s.cell(31, j, f"=$B$4*{k}")
    c.number_format, c.font = "#,##0", Font(bold=True)
for i, price in enumerate([18, 20, 22, 25, 28, 30], 32):
    s.cell(i, 1, price).font = Font(bold=True)
    for j in range(2, 8):
        col = chr(64 + j)
        margin = f"($A{i}-$B$23-$B$9*({col}$31-$B$4)/100)"
        s.cell(i, j, f'=IF({margin}>0,ROUNDUP($B$25/$B$15/{margin},0),"perte")').number_format = "#,##0"
s.column_dimensions["A"].width = 44
for col in "BCDEFG":
    s.column_dimensions[col].width = 14

ws = wb.create_sheet("Top communes")
title(ws, "Communes à visiter en premier", "Au moins 100 000 habitants et assez cartographiées. « Habitants par boulangerie » = population / (boulangeries recensées + 1).")
last = table(ws, 4, ["Commune", "Département", "Population", "Boulangeries recensées", "Habitants par boulangerie", "Coût d'un pain (HTG)", "Pains/jour à vendre", "Marché de référence"],
             [[t["commune"], t["dept"], t["pop"], t["bakeries"], f"=C{i}/(D{i}+1)", t["unit"], f'=IF(Simulateur!$B$14>F{i},ROUNDUP(Simulateur!$B$25/Simulateur!$B$15/(Simulateur!$B$14-F{i}),0),"perte")', t["market"]] for i, t in enumerate(d["top"], 5)],
             [None, None, "#,##0", "0", "#,##0", "#,##0.00", "#,##0", None], [20, 16, 14, 24, 26, 20, 20, 22])
chart(ws, "A17", "bar", "Habitants par boulangerie recensée", 5, 5, last, horizontal=True)

ws = wb.create_sheet("Toutes les communes")
title(ws, "Les 140 communes", "Filtrer avec les flèches de l'en-tête.")
last = table(ws, 4, ["Commune", "Département", "Population", "Boulangeries recensées", "Habitants par boulangerie", "Coût d'un pain (HTG)", "Marché de référence", "Distance (km)", "Fiabilité"],
             [[c["commune"], c["dept"], c["pop"], c["bakeries"], f"=C{i}/(D{i}+1)", c["unit"], c["market"], c["market_km"], STATUS[c["status"]]] for i, c in enumerate(sorted(d["communes"], key=lambda c: -c["pop"]), 5)],
             [None, None, "#,##0", "0", "#,##0", "#,##0.00", None, "0", None], [28, 16, 14, 24, 26, 20, 22, 14, 32])
ws.auto_filter.ref = f"A4:I{last}"

ws = wb.create_sheet("Marchés")
title(ws, "Prix des ingrédients par marché, 2026", "Médiane des relevés. Huile en gallon.")
table(ws, 4, ["Marché", "Farine (HTG/kg)", "Sucre (HTG/kg)", "Sel (HTG/kg)", "Huile (HTG/gallon)", "Coût d'un pain (HTG)"],
      [[m["name"], m["flour"], m["sugar"], m["salt"], m["oil"], m["unit"]] for m in d["markets"]], [None, "#,##0", "#,##0", "#,##0", "#,##0", "#,##0.00"], [24, 18, 18, 16, 22, 22])

ws = wb.create_sheet("Farine")
title(ws, "Prix de la farine importée, 2015 à 2024", "Relevés par marmite (mesure locale). La série s'arrête en 2024 et n'est pas convertie en kilos.")
last = table(ws, 4, ["Mois", "HTG par marmite", "USD par marmite"], [[x["m"], x["htg"], x["usd"]] for x in d["flour"]], [None, "#,##0", "#,##0.00"], [12, 20, 20])
chart(ws, "E4", "line", "Farine, gourdes par marmite", 2, 5, last)

printable(wb)
(HERE / "excel").mkdir(exist_ok=True)
wb.save(HERE / "excel/haiti-bakery.xlsx")
print("ok")
