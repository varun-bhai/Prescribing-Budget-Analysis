# Understanding the prescribing budget project

**Vishal**

## The question

Why did spending on five cholesterol-lowering medicines fall even though more
prescription items were issued?

I investigate this question using public NHS prescribing data for Greater
Manchester. The comparison is September 2024–August 2025 against September
2025–August 2026. The project supports budget investigation; it does not decide
which medicine a patient should receive.

## What the data contain

The saved source contains 435,705 records across 24 months, 523 published
practice/organisation codes and 80 medicine-presentation identities. The cohort
includes atorvastatin, simvastatin, rosuvastatin, pravastatin and fluvastatin
monotherapies in tablets/capsules.

A presentation identifies a particular medicine product/strength/form. Different
presentations remain separate. A prescription item is not a patient or a tablet:
one item can contain multiple tablets or capsules. There are no patient records.

## What I did

1. **Collected the records.** The downloader filters NHSBSA data to the chosen
   geography, medicines, forms and months. It saves the source and request details.
2. **Made the data consistent.** Monthly releases use different field names in
   some periods. I standardised them, normalised medicine names, checked numeric
   values and retained the source product identifiers.
3. **Built SQL analysis tables.** SQLite groups the records into monthly,
   medicine-presentation and practice comparisons.
4. **Explained the budget change.** Python separates four accounting factors,
   while handling newly/no-longer observed presentations separately.
5. **Presented the findings.** The deliverables include an interactive HTML
   dashboard, an Excel scenario workbook, an executed notebook, charts,
   and an executive memo. The HTML file is the main dashboard deliverable.
6. **Checked the results.** Source totals, SQL tables and the cost explanation
   must reconcile. Tests also cover edge cases and invalid comparison periods.

## The four factors, in everyday language

| Factor | What it asks |
| --- | --- |
| Prescription-item volume | Were more prescription items issued? |
| Product mix | Did the share of items shift between presentations? |
| Quantity per item | Were more or fewer units supplied per prescription item? |
| Effective unit cost | Did the recorded cost per unit change within the same presentation? |

Several factors can change together. Switching them in a different order can
give different intermediate explanations. The method averages all 24 possible
orders of the four factors, sharing their interactions fairly. This is called
Shapley attribution. It explains the accounts; it does not prove what caused a
change in prescribing behaviour or reimbursement costs.

Newly observed and no-longer observed presentations are shown separately.
That means presence/absence in this extract, not a medicine's launch/withdrawal.

## The main finding

| Measure | Baseline year | Comparison year | Change |
| --- | ---: | ---: | ---: |
| Adjusted actual cost | £4,624,798 | £4,296,661 | −£328,137 (−7.1%) |
| Prescription items | 4,947,978 | 5,109,311 | +161,333 (+3.3%) |

The effective unit-cost component contributed approximately **−£464,847** to
the cost change. Item-volume growth contributed approximately **+£143,050**.
Product mix, quantity per item and cohort entries/exits explain the remainder.

So, more prescription items did not necessarily mean a larger budget. Lower
effective costs within presentations outweighed the cost associated with the
increase in volume.

Adjusted actual cost includes reimbursement adjustments. I also calculate a
parallel net ingredient cost (NIC) analysis. I do not describe the observed
cost reduction as savings delivered by an intervention I implemented.

## What each deliverable is for

| Deliverable | How to use it |
| --- | --- |
| `reports/dashboard.html` | Open locally; select medicine/cost basis, inspect trends, search detail tables and export CSVs. |
| `reports/executive_memo.md` | Read the findings and proposed investigations quickly. |
| `notebooks/prescribing_budget_analysis.ipynb` | Follow the analysis with saved code outputs. |
| `outputs/budget_workbook/prescribing_budget_review.xlsx` | Review historical totals and change explicit hypothetical NIC scenario assumptions. |
| `sql/` and `src/` | Inspect how the analytical tables and attribution are calculated. |
| `data/raw/` and `data/manifest.json` | Reproduce the analysis from the saved public source and verify provenance. |

The HTML dashboard opens directly in a browser with its data included. It has
four views: overview, cost drivers, products/practices, and data/validation.
Use the medicine and cost-basis selections to explore all 12 combinations.
No installation or database connection is needed to view it. The Excel workbook
provides a separate way to review totals and change hypothetical scenario inputs.

## What the project demonstrates

- Turning an open-ended budget question into a defined analytical scope.
- API extraction, data cleaning, SQL aggregation and Python analysis.
- Distinguishing volume, mix, quantity and cost effects instead of stopping at a percentage change.
- Reconciling results and writing tests for meaningful failure cases.
- Communicating findings through an interactive dashboard, reports and spreadsheets.
- Distinguishing observed differences from causal claims or clinical quality judgements.

For an interview, start with the business question and result, then explain how
the source controls and accounting bridge support that result. Be ready to
explain one SQL query, the four-factor method and the interpretation limits.

Source: NHSBSA English Prescribing Dataset with SNOMED; NHSBSA Copyright
2021–2026, Open Government Licence v3.0. See `DATA_SOURCES.md`.
