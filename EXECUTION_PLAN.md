# Execution plan

**Question for Canadian Tire:** where in Ontario is youth crime that matters to a retailer highest, what goes with it, and what should the company do differently by region?

The brief asks three questions (drivers of crime, youth act offences against all offences, drivers of trial rate). Each is answered, then turned into what it means for a retailer.

| Step | Work | Output | Status |
|---|---|---|---|
| 1. Prepare | Clean and join both sheets, correct three courts, run validation checks | `scripts/01` to `03`, `data/clean/`, `deliverables/Data Dictionary.xlsx`, first dashboard pages | Done |
| 2. Correlate | Rank correlations between 15 demographic measures and each case rate, corrected for testing many at once. Repeat with the north–south gap removed and within the south only | `scripts/04_correlations.py`, three dashboard pages (What drives cases, Youth act offences, Trial rate) | Done |
| 3. Model | Small regressions on two or three characteristics, with uncertainty ranges, plus a ridge and lasso cross-check | `scripts/05_models.py`, dashboard page "Small models" | Done |
| 4. Extra analysis | How long cases take, how they end, trial-date endings, which courts differ from their offence mix, and court-level regressions | `scripts/06_court_outcomes.py`, pages "Case journey" and "Courts compared" | Done |
| 5. Deliver | Client presentation (20 slides, 15 main and 5 appendix) and a 16-page analytic summary, both built from the checked data | `deliverables/` folder, `scripts/07` to `10` | Done |

## How each question is tailored

| Brief | Method | What it means for Canadian Tire |
|---|---|---|
| Drivers of crime | Case rates per 1,000 people aged 17 and under, for all cases and for stock loss, store damage, and safety offences | Which regions may justify more loss prevention, store security or staff training |
| Youth act offences against the rest | Compare with all *other* offences, because youth act cases are part of the total | Whether one regional approach fits both, or repeat involvement with the courts needs a separate community response |
| Drivers of trial rate | Pool cases by offence type and court, and allow for small numbers | What to expect after reporting an offence: how often cases go to trial, how long they take, how often they are withdrawn |

## Step 2 findings

- **Cases:** immigrant share (correlation about -0.7) and high school completion link to lower youth case rates, and both hold with the north–south gap removed. Male lone-parent share and employment rate look strong until the gap is removed, then fade. Income and low-income measures are not reliable.
- **Retail groups:** store damage and break-ins has the sturdiest pattern (immigrant share -0.79, holding within the south). Stock loss and safety offences are mostly a north–south pattern.
- **Youth act offences vs other offences:** the same drivers, except for unemployment measures. Even that difference is not reliable once the north–south gap is removed.
- **Trial rate:** offence type matters most (sexual offences 14 to 16%, theft 0.5%). No area characteristic is reliable. Four areas (Northwestern, Peel, Windsor-Essex, Eastern Ontario) have clearly more trials than their offence mix predicts, and they are demographically unlike each other.
- **Ottawa:** the exclusion was tested three ways (population gap, effect on Leeds, and the full range of values Ottawa could take). Adding Ottawa's demographics to `data/external/ottawa_demographics.csv` brings it into every page automatically (tested with a dummy row).

## Step 3 findings

What the models are: regressions that put region and one or two characteristics into one model, to see which links from the correlation pages survive when the others are held the same. They are about explanation. They are not forecasts and not causal effects.

- **Region is a clear link in every risk type.** Northern areas run at 2.0 to 4.4 times the rate of the rest of Ontario on their own, and at 1.6 to 2.5 times with the other characteristics held the same.
- **Store damage and break-ins:** the link with immigrant share holds after region and high school completion are held the same (about 15% lower per 12 points). The high school completion link holds only when larger areas count more.
- **Youth act offences:** the link with immigrant share holds after region (about half the rate per standard deviation).
- **Stock loss, staff safety, other offences and all youth cases:** no characteristic holds in both checks once region is held the same. The earlier immigration and education correlations do not survive for these.
- **The north–south gap:** immigrant share and high school completion account for about a third of it for store damage. For the others they account for little.
- **Ridge and lasso agree** on which characteristics matter and in which direction, and add one lead: male lone-parent share goes with higher rates in every risk type.
- **Trial rate:** no characteristic links to the trial rate once each area's offence mix is accounted for, and the unexplained differences between areas remain.
- **Method note:** the three combinations of characteristics were set in advance. A leave-one-area-out check is used only to confirm the models are not fitting noise, never as a forecast.

## Step 4 findings

- **Length:** stock-loss cases take about 119 days (3.9 months) and 4.5 court appearances. Store damage takes 142 days, staff-safety cases 171 days. Pending cases match cases received times average days over 365, which fits a 12-month period.
- **How cases end:** 61% of stock-loss cases are withdrawn or stayed and 35% end in a guilty plea. The file does not say why a case is withdrawn.
- **Trial dates:** 82% of stock-loss cases that reached a trial date ended that day without a trial (119 cases, so rough). No court stands out on this beyond chance, so it is the same everywhere.
- **The court matters:** after accounting for offence mix, Newmarket, Toronto and Brampton withdraw or stay far more than expected (1.3 to 1.6 times) and 13 courts fewer. Differences between courts are about 15 times what chance gives.
- **Models:** northern region and court size do not clearly go with case length, withdrawals, guilty pleas or trial-date endings, and account for little of the differences. Toronto is one court, so it is described, not modelled.
- **Communities:** withdrawals link to several census characteristics, but the links come mostly from Toronto, Peel and York and fade without them.
- **Retail focus:** the 12 courts that hear the most stock-loss cases hear 68% of them.
- **Ottawa** is included in all court analyses, because they need no demographics.

## Deliverables (step 5)

- `deliverables/Canadian Tire - Youth crime and retail risk (presentation).pptx`: 20 slides with speaker notes. Charts are native and editable, and dashboard screenshots are used where they read well.
- `deliverables/Canadian Tire - Youth crime and retail risk (analytic summary).docx`: 16 pages with tables, figures and appendices.
- `deliverables/facts.json`: every number used in the two files, read from `data/clean/`, so nothing is typed by hand.
- `deliverables/images/`: the dashboard screenshots.
- `deliverables/dashboard/`: the dashboard, with its own copy of the checked data (`scripts/11_package_dashboard.py` refreshes it), so it runs on its own.
- `deliverables/Data Dictionary.xlsx`: all 57 columns, offence codes, the court mapping and the data quality log.
- `README.md` explains the whole folder, and the scripts complete the set.

To rebuild after any data change, run scripts 02 to 06 and 01, then 07 to 10. Scripts 07 to 10 need `playwright` with Microsoft Edge, and the `pptxgenjs` and `docx` Node packages (set `NODE_PATH` to their folder and `APPLY_THEME_JS` to the PowerPoint skill's `apply_theme.js`).

## Decisions made

- **Rates, not counts.** Counts mostly reflect population.
- **Ottawa** stays in Ontario totals and out of driver analysis. The dashboard's Data notes page gives the evidence and the fix.
- **Perth and Simcoe courts** are moved to the health units they sit in.
- **Retail groupings** are our judgement: stock loss, store damage and break-ins, staff and customer safety.
- **Demographics describe areas, not people.** No recommendation will be based on immigration or visible minority share.

## What would make it stronger

Canadian Tire's own store locations, stock loss and incident records by region. With those, the court data becomes a check on internal patterns instead of the main evidence.

## Run it

```
pip install -r requirements.txt
python scripts/02_prepare_data.py
python scripts/03_check_ottawa.py
python scripts/04_correlations.py
python scripts/05_models.py
python scripts/06_court_outcomes.py
python scripts/01_build_data_dictionary.py
python scripts/07_capture_screenshots.py
python scripts/08_collect_facts.py
node scripts/09_build_deck.js
node scripts/10_build_summary.js
python scripts/11_package_dashboard.py
cd deliverables/dashboard
streamlit run streamlit_app.py
```
