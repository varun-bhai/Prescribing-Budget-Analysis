**Prescribing Budget Analysis: Greater Manchester Statins**

**Vishal**

I investigate why a prescribing budget changes and which medicine presentations deserve further review. The project combines public NHS prescribing records, SQLite, Python, an interactive HTML dashboard and an Excel scenario workbook. Its central result is an accounting explanation of cost change across prescription-item volume, product mix, units per item and effective unit costs.

**Open the dashboard:** download this repository and open [reports/dashboard.html](reports/dashboard.html) in a browser. It works offline with embedded data and needs no server or Python installation for viewing. The default view shows all five statins using adjusted actual cost. GitHub's file view displays HTML source; download the file to use its interactive controls.

**Observed results**

| Measure | Baseline | Comparison |
| --- | ---: | ---: |
| Adjusted actual cost | £4,624,798 | £4,296,661 |
| Net ingredient cost | £5,548,623 | £4,993,403 |
| Prescription items | 4,947,978 | 5,109,311 |

Adjusted actual cost fell **£328,137 (7.1%)**, while prescription items rose **3.3%**. The largest downward accounting component was effective cost per unit (−£464,847); item-volume growth contributed +£143,050. These components explain the observed cost change and do not establish causes or measured intervention savings.

The source snapshot contains **435,705 records**, **24 months**, **523 published practice/organisation codes**, and **80 source presentation identities**. All **193** source/SQL/accounting checks and **30** tests passed (14 attribution-method tests and 16 period/coverage tests).

![Adjusted prescribing-cost attribution](reports/charts/02_bridge_actual_cost.png)

**Defined scope**

| Setting | Selection |
| --- | --- |
| Geography | Greater Manchester Integrated Care Board, source code `QOP` |
| Medicines | Atorvastatin, simvastatin, rosuvastatin, pravastatin and fluvastatin monotherapies |
| Presentations | Tablets and capsules; source chemical-name and presentation filters are in `config.json` |
| Baseline | September 2024–August 2025 |
| Comparison | September 2025–August 2026 |
| Cost measures | Adjusted actual cost as the headline measure; net ingredient cost (NIC) as a parallel basic-cost view |
| Currency | GBP |

All published practice/organisation types within this filtered ICB cohort are retained. The analysis concerns this cohort; it does not measure all NHS prescribing, patient counts or medicine use in India.

**Explore the project**

- [Plain-language project walkthrough](PROJECT_WALKTHROUGH.md): the question, workflow, findings and what each deliverable does.
- [Interactive report](reports/dashboard.html): download/open locally to use chemical and cost-basis selections, monthly trends, the cost bridge, detail searches and CSV exports.
- [Executive budget review](reports/executive_memo.md): observed change, presentation contributions and recommended investigations.
- [Executed analytical notebook](notebooks/prescribing_budget_analysis.ipynb).
- [Excel budget review and scenario workbook](outputs/budget_workbook/prescribing_budget_review.xlsx).
- [Methodology and metric definitions](METHODOLOGY.md).
- [Source provenance and licence](DATA_SOURCES.md).
- [Validation evidence](reports/validation.json).
- [Research and implementation decisions](references/RESEARCH_NOTES.md).

**What I implemented**

- A server-filtered NHSBSA extraction with monthly schema inspection, pagination, source-control queries, cached snapshots and checksums.
- A SQLite analytical model with monthly presentation, practice and budget views.
- A four-factor, order-averaged cost decomposition, with observed entries/exits and undefined adjustments reported separately.
- Parallel NIC and adjusted-cost analyses for all five chemicals together and each chemical separately.
- Source-to-extract and SQL reconciliations, accounting checks, and unit tests of the attribution method.
- A standalone HTML dashboard with scope/cost-basis filters, monthly trends, an accounting bridge, searchable details and period-labelled CSV exports.
- An executive report and a workbook connecting the historical analysis to explicit hypothetical cost scenarios.

**Reproduce the analysis**

Use Python 3.12 (the tested version). From this project folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python run_analysis.py
```

On Windows, activate with `.venv\Scripts\activate`.

The runner uses the saved source snapshot offline. It rebuilds the SQLite database, analytical CSVs, charts, metrics, validation evidence, executive memo, report-data JSON and standalone HTML dashboard. It stops if its quality checks fail. Open `reports/dashboard.html` after a successful run.

To run the tests:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

The Excel workbook is a reviewed snapshot with live scenario formulas. It is not recreated by `run_analysis.py`; `data/processed/workbook_inputs.json` provides the corresponding analytical inputs. The saved notebook provides an executed walkthrough and can be explored with Jupyter.

For notebook execution, install `requirements-notebook.txt` and run `python scripts/execute_notebook.py`. `scripts/make_notebook.py` reconstructs the annotated notebook before execution if needed. The optional Excel authoring script requires the Artifact Tool environment; the supplied workbook works independently in spreadsheet software.

See [verification details](VERIFICATION.md) for the checks and their limits. Dashboard calculation/filter logic was tested in a minimal DOM harness, followed by a desktop browser review of all four views and all 12 scope/cost combinations. [Browser evidence](reports/browser_validation.json) includes matching financial totals, searches and screenshots. Print layout and other device sizes were not reviewed. Excel recalculation was tested in Artifact Tool; native Excel was not run.

**Acquire the source again**

```sh
python scripts/fetch_data.py
```

Acquisition requires internet access and uses Python's standard library. Validated cached monthly extracts are reused. To download the configured months again:

```sh
python scripts/fetch_data.py --refresh
python run_analysis.py
```

Changing the cohort or periods requires a matching extraction and a review of workbook/notebook snapshots. Historical source revisions can produce different results; preserve the manifest when comparing runs.

**Project structure**

```text
config.json                 Cohort, periods, source and acquisition settings
data/raw/                   Monthly filtered source snapshots and request provenance
data/manifest.json          Snapshot hashes and source-control evidence
data/processed/             SQLite model, analytical CSVs and workbook inputs
sql/                        Schema, analytical views and business queries
src/prescribing_budget/     Analysis pipeline and decomposition implementation
scripts/                    Source acquisition and offline HTML report builder
tests/                      Accounting and edge-case tests
notebooks/                  Executed analytical walkthrough
reports/                    Dashboard, charts, executive memo and validation
outputs/budget_workbook/    Excel review/scenario workbook
references/                 Research decisions and references
run_analysis.py             Offline analysis/report entry point
```

**GitHub package**

Run `python scripts/package_project.py` to create the matching `github_upload/` folder and `dist/prescribing-budget-analysis.zip`. Upload the contents of `github_upload/` at the root of your repository, or extract the ZIP and upload its contents, preserving the directories and hidden files. The package includes the real source snapshots, code, executed notebook, reports and workbook. `PACKAGE_MANIFEST.json` records a SHA-256 hash for every included file. It excludes local environments, temporary files and the large derived SQLite database. `python run_analysis.py` rebuilds that database offline from the included extracts. The analytical CSVs also provide report-ready tables for BI tools. See [upload instructions](UPLOAD_TO_GITHUB.md). Run `python scripts/check_package.py` to verify the archive in a fresh extraction, reproduce its analytical outputs and run its tests.

**Interpretation**

The bridge allocates an observed accounting change; it does not identify causal effects. Effective adjusted unit cost can reflect reimbursement adjustments and allowances. Practice comparisons are not adjusted for patient mix and do not establish prescribing quality. An observed entry/exit is presence in this cohort, not a market launch or withdrawal. Scenarios are assumptions at fixed factors, not forecasts or measured savings. No patient-level treatment, drug-switching or clinical-outcome recommendation is made.

Source: [NHSBSA English Prescribing Dataset with SNOMED](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code). **NHSBSA Copyright 2021-2026.** Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). This project adapts the source data and is not endorsed by NHSBSA.
