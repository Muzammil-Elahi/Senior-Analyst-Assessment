# Youth crime and retail risk in Ontario

Canadian Tire Advanced Analytics case study. It combines Ontario youth court cases with 2011 census characteristics to show where youth crime that matters to a retailer is highest, what goes with it, and what happens after a case is filed.

## Start here

| If you want to | Open |
|---|---|
| Read the story in 20 slides | `deliverables/Canadian Tire - Youth crime and retail risk (presentation).pptx` |
| Read the full write-up (16 pages) | `deliverables/Canadian Tire - Youth crime and retail risk (analytic summary).docx` |
| Explore the data yourself | The dashboard, below |
| See what every column means | `deliverables/Data Dictionary.xlsx` |
| See the plan and findings by step | `EXECUTION_PLAN.md` |

## What is in this folder

```
README.md                      this file
EXECUTION_PLAN.md              plan, decisions, findings for each step, run order
requirements.txt               Python packages for the scripts
Ontario Open Data Crime Statistics.xlsx    source data (not in the repo, see below)
Advanced Analytics case study.docx         the brief (not in the repo, see below)
scripts/                       every step, numbered in run order
data/clean/                    checked data written by the scripts
deliverables/
  Canadian Tire - ... (presentation).pptx
  Canadian Tire - ... (analytic summary).docx
  Data Dictionary.xlsx         all 57 columns, offence codes, court mapping, data quality log
  dashboard/                   the Streamlit dashboard, runs on its own
  images/                      dashboard screenshots used in the deck and report
  facts.json                   every number used in the deck and report
```

**Files not in the repo.** The source data workbook and the case study brief are listed in `.gitignore` and are not tracked. To reproduce the analysis, place `Ontario Open Data Crime Statistics.xlsx` in the project folder (next to this file) before running the scripts. The checked data in `data/clean/` is included, so the dashboard runs without it.

## Run the dashboard

You need Python 3.10 or later.

```
cd deliverables/dashboard
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Run it from that folder so the theme loads. The dashboard has its own copy of the checked data in `deliverables/dashboard/data/clean`, so this folder can be sent or used on its own.

| Page | Question it answers |
|---|---|
| Retail exposure | Where is youth crime that matters to a retailer highest? |
| What drives cases | Which community characteristics go with case rates? |
| Youth act offences | Are the drivers different for youth act offences? |
| Small models | Which links still hold when characteristics are held together? |
| Trial rate | What drives the trial rate? |
| Case journey | How long do cases take and how do they end? |
| Courts compared | Which courts differ from what their offence mix predicts? |
| Data notes | Data fixes, the Ottawa decision and all validation checks |

Every page opens with the answer, explains how to read it, and closes with what it means for Canadian Tire. Every chart has a table view.

## Reproduce the analysis

Install the packages, then run the scripts from the project folder in this order. Each step writes to `data/clean/` and stops with an error if a validation check fails.

```
pip install -r requirements.txt
python scripts/02_prepare_data.py          # clean and join the two sheets (23 checks)
python scripts/03_check_ottawa.py          # test the Ottawa exclusion
python scripts/04_correlations.py          # correlations with 15 characteristics (8 checks)
python scripts/05_models.py                # small regressions and a ridge and lasso cross-check (9 checks)
python scripts/06_court_outcomes.py        # case journey and court comparison (14 checks)
python scripts/01_build_data_dictionary.py # deliverables/Data Dictionary.xlsx
```

All 54 checks pass at the time of delivery. Scripts use only NumPy and pandas for the statistics, so they run where SciPy is blocked.

## Rebuild the presentation and report

Only needed if the data changes. These steps also need `playwright` (with Microsoft Edge), and the `pptxgenjs` and `docx` Node packages.

```
python scripts/07_capture_screenshots.py   # copies the data into the dashboard, then captures charts
python scripts/08_collect_facts.py         # gathers every number into deliverables/facts.json
node scripts/09_build_deck.js              # needs NODE_PATH and APPLY_THEME_JS set (see the script header)
node scripts/10_build_summary.js           # needs NODE_PATH set
python scripts/11_package_dashboard.py     # refreshes the dashboard's data copy (07 already does this)
```

Close the two Office files before rebuilding, or the write will fail.

## The main results

- **Region first.** Northern Ontario's youth case rate is 2.0 times the rest of the province for stock loss, 4.4 times for store damage and break-ins, and 2.6 times for staff and customer safety.
- **Community makeup adds little beyond region.** Held together with region, only immigrant share still links to lower rates, and only for store damage and youth act offences.
- **After a case is filed.** A stock-loss case stays open about four months. 61% are withdrawn or stayed, 35% end in a guilty plea and 0.6% reach trial. 74% of cases that reach a trial date end without a trial.
- **The court matters.** Newmarket, Toronto and Brampton withdraw or stay far more cases than their offence mix predicts.
- **Trial rate** depends on the offence type, not the community.

## Decisions to know about

- **Youth court data.** The file does not say so. Its layout and totals match the Ontario Court of Justice youth statistics.
- **Ottawa.** Its 889 cases are in the court data, but the census sheet has no Ottawa row (the file is short 883,376 people, within 15 of Ottawa's 2011 population). Ottawa is left out of the demographic analysis and kept in every total and all court analyses. To bring it in, add one row to `data/external/ottawa_demographics.csv` (column names are in `scripts/02_prepare_data.py`), then rerun the scripts.
- **Two courts moved.** Perth and Simcoe were matched to the wrong health units and were reassigned.
- **Rates, not counts.** Cases per 1,000 people aged 17 and under, because raw counts mostly measure population.

## Limits

Youth court only. Court location, not store location. One undated period that fits a 12-month window. Thirty-five health units, seven of them northern. Results are links between area averages, not causes, and say nothing about individuals. The next step is to join Canadian Tire's own incident, shrink and store-location data.
