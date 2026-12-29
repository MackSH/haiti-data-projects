"""Builds the Excel workbook from the results of run.py.

Usage: python excel.py      (writes excel/retail-sales.xlsx)
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from xlsx_style import INPUT_FILL, chart, fr, printable, recommendations, table, title  # noqa: E402

d = json.loads((HERE.parent / "output/retail-sales.json").read_text())
f = d["facts"]
SEG = {"champions": "Champions", "loyal": "Fidèles", "new": "Nouveaux", "cooling": "Qui ralentissent", "at_risk": "À relancer", "lost": "Perdus"}
RULE = {"champions": "achat depuis moins de 90 jours, 5 commandes et plus, 20 % les plus dépensiers", "loyal": "achat depuis moins de 90 jours, 2 commandes et plus",
        "new": "une seule commande, il y a moins de 90 jours", "cooling": "dernier achat entre 90 et 180 jours", "at_risk": "3 commandes et plus, aucune depuis 180 jours", "lost": "1 ou 2 commandes, aucune depuis 180 jours"}

wb = Workbook()
ws = wb.active
ws.title = "Synthèse"
title(ws, "D'où vient mon chiffre d'affaires, et quels clients je perds ?", "Ventes réelles d'un commerçant en ligne britannique, décembre 2009 à décembre 2011, en livres sterling (UCI Online Retail II).")
recommendations(ws, 4, [
    (f"Les ventes n'ont progressé que de {fr(f['growth'])} % d'une année sur l'autre.", "Chercher la croissance d'abord chez les clients existants : relance et réachat.", "Ventes sur 12 mois glissants, taux de réachat."),
    (f"{fr(f['customers_80'])} % des clients font 80 % des ventes identifiées.", "Suivre les champions un par un : contact régulier, accès prioritaire aux nouveautés.", "Nombre de champions actifs chaque mois."),
    (f"{f['at_risk_n']} clients réguliers n'ont rien commandé depuis 6 mois. Ils pesaient {fr(f['at_risk_year'])} £ l'année précédente.", "Les relancer en commençant par les plus gros (feuille « Clients à relancer »).", "Part des clients relancés qui recommandent sous 60 jours."),
    (f"Sur les 100 meilleurs produits de l'automne 2010, {d['season_test']['in_top100']} seulement restent dans les 100 premiers en 2011.", "Ne pas recommander la saison à l'identique : garder les valeurs sûres, tester les autres en petites quantités dès août.", "Ventes des nouveautés en septembre, ruptures et invendus en décembre."),
    (f"{fr(f['autumn_share'])} % des ventes annuelles se font de septembre à novembre.", "Planifier trésorerie, stock et personnel avant septembre.", "Stock disponible au 1er septembre par produit clé."),
    (f"{fr(f['unknown_share'])} % des ventes ne sont reliées à aucun client.", "Enregistrer un identifiant à chaque commande.", "Part des ventes sans client."),
])
r = 13
for label, value, fmt in [("Ventes totales (£)", f["total"], "#,##0"), ("Commandes", f["orders"], "#,##0"), ("Clients identifiés", f["customers"], "#,##0"),
                          ("Panier médian (£)", f["basket"], "#,##0.0"), ("Part des retours", f["return_share"] / 100, "0.0%")]:
    ws.cell(r, 1, label).font = Font(bold=True)
    ws.cell(r, 2, value).number_format = fmt
    r += 1

ws = wb.create_sheet("Ventes mensuelles")
title(ws, "Ventes par mois", "Décembre 2011, incomplet, est exclu.")
last = table(ws, 4, ["Mois", "Ventes (£)", "Commandes", "Clients", "Panier moyen (£)"],
             [[m["m"], m["value"], m["orders"], m["customers"], f"=B{i}/C{i}"] for i, m in enumerate(d["monthly"], 5)], [None, "#,##0", "#,##0", "#,##0", "#,##0"], [12, 16, 14, 12, 18])
chart(ws, "G4", "line", "Ventes mensuelles (£)", 2, 5, last)

ws = wb.create_sheet("Segments clients")
title(ws, "Six groupes de clients", "Classement au 10 décembre 2011.")
n = len(d["segments"])
last = table(ws, 4, ["Groupe", "Clients", "Ventes sur 2 ans (£)", "Part des ventes", "Ventes 12 derniers mois (£)", "Règle"],
             [[SEG[s["key"]], s["customers"], s["value"], f"=C{i}/SUM($C$5:$C${4 + n})", s["last12"], RULE[s["key"]]] for i, s in enumerate(sorted(d["segments"], key=lambda s: -s["value"]), 5)],
             [None, "#,##0", "#,##0", "0.0%", "#,##0", None], [20, 12, 20, 15, 26, 70])
chart(ws, "A13", "bar", "Ventes par groupe (£)", 3, 5, last, horizontal=True)

ws = wb.create_sheet("Clients à relancer")
title(ws, "Les 25 plus gros clients à relancer", "3 commandes et plus, aucune depuis 180 jours. Remplir la colonne « Suivi ».")
table(ws, 4, ["Numéro client", "Ventes sur 2 ans (£)", "Commandes", "Jours sans commande", "Valeur d'une commande (£)", "Suivi"],
      [[c["customer"], c["value"], c["orders"], c["days"], f"=B{i}/C{i}", ""] for i, c in enumerate(d["at_risk"], 5)], ["0", "#,##0", "0", "0", "#,##0", None], [16, 22, 14, 22, 26, 30])

ws = wb.create_sheet("Produits")
title(ws, "Les 20 produits qui vendent le plus")
last = table(ws, 4, ["Produit", "Code", "Ventes (£)", "Part du total", "Part cumulée", "Retours (% de la valeur)"],
             [[p["name"], p["code"], p["value"], f"=C{i}/{f['total']}", f"=SUM($D$5:D{i})", p["returned_pct"] / 100] for i, p in enumerate(d["products"], 5)],
             [None, None, "#,##0", "0.00%", "0.0%", "0.0%"], [42, 10, 14, 14, 14, 24])
chart(ws, "H4", "bar", "Ventes par produit (£)", 3, 5, last, horizontal=True, height=11)

ws = wb.create_sheet("Stock automne")
t = d["season_test"]
title(ws, "Préparer septembre à novembre", f"Test : les {t['n']} meilleurs produits de l'automne 2010 ont fait {t['share_then']} % des ventes cet automne-là, et {t['share_next']} % l'année suivante.")
table(ws, 4, ["Produit", "Code", "Ventes sept.-nov. 2011 (£)", "Unités", "Stock de sécurité (%)", "Quantité à commander"],
      [[p["name"], p["code"], p["value"], p["units"], 0.15, f"=ROUND(D{i}*(1+E{i}),0)"] for i, p in enumerate(d["stock"], 5)], [None, None, "#,##0", "#,##0", "0%", "#,##0"], [42, 10, 28, 12, 22, 24])
for i in range(5, 5 + len(d["stock"])):
    ws.cell(i, 5).fill = INPUT_FILL

ws = wb.create_sheet("Simulateur relance", 1)
title(ws, "Que rapporte une relance ?", "Modifier les cases jaunes. Ce sont des hypothèses, pas des prévisions.")
avg = f["at_risk_year"] / f["at_risk_n"]
for r, (label, value, fmt, is_input) in enumerate([
        ("Clients à relancer", f["at_risk_n"], "#,##0", False), ("Ventes annuelles moyennes par client (£)", round(avg), "#,##0", False),
        ("Part des clients qui reviennent", 0.15, "0%", True), ("Part de leurs achats passés retrouvée", 0.6, "0%", True), ("Coût d'une relance par client (£)", 4, "#,##0.00", True), ("Marge sur les ventes", 0.3, "0%", True),
        ("Ventes retrouvées sur un an (£)", "=B4*B6*B5*B7", "#,##0", False), ("Marge retrouvée (£)", "=B10*B9", "#,##0", False), ("Coût de la campagne (£)", "=B4*B8", "#,##0", False), ("Gain net (£)", "=B11-B12", "#,##0", False)], 4):
    ws.cell(r, 1, label).font = Font(bold=True)
    c = ws.cell(r, 2, value)
    c.number_format = fmt
    if is_input:
        c.fill = INPUT_FILL
ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 44, 16

printable(wb)
(HERE / "excel").mkdir(exist_ok=True)
wb.save(HERE / "excel/retail-sales.xlsx")
print("ok")
