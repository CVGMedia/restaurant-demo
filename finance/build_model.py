"""Bouwt finance/model.xlsx — groeimodel Offertemotor naar €50k/maand.

Alle invoer staat op het tabblad 'Aannames' (blauwe tekst = aanpasbaar).
Alle andere cellen zijn formules, zodat u in Excel/Google Sheets zelf kunt spelen.
Opnieuw bouwen:  python3 finance/build_model.py
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

MONTHS = 24
BLUE = Font(color="1F4E9E", bold=False)
BOLD = Font(bold=True)
HDR = PatternFill("solid", fgColor="1E3329")
HDR_FONT = Font(color="FFFFFF", bold=True)
INPUT_FILL = PatternFill("solid", fgColor="EEF3FB")
KEY_FILL = PatternFill("solid", fgColor="FFF4D6")
EUR = '€ #,##0;[Red]-€ #,##0'
NUM1 = '#,##0.0'
PCT = '0.0%'
thin = Side(style="thin", color="DDDDDD")

wb = Workbook()

# ---------------------------------------------------------------- Aannames
a = wb.active
a.title = "Aannames"
a.column_dimensions["A"].width = 52
a.column_dimensions["B"].width = 14
a.column_dimensions["C"].width = 70
a["A1"] = "Offertemotor — aannames (blauw = invoer, pas gerust aan)"
a["A1"].font = Font(bold=True, size=14)
a["A2"] = "Alle bedragen excl. btw. AANNAME = nog te valideren met pilots."

inputs = [
    # key, label, value, fmt, note
    ("sec", "Prijzen", None, None, None),
    ("core_price", "Core — maandprijs", 997, EUR, "Masterprompt §3"),
    ("core_setup", "Core — setupfee", 1500, EUR, ""),
    ("pro_price", "Pro — maandprijs", 1697, EUR, ""),
    ("pro_setup", "Pro — setupfee", 2500, EUR, ""),
    ("pro_share", "Aandeel Pro bij nieuwe klanten (na founding)", 0.4, PCT, "AANNAME: start lager dan 50%, Pro vraagt bewijs"),
    ("founding_n", "Aantal founding-klanten", 5, '0', "Setup gratis, Core aan founding-prijs"),
    ("founding_price", "Founding — maandprijs", 697, EUR, ""),
    ("founding_months", "Founding — duur korting (maanden)", 6, '0', ""),
    ("upsell_max", "Gem. upsell-omzet per actieve klant (op kruissnelheid)", 320, EUR, "AANNAME: §3 masterprompt"),
    ("upsell_ramp", "Maanden tot upsell op kruissnelheid", 12, '0', "Lineaire opbouw vanaf maand 3"),
    ("reactivation_price", "Instapproduct reactivatie — prijs", 950, EUR, "Eerste 3 = gratis pilot"),
    ("sec", "Groei", None, None, None),
    ("churn", "Churn per maand", 0.03, PCT, "AANNAME: masterprompt; 6-maanden-minimum dempt churn in jaar 1"),
    ("sec", "Kosten", None, None, None),
    ("tools_start", "Vaste tools/maand bij start", 120, EUR, "docs/stack.md §4"),
    ("tools_per_client", "Extra vaste tools per actieve klant", 8, EUR, "Hogere plannen Instantly/n8n/HubSpot naarmate u groeit"),
    ("var_per_client", "Variabele kost per actieve klant (sms, AI, telefonie — niet doorgerekend deel)", 45, EUR, "AANNAME: verbruik boven fair use wordt doorgerekend"),
    ("hire1_mrr", "MRR-drempel freelancer 1 (onboarding/support)", 15000, EUR, "Masterprompt §5 fase 6"),
    ("hire1_cost", "Kost freelancer 1 per maand", 2500, EUR, "AANNAME: ±60u/maand"),
    ("hire2_mrr", "MRR-drempel freelancer 2 (sales/SDR)", 30000, EUR, ""),
    ("hire2_cost", "Kost freelancer 2 per maand", 3000, EUR, "AANNAME"),
    ("soc_rate", "Sociale bijdragen (op winst)", 0.205, PCT, "Benadering; personenbelasting NIET gemodelleerd"),
    ("sec", "Funnel (per nieuwe klant)", None, None, None),
    ("close_rate", "Demo → klant", 0.30, PCT, "AANNAME"),
    ("demo_rate", "Gesprek → demo", 0.60, PCT, "AANNAME"),
    ("reply_to_call", "Positief antwoord → gesprek", 0.50, PCT, "AANNAME"),
    ("pos_reply", "Positieve-antwoordratio per prospect (hele reeks)", 0.03, PCT, "AANNAME: 3–5% masterprompt; conservatief"),
    ("sec", "Doel", None, None, None),
    ("target_rev", "Doel maandomzet", 50000, EUR, ""),
    ("target_month", "Doel bereiken in maand", 18, '0', ""),
]
names = {}
row = 4
for key, label, val, fmt, note in inputs:
    if key == "sec":
        a.cell(row=row, column=1, value=label).font = Font(bold=True, size=12)
        row += 1
        continue
    a.cell(row=row, column=1, value=label)
    c = a.cell(row=row, column=2, value=val)
    c.font = BLUE
    c.fill = INPUT_FILL
    c.number_format = fmt
    a.cell(row=row, column=3, value=note).font = Font(italic=True, color="666666")
    names[key] = f"Aannames!$B${row}"
    row += 1

# Nieuwe klanten per maand (schema)
row += 1
a.cell(row=row, column=1, value="Nieuwe betalende klanten per maand (invoer)").font = Font(bold=True, size=12)
row += 1
sched_row_label = row
a.cell(row=row, column=1, value="Maand →")
a.cell(row=row + 1, column=1, value="Nieuwe klanten")
a.cell(row=row + 2, column=1, value="Reactivatie-opdrachten (instap, betaald)")
schedule = [0, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
react = [0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
for m in range(MONTHS):
    col = 2 + m
    a.cell(row=row, column=col, value=m + 1).font = BOLD
    c = a.cell(row=row + 1, column=col, value=schedule[m]); c.font = BLUE; c.fill = INPUT_FILL
    c = a.cell(row=row + 2, column=col, value=react[m]); c.font = BLUE; c.fill = INPUT_FILL
    a.column_dimensions[get_column_letter(col)].width = max(a.column_dimensions[get_column_letter(col)].width or 0, 7)
a.column_dimensions["B"].width = 14
new_row = row + 1
react_row = row + 2
a.cell(row=row + 3, column=1, value="Maand 1 = pilots (gratis). Founding-klanten = de eerste nieuwe klanten tot het aantal hierboven.").font = Font(italic=True, color="666666")

# ---------------------------------------------------------------- Maandmodel
m = wb.create_sheet("Maandmodel")
m.column_dimensions["A"].width = 44
m.freeze_panes = "B2"
lines = [
    "Maand",
    "Nieuwe klanten",
    "  waarvan founding",
    "  waarvan Core",
    "  waarvan Pro",
    "Actieve klanten (begin)",
    "Churn",
    "Actieve klanten (einde)",
    "  actief Core (incl. founding)",
    "  actief Pro",
    "  founding nog in kortingsperiode",
    "",
    "MRR Core",
    "MRR Pro",
    "Founding-korting",
    "MRR upsells",
    "MRR totaal",
    "Setupfees",
    "Reactivatie-opdrachten",
    "OMZET TOTAAL",
    "",
    "Vaste tools",
    "Variabele kosten",
    "Freelancers",
    "KOSTEN TOTAAL",
    "Brutomarge %",
    "Winst vóór sociale bijdragen",
    "Sociale bijdragen (benadering)",
    "Winst na sociale bijdragen (vóór personenbelasting)",
    "",
    "Cumulatief nieuwe klanten",
    "Doel gehaald?",
]
R = {name: i + 1 for i, name in enumerate(lines)}
for name, r in R.items():
    cell = m.cell(row=r, column=1, value=name)
    if name in ("MRR totaal", "OMZET TOTAAL", "KOSTEN TOTAAL", "Winst na sociale bijdragen (vóór personenbelasting)", "Actieve klanten (einde)"):
        cell.font = BOLD
for c in range(1, MONTHS + 2):
    m.cell(row=1, column=c).fill = HDR
    m.cell(row=1, column=c).font = HDR_FONT

N = names
for i in range(MONTHS):
    col = 2 + i
    L = get_column_letter(col)
    P = get_column_letter(col - 1)
    src = f"Aannames!{get_column_letter(2 + i)}${new_row}"
    rsrc = f"Aannames!{get_column_letter(2 + i)}${react_row}"
    m.column_dimensions[L].width = 11

    def f(key, formula):
        m[f"{L}{R[key]}"] = formula

    f("Maand", i + 1)
    f("Nieuwe klanten", f"={src}")
    f("Cumulatief nieuwe klanten", f"={L}{R['Nieuwe klanten']}" + (f"+{P}{R['Cumulatief nieuwe klanten']}" if i else ""))
    prev_cum = f"{P}{R['Cumulatief nieuwe klanten']}" if i else "0"
    f("  waarvan founding", f"=MAX(0,MIN({L}{R['Nieuwe klanten']},{N['founding_n']}-{prev_cum}))")
    f("  waarvan Pro", f"=({L}{R['Nieuwe klanten']}-{L}{R['  waarvan founding']})*{N['pro_share']}")
    f("  waarvan Core", f"={L}{R['Nieuwe klanten']}-{L}{R['  waarvan founding']}-{L}{R['  waarvan Pro']}")
    f("Actieve klanten (begin)", f"={P}{R['Actieve klanten (einde)']}" if i else "=0")
    f("Churn", f"={L}{R['Actieve klanten (begin)']}*{N['churn']}")
    f("Actieve klanten (einde)", f"={L}{R['Actieve klanten (begin)']}-{L}{R['Churn']}+{L}{R['Nieuwe klanten']}")
    prev_pro = f"{P}{R['  actief Pro']}" if i else "0"
    f("  actief Pro", f"={prev_pro}*(1-{N['churn']})+{L}{R['  waarvan Pro']}")
    f("  actief Core (incl. founding)", f"={L}{R['Actieve klanten (einde)']}-{L}{R['  actief Pro']}")
    # founding in kortingsperiode: som van founding-instroom in de laatste N maanden (bij benadering zonder churn)
    f("  founding nog in kortingsperiode",
      f"=SUM(OFFSET({L}{R['  waarvan founding']},0,-MIN({i},{N['founding_months']}-1),1,MIN({i}+1,{N['founding_months']})))")
    f("MRR Core", f"={L}{R['  actief Core (incl. founding)']}*{N['core_price']}")
    f("MRR Pro", f"={L}{R['  actief Pro']}*{N['pro_price']}")
    f("Founding-korting", f"=-{L}{R['  founding nog in kortingsperiode']}*({N['core_price']}-{N['founding_price']})")
    f("MRR upsells", f"={L}{R['Actieve klanten (einde)']}*{N['upsell_max']}*MIN(1,MAX(0,({L}{R['Maand']}-2)/{N['upsell_ramp']}))")
    f("MRR totaal", f"={L}{R['MRR Core']}+{L}{R['MRR Pro']}+{L}{R['Founding-korting']}+{L}{R['MRR upsells']}")
    f("Setupfees", f"={L}{R['  waarvan Core']}*{N['core_setup']}+{L}{R['  waarvan Pro']}*{N['pro_setup']}")
    f("Reactivatie-opdrachten", f"={rsrc}*{N['reactivation_price']}")
    f("OMZET TOTAAL", f"={L}{R['MRR totaal']}+{L}{R['Setupfees']}+{L}{R['Reactivatie-opdrachten']}")
    f("Vaste tools", f"={N['tools_start']}+{L}{R['Actieve klanten (einde)']}*{N['tools_per_client']}")
    f("Variabele kosten", f"={L}{R['Actieve klanten (einde)']}*{N['var_per_client']}")
    f("Freelancers", f"=IF({L}{R['MRR totaal']}>={N['hire1_mrr']},{N['hire1_cost']},0)+IF({L}{R['MRR totaal']}>={N['hire2_mrr']},{N['hire2_cost']},0)")
    f("KOSTEN TOTAAL", f"={L}{R['Vaste tools']}+{L}{R['Variabele kosten']}+{L}{R['Freelancers']}")
    f("Brutomarge %", f"=IF({L}{R['OMZET TOTAAL']}=0,0,({L}{R['OMZET TOTAAL']}-{L}{R['Vaste tools']}-{L}{R['Variabele kosten']})/{L}{R['OMZET TOTAAL']})")
    f("Winst vóór sociale bijdragen", f"={L}{R['OMZET TOTAAL']}-{L}{R['KOSTEN TOTAAL']}")
    f("Sociale bijdragen (benadering)", f"=MAX(0,{L}{R['Winst vóór sociale bijdragen']})*{N['soc_rate']}")
    f("Winst na sociale bijdragen (vóór personenbelasting)", f"={L}{R['Winst vóór sociale bijdragen']}-{L}{R['Sociale bijdragen (benadering)']}")
    f("Doel gehaald?", f"=IF({L}{R['OMZET TOTAAL']}>={N['target_rev']},\"JA\",\"\")")

    for key in R:
        cell = m[f"{L}{R[key]}"]
        if key in ("Maand",):
            cell.font = HDR_FONT
        elif key.startswith("MRR") or key in ("Founding-korting", "Setupfees", "Reactivatie-opdrachten", "OMZET TOTAAL", "Vaste tools", "Variabele kosten", "Freelancers", "KOSTEN TOTAAL") or key.startswith("Winst") or key.startswith("Sociale"):
            cell.number_format = EUR
        elif key == "Brutomarge %":
            cell.number_format = PCT
        elif key not in ("Doel gehaald?", ""):
            cell.number_format = NUM1
        if key in ("MRR totaal", "OMZET TOTAAL"):
            cell.fill = KEY_FILL
            cell.font = BOLD

# ---------------------------------------------------------------- Doelzoeker
d = wb.create_sheet("Doelzoeker")
d.column_dimensions["A"].width = 62
d.column_dimensions["B"].width = 16
d.column_dimensions["C"].width = 60
rows = [
    ("Hoeveel nieuwe klanten per maand heb ik nodig?", None, None, None),
    ("Gem. maandomzet per klant op kruissnelheid (ARPA)",
     f"=(1-{N['pro_share']})*{N['core_price']}+{N['pro_share']}*{N['pro_price']}+{N['upsell_max']}", EUR, "Core/Pro-mix + upsells"),
    ("Benodigd aantal actieve klanten voor het doel", f"={N['target_rev']}/B3", NUM1, "Setupfees buiten beschouwing = conservatief"),
    ("Benodigde nieuwe klanten/maand (constant, met churn)",
     f"=B4*{N['churn']}/(1-(1-{N['churn']})^{N['target_month']})", NUM1, "Formule: n = doel × churn / (1 − (1 − churn)^maanden)"),
    ("", None, None, None),
    ("Wat vraagt dat van de salesfunnel? (per maand)", None, None, None),
    ("Demo's nodig", f"=B5/{N['close_rate']}", NUM1, ""),
    ("Gesprekken nodig", f"=B8/{N['demo_rate']}", NUM1, ""),
    ("Positieve antwoorden nodig (mail + telefoon + mystery shop)", f"=B9/{N['reply_to_call']}", NUM1, ""),
    ("Nieuwe prospects nodig in de reeks", f"=B10/{N['pos_reply']}", '#,##0', "Bij 3% positief antwoord op de hele reeks"),
    ("Mails nodig (4 per prospect)", "=B11*4", '#,##0', "Instantly Growth: 5.000/maand"),
    ("", None, None, None),
    ("Uitkomst volgens Maandmodel", None, None, None),
    ("MRR maand 3", "=Maandmodel!D17", EUR, "Mijlpaal masterprompt: €5.000 MRR"),
    ("MRR maand 6", "=Maandmodel!G17", EUR, "Mijlpaal: €15.000 MRR"),
    ("MRR maand 12", "=Maandmodel!M17", EUR, "Mijlpaal: €35.000 MRR"),
    ("Omzet maand 18", "=Maandmodel!S20", EUR, "Doel: €50.000"),
    ("Omzet maand 24", "=Maandmodel!Y20", EUR, ""),
    ("Actieve klanten maand 18", "=Maandmodel!S8", NUM1, ""),
    ("Eerste maand met ≥ doel", f"=IFERROR(MATCH(\"JA\",Maandmodel!B32:Y32,0),\"niet binnen 24 maanden\")", '0', ""),
]
for i, (label, formula, fmt, note) in enumerate(rows, start=2):
    d.cell(row=i, column=1, value=label)
    if formula is None and label:
        d.cell(row=i, column=1).font = Font(bold=True, size=12)
    if formula:
        c = d.cell(row=i, column=2, value=formula)
        c.number_format = fmt
        c.font = BOLD
    if note:
        d.cell(row=i, column=3, value=note).font = Font(italic=True, color="666666")
d["A1"] = "Doelzoeker"
d["A1"].font = Font(bold=True, size=14)

wb.save("finance/model.xlsx")
print("finance/model.xlsx geschreven")
