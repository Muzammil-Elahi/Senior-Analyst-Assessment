"""Build 'deliverables/Data Dictionary.xlsx' from 'Ontario Open Data Crime Statistics.xlsx'.

Run from the project folder:  python scripts/01_build_data_dictionary.py
Needs: pandas, openpyxl. The source workbook is only read, never changed.
"""
import re
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Ontario Open Data Crime Statistics.xlsx"
OUT = ROOT / "deliverables" / "Data Dictionary.xlsx"
pop = pd.read_excel(SRC, sheet_name="population_education_income")
crm = pd.read_excel(SRC, sheet_name="Criminal_Offences")

A, N, S, O = "Tested in the data", "From the column name", "From the values", "Court service report"
# clean name, definition, unit, formula/relationship, basis, quality note, role
POP = [
 ("health_unit", "Ontario public health unit the row describes. One row per unit.", "Text", "Key. Joins to Link Geography.", S, "Trailing space on every value. Peel and Waterloo lack the [code] suffix used elsewhere. Ottawa's health unit has no row.", "Join key"),
 ("postal_code", "Postal code for the health unit, probably its office.", "Text", "", S, "Non-breaking space at the end of many values. Niagara carries Brant's code (N3R 1G7).", "Mapping only"),
 ("census_families", "Census families living in private households.", "Count", "Denominator for the lone-parent percentages.", A, "Blank for Oxford. Recoverable as lone-parent families / percentage, about 30,900.", "Denominator"),
 ("lone_parent_female", "Lone-parent families headed by a woman.", "Count", "", N, "", "Use the percentage"),
 ("lone_parent_female_pct", "Female lone-parent families as a share of census families.", "Percent", "lone_parent_female / census_families", A, "", "Driver"),
 ("lone_parent", "All lone-parent families.", "Count", "Female + male, within 5 (rounding)", A, "", "Use the percentage"),
 ("lone_parent_pct", "Lone-parent families as a share of census families.", "Percent", "lone_parent / census_families", A, "Overlaps the female and male versions. Use one at a time in a model.", "Driver"),
 ("lone_parent_male", "Lone-parent families headed by a man.", "Count", "", N, "", "Use the percentage"),
 ("lone_parent_male_pct", "Male lone-parent families as a share of census families.", "Percent", "lone_parent_male / census_families", A, "Narrow range (2.4 to 4.9), so small differences carry a lot of weight.", "Driver"),
 ("population", "Total population of the health unit.", "Count", "Not the base for the immigrant and visible minority percentages; see population_private_hh.", A, "Sums to 11.97 million because Ottawa is absent.", "Denominator"),
 ("avg_income_2010", "Average total income in 2010, population aged 15 and over.", "Canadian dollars", "", N, "An average, so high earners pull it up. Refers to 2010.", "Driver"),
 ("low_income_families", "Economic families in low income before tax in 2010.", "Count", "", N, "", "Use the percentage"),
 ("employed_25_54", "Employed people aged 25 to 54.", "Count", "", N, "", "Use the rate"),
 ("employment_rate_25_54", "Employed people as a share of the population aged 25 to 54.", "Percent", "employed_25_54 / population aged 25 to 54 (that population is not in the file)", N, "", "Driver"),
 ("hs_grads_25_29", "High school graduates aged 25 to 29.", "Count", "", N, "", "Use the percentage"),
 ("hs_grad_pct_25_29", "High school graduates as a share of people aged 25 to 29.", "Percent", "hs_grads_25_29 / population_25_29", A, "", "Driver"),
 ("immigrants", "Immigrant population.", "Count", "", N, "", "Use the percentage"),
 ("immigrant_pct", "Immigrants as a share of the population.", "Percent", "immigrants / population_private_hh", A, "Header says 'total population', but the base is private households.", "Driver"),
 ("recent_immigrants", "Immigrants who arrived between 2001 and 2011.", "Count", "", N, "", "Use the percentage"),
 ("recent_imm_pct_of_imm", "Recent immigrants as a share of all immigrants.", "Percent", "recent_immigrants / immigrants", A, "", "Driver"),
 ("recent_imm_pct_of_pop", "Recent immigrants as a share of the population.", "Percent", "recent_immigrants / population_private_hh", A, "Same base issue as immigrant_pct.", "Driver"),
 ("labour_force_15plus", "Labour force aged 15 and over.", "Count", "Denominator for the long-term unemployment rate.", A, "", "Denominator"),
 ("lt_unemployed", "Long-term unemployed people.", "Count", "", N, "The file does not say how long counts as long-term.", "Use the rate"),
 ("lt_unemployment_rate", "Long-term unemployed as a share of the labour force aged 15 and over.", "Percent", "lt_unemployed / labour_force_15plus", A, "", "Driver"),
 ("low_income_children", "People aged 17 and under in low-income economic families before tax in 2010.", "Count", "", N, "", "Use the percentage"),
 ("population_25_29", "Population aged 25 to 29.", "Count", "Denominator for the high school percentage.", A, "", "Denominator"),
 ("postsec_grads_25_54", "Post-secondary graduates aged 25 to 54.", "Count", "", N, "", "Use the percentage"),
 ("postsec_pct_25_54", "Post-secondary graduates as a share of people aged 25 to 54.", "Percent", "postsec_grads_25_54 / population aged 25 to 54 (that population is not in the file)", N, "", "Driver"),
 ("low_income_family_pct", "Share of economic families in low income before tax in 2010.", "Percent", "low_income_families / economic_families", A, "", "Driver"),
 ("child_low_income_pct", "Share of people aged 17 and under in low-income economic families before tax in 2010.", "Percent", "low_income_children / children_17_under", A, "", "Driver"),
 ("economic_families", "Economic families counted for income status.", "Count", "Denominator for the low-income family percentage.", A, "", "Denominator"),
 ("children_17_under", "People aged 17 and under living in economic families.", "Count", "Denominator for the child low-income percentage.", A, "Nearest available measure of the youth population, so the proposed base for case rates. Includes children too young to be charged.", "Denominator"),
 ("population_private_hh", "Population living in private households.", "Count", "Actual base of the immigrant and visible minority percentages.", A, "", "Denominator"),
 ("unemployment_rate", "Unemployment rate, aged 15 and over.", "Percent", "", N, "", "Driver"),
 ("visible_minority", "Visible minority population.", "Count", "", N, "", "Use the percentage"),
 ("visible_minority_pct", "Visible minority population as a share of the population.", "Percent", "visible_minority / population_private_hh", A, "Same base issue as immigrant_pct.", "Driver"),
]
CRM = [
 ("record_id", "Row number, 1 to 1,674.", "Identifier", "Unique", S, "", "Identifier"),
 ("health_unit", "Health unit the court location is assigned to.", "Text", "Key. Joins to Geography.", S, "68 spellings for 35 units: brackets around the code are missing on 100 rows. Three courts look assigned to the wrong unit (see Court mapping).", "Join key"),
 ("court_location", "Court location. The header says census division (and is misspelled), but the values are towns and cities with courts.", "Text", "Each court belongs to one health unit.", S, "'NewMarket' should read 'Newmarket'.", "Grain"),
 ("offence_group", "Broad offence category.", "Text", "Parent of offence_type", S, "'Admin of Justice' and 'Administration of Justice' are the same group, which leaves 6 groups.", "Segment"),
 ("offence_type", "Specific offence category. Every court has all of them.", "Text", "54 courts x 31 types = 1,674 rows", S, "", "Segment"),
 ("cases_received", "Cases received by the court, adjusted for transfers to or from other courts. A case is all charges on one information for one accused. The brief's measure of crime.", "Count", "", O, "Four rows hold -1, which the transfer adjustment explains. Counts cases reaching youth court, not crimes committed.", "Outcome"),
 ("pct_of_court_cases", "This offence type's share of all cases received at the same court.", "Share", "cases_received / court total of cases_received", A, "Stored as text ('0.8%') for 42 courts and as decimals (0.008) for 12. Four negatives follow from the -1 counts.", "Recalculate"),
 ("cases_disposed", "Cases completed in the Ontario Court of Justice, including those sent to the Superior Court for trial.", "Count", "disposed_pre_trial + disposed_at_trial_no_trial + disposed_after_trial", A, "Can exceed cases received, because older cases are completed too.", "Denominator"),
 ("avg_days_to_disposition", "Average days from the first scheduled court appearance to the final one, excluding cases with bench warrants.", "Days", "", O, "Blank on 504 rows: 476 with no completed cases and 28 with some. Weight by cases when averaging.", "Outcome (extra)"),
 ("avg_appearances", "Average court appearances from first to last, excluding cases with bench warrants.", "Appearances", "", O, "Blank on the same number of rows as avg_days_to_disposition.", "Outcome (extra)"),
 ("cases_pending", "Cases that have a future court date.", "Count", "", O, "The reference date is not given.", "Outcome (extra)"),
 ("disposed_pre_trial", "Cases completed before the trial date.", "Count", "Withdrawn + guilty plea + other (next three columns)", A, "", "Component"),
 ("pre_trial_withdrawn", "Withdrawn or stayed before the trial date.", "Count", "Part of disposed_pre_trial", A, "", "Component"),
 ("pre_trial_guilty_plea", "Guilty plea before the trial date.", "Count", "Part of disposed_pre_trial", A, "", "Component"),
 ("pre_trial_other", "Any other outcome before the trial date.", "Count", "Part of disposed_pre_trial", A, "", "Component"),
 ("disposed_at_trial_no_trial", "Cases that reached the trial date but were completed without a trial.", "Count", "Withdrawn + guilty plea + other (next three columns)", A, "Not counted in trial_rate.", "Component"),
 ("at_trial_withdrawn", "Withdrawn on the trial date.", "Count", "Part of disposed_at_trial_no_trial", A, "", "Component"),
 ("at_trial_guilty_plea", "Guilty plea on the trial date.", "Count", "Part of disposed_at_trial_no_trial", A, "", "Component"),
 ("at_trial_other", "Any other outcome on the trial date.", "Count", "Part of disposed_at_trial_no_trial", A, "Only 8 cases in the file.", "Component"),
 ("disposed_after_trial", "Cases completed following a trial.", "Count", "Numerator of trial_rate", A, "Only 469 cases in the file.", "Component"),
 ("trial_rate", "Share of completed cases that went to trial.", "Share", "disposed_after_trial / cases_disposed", A, "Trials held in the Superior Court are not counted, so serious offences may be understated. Text for 42 courts, decimals for 12. Blank on the 476 rows with no completed cases. Never average it: sum both parts, then divide.", "Outcome"),
]
assert len(POP) == pop.shape[1] and len(CRM) == crm.shape[1]

def number(v):
    return float(v.strip("%")) / 100 if isinstance(v, str) else v

def rows(df, meta):
    out = []
    for i, (col, m) in enumerate(zip(df.columns, meta), 1):
        s = df[col]
        if m[2] in ("Share",):
            s = s.map(number)
        num = pd.api.types.is_numeric_dtype(s)
        v0 = df[col].dropna().iloc[0]
        ex = str(int(v0) if isinstance(v0, float) and v0.is_integer() and m[2] == "Count" else v0).replace("\xa0", " ").strip()
        out.append([i, re.sub(r"\s+", " ", col).strip(), m[0], m[1], m[2], ex,
                    *( [s.min(), s.median(), s.max()] if num and m[2] != "Identifier" else ["", "", ""]),
                    int(df[col].isna().sum()), int(df[col].nunique()), m[3], m[4], m[5], m[6]])
    return out

HEAD = ["No.", "Source column", "Clean name", "Definition", "Unit", "Example", "Min", "Median", "Max",
        "Blank rows", "Distinct values", "Formula or relationship", "Basis for definition", "Quality note", "Use in analysis"]
WID = [6, 38, 25, 42, 12, 24, 11, 11, 12, 9, 10, 36, 18, 48, 17]

wb = Workbook()
thin = Side(style="thin", color="D9D9D9")
def sheet(name, title, note, head, data, widths, fmt=None):
    ws = wb.create_sheet(name)
    ws["A1"], ws["A2"] = title, note
    ws["A1"].font = Font(name="Calibri", size=14, bold=True)
    ws["A2"].font = Font(name="Calibri", size=10, color="595959")
    for r, line in enumerate([head] + data, 4):
        for c, v in enumerate(line, 1):
            x = ws.cell(r, c, v)
            x.font = Font(name="Calibri", size=10, bold=r == 4, color="FFFFFF" if r == 4 else "000000")
            x.alignment = Alignment(wrap_text=True, vertical="center" if r == 4 else "top")
            x.border = Border(bottom=thin)
            if r == 4:
                x.fill = PatternFill("solid", fgColor="1F3A4D")
            elif fmt:
                x.number_format = fmt(head[c - 1], line) or "General"
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = "D5" if len(head) > 9 else "A5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(head))}{4 + len(data)}"
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    return ws

def stat_fmt(h, line):
    if h in ("Min", "Median", "Max"):
        return {"Share": "0.0%", "Percent": "0.0", "Days": "#,##0.0", "Appearances": "0.0"}.get(line[4], "#,##0")

sheet("Demographics", "population_education_income", "35 rows, one per health unit, and 36 columns. Counts are rounded to the nearest 5. Percent columns are stored as 18.9, meaning 18.9%.", HEAD, rows(pop, POP), WID, stat_fmt)
sheet("Criminal offences", "Criminal_Offences", "1,674 rows, one per court location and offence type, and 21 columns. Share columns are shown here as percentages.", HEAD, rows(crm, CRM), WID, stat_fmt)

# offence codes
TYPES = {"Youth Criminal Justice Act": "Offences under the youth justice statute itself, such as failing to comply with a youth sentence. Not all youth crime.",
 "Other C.C. Traffic": "Criminal Code driving offences other than impaired driving.", "Residual Criminal Code": "Criminal Code offences not listed elsewhere.",
 "Fail to Appear": "Not attending court when required.", "Breach of Probation": "Breaking the terms of a probation order.",
 "Fail to Comply With Order": "Breaking the terms of a court order, such as bail conditions.", "Unlawfully at Large": "Escaping or not returning to custody."}
c = crm.copy()
c.columns = [m[0] for m in CRM]
c["offence_group"] = c.offence_group.replace("Admin of Justice", "Administration of Justice")
t = c.groupby(["offence_group", "offence_type"])[["cases_received", "cases_disposed", "disposed_after_trial"]].sum().reset_index()
t = t.sort_values(["offence_group", "cases_received"], ascending=[True, False])
tot = t.cases_received.sum()
codes = [[r.offence_group, r.offence_type, TYPES.get(r.offence_type, ""), r.cases_received, r.cases_received / tot, r.cases_disposed, r.disposed_after_trial, r.disposed_after_trial / r.cases_disposed] for r in t.itertuples()]
codes.append(["All", "Total", "", int(tot), 1, int(t.cases_disposed.sum()), int(t.disposed_after_trial.sum()), t.disposed_after_trial.sum() / t.cases_disposed.sum()])
sheet("Offence codes", "Offence groups and types", "Group names are merged as described in the quality log. Notes are general descriptions, not definitions supplied with the file.",
      ["Offence group", "Offence type", "Note", "Cases received", "Share of cases", "Cases disposed", "After trial", "Trial rate"], codes, [28, 30, 60, 12, 12, 12, 12, 11],
      lambda h, l: "0.0%" if h in ("Share of cases", "Trial rate") else "#,##0")

# court mapping
clean = lambda v: re.sub(r"\s*\[?\d{4}-[A-Z]\]?\s*$", "", v.replace("\xa0", " ").strip()).replace(", Ontario", "").strip()
c["health_unit"] = c.health_unit.map(clean)
units = set(pop.Geography.map(clean))
assert set(c.health_unit) == units, set(c.health_unit) ^ units
FIX = {"Ottawa": ("No match in file", "Ottawa has its own health unit, which is missing from the demographics sheet. Keep in provincial totals, exclude from driver analysis."),
       "Perth": ("Leeds, Grenville and Lanark District Health Unit", "The town of Perth is in Lanark County. Probably matched on name to Perth District, whose court is Stratford."),
       "Simcoe": ("Haldimand-Norfolk Health Unit", "The town of Simcoe is in Norfolk County. Probably matched on name to Simcoe Muskoka.")}
m = c.groupby(["health_unit", "court_location"])[["cases_received", "disposed_after_trial"]].sum().reset_index()
mp = [[r.court_location, r.health_unit, FIX.get(r.court_location, (r.health_unit,))[0], "Review" if r.court_location in FIX else "OK", r.cases_received, r.disposed_after_trial, FIX.get(r.court_location, ("", ""))[1]] for r in m.itertuples()]
mp.sort(key=lambda r: (r[3] == "OK", r[0]))
ws = sheet("Court mapping", "Court location to health unit", "54 courts in 35 health units. The three courts marked Review come first. Proposed units rest on Ontario geography and the court service's own regions, not on the file.",
      ["Court location", "Health unit in file", "Proposed health unit", "Status", "Cases received", "After trial", "Reason"], mp, [20, 50, 50, 10, 12, 10, 70], lambda h, l: "#,##0")
for r in range(5, 8):
    for x in ws[r]:
        x.fill = PatternFill("solid", fgColor="FFF2CC")

LOG = [
 ["High", "Criminal_Offences", "Ottawa court (889 cases) is assigned to Leeds, Grenville and Lanark. Ottawa's own health unit is not in the demographics sheet.", "31 rows", "Exclude Ottawa from driver analysis and keep it in provincial totals. To include it, add its 2011 demographics (see the dashboard's Data notes page)."],
 ["High", "Criminal_Offences", "Perth and Simcoe courts appear matched on name to the wrong health units.", "62 rows", "Reassign as shown on the Court mapping sheet. The court service lists Perth in its East region and Simcoe in Central West, which supports the change."],
 ["High", "Both", "The file covers youth court cases only, but does not say so. Its layout and court figures follow the Ontario Court of Justice report 'Offence Based Statistics, Youth Criminal Cases'.", "All rows", "Describe results as youth court cases, never as all crime or adult crime."],
 ["High", "Both", "Counts follow population size (correlation of 0.93 between cases and population).", "All counts", "Compare rates, not counts. Proposed base: people aged 17 and under in economic families."],
 ["Medium", "Criminal_Offences", "Trials are rare: 469 of 22,260 completed cases (2.1%).", "All rows", "Pool cases before calculating rates. Show uncertainty ranges."],
 ["Medium", "Criminal_Offences", "Percentages are text for 42 courts and decimals for 12.", "1,674 rows, 2 columns", "Recalculate both columns from the counts."],
 ["Medium", "Criminal_Offences", "Health unit names have 68 spellings for 35 units.", "100 rows without brackets", "Remove the code and spaces, then join on the name. All 35 units match."],
 ["Medium", "Criminal_Offences", "One offence group has two names.", "70 + 200 rows", "Merge into 'Administration of Justice'."],
 ["Low", "Criminal_Offences", "Cases received is -1.", "4 rows (IDs 52, 500, 811, 835)", "Keep. The court service nets out transfers between courts, so small negatives are valid."],
 ["Low", "Criminal_Offences", "Average days and appearances are blank although cases were completed.", "28 rows", "Leave blank. Exclude from duration averages."],
 ["Low", "Demographics", "Census families is blank for Oxford.", "1 cell", "Estimate from the lone-parent count and percentage (about 30,900)."],
 ["Low", "Demographics", "Niagara has the same postal code as Brant.", "1 cell", "Do not use postal code to place Niagara on a map."],
 ["Low", "Demographics", "Immigrant and visible minority percentages use private-household population, not total population.", "3 columns", "Use the percentages as given. Describe the base correctly."],
 ["Low", "Both", "No date is given for the court data. It is closest to the published 2013 report (48% of cells identical), and pending cases match cases received times average days over 365, so it is probably a 12-month period overlapping 2013. Demographics refer to 2010 and 2011.", "All rows", "State as a limitation. No trend analysis is possible."],
]
log = sheet("Quality log", "Data quality log", "Issues found while profiling the file, with the treatment proposed for data preparation. Nothing has been changed in the source file.",
      ["Priority", "Sheet", "Issue", "Extent", "Proposed treatment"], LOG, [10, 20, 70, 28, 70])

ws = wb["Sheet"]; ws.title = "Read me"
txt = [("Data dictionary: Ontario Open Data Crime Statistics", 14, True),
 ("Covers both sheets of the source workbook: 57 columns, 35 health units, 54 courts and 31 offence types.", 11, False), ("", 11, False),
 ("Sheets", 12, True), ("Demographics: the 36 columns of population_education_income.", 11, False), ("Criminal offences: the 21 columns of Criminal_Offences.", 11, False),
 ("Offence codes: every offence group and type, with case volumes.", 11, False), ("Court mapping: which health unit each court belongs to, with three to review.", 11, False),
 ("Quality log: 14 data issues and the treatment proposed for each.", 11, False), ("", 11, False),
 ("How to read the definitions", 12, True), ("The source file came without documentation, so the 'Basis for definition' column says where each one comes from:", 11, False),
 ("Tested in the data: the formula or relationship was recalculated and holds on every row with data, allowing for rounding.", 11, False),
 ("From the column name: the wording of the header, not independently confirmed.", 11, False), ("From the values: worked out from what the column contains.", 11, False),
 ("Court service report: the definition printed in the Ontario Court of Justice youth statistics, which use the same columns (ontariocourts.ca).", 11, False)]
for i, (s, z, b) in enumerate(txt, 1):
    ws.cell(i, 1, s).font = Font(name="Calibri", size=z, bold=b)
    ws.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")
ws.column_dimensions["A"].width = 115; ws.sheet_view.showGridLines = False
wb.save(OUT)
print("saved", OUT.name, {s.title: s.max_row for s in wb})
