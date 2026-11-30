**Verification record — 19 November 2026**

The included snapshot contains 24 monthly extracts and 435,705 rows. Every
monthly count and sum of items, total quantity, NIC and adjusted actual cost
reconciles to an independently queried NHSBSA API control. The fetcher rejects
cache reuse for a different configured cohort.

- **193 data/accounting checks passed:** monthly hashes and controls, cohort and
  quantity definitions, SQL rollups, complete monetary totals, practice
  contributions and cost-bridge reconciliation. See `reports/validation.json`.
- **30 tests passed:** 14 algorithm tests cover isolated drivers, interactions, identity,
  entries/exits, invalid quantities, negative adjustments, unknown costs,
  temporal symmetry and presentation-specific unit conversions. Sixteen further
  tests cover canonical months, annual-period length, overlaps, gaps, reversed
  periods and exact source-month coverage. The pipeline rejects invalid periods
  before mutating its outputs. The current snapshot was rebuilt successfully.
- **Executed notebook:** all code cells completed without error. The notebook
  and its standalone HTML preserve the outputs.
- **Excel:** nine live scenario recalculation cases passed in Artifact Tool,
  including zero, increases, −100%, blank and invalid rates; inputs were
  restored. Independent residuals are 0.00, the formula error scan is clear,
  and all three sheets were visually reviewed. Exported native chart bindings
  and formula caches were checked. Native Excel application execution was not
  performed.
- **Dashboard logic:** all 12 chemical-scope/cost-basis combinations matched
  analytical totals in a network-free Node.js DOM harness. Search, CSV content,
  tab selection and finite SVG coordinates passed. This harness does not
  emulate a full browser or verify CSS geometry. See `reports/dashboard_validation.json`.
  The initial view is checked against the adjusted-actual-cost headline.
  Currency checks cover penny-level changes and zero residuals; CSV exports
  retain unrounded values and both comparison-period labels. The print CSS
  selector exposes all four report views; actual print layout is unreviewed.
- **Browser review:** all four views were exercised in a localhost-only desktop
  preview. All 12 scope/cost combinations matched independently aggregated
  analytical values within currency rounding tolerance. Monthly and bridge
  charts rendered, product/practice searches handled matching and empty values,
  and the validation view showed all 193 checks. No console errors were observed.
  Full-page overview, driver and investigation screenshots were visually reviewed;
  four screenshots are included in `reports/screenshots/`. See
  [browser evidence](reports/browser_validation.json). Other device sizes, direct
  file-URL launch, print layout and native CSV download were not checked; the
  separate DOM harness checks CSV content and event logic.
- **Figures:** the five exported analytical charts were visually reviewed.
- **Clean-package rebuild:** the upload archive was extracted into a new
  temporary directory and the analysis runner rebuilt the database and reports
  offline. Its complete metrics JSON matched the working project's results
  exactly, all nine derived CSVs reproduced byte-for-byte, and all 30 tests passed
  in that extracted tree. All 16 saved notebook code cells have execution counts
  and no error outputs. The upload folder and matching archive have a SHA-256
  file manifest; local Markdown links resolve. The large derived database and
  local environments are excluded. See [package evidence](reports/package_validation.json).

The standalone dashboard uses inline JavaScript, SVG and embedded data with no
external libraries or network requests. Open the saved HTML locally to inspect
its interactive presentation. Its calculations are independently available in
the SQL/CSV outputs, executed notebook and Excel workbook.

Core data outputs can be rebuilt offline with `python run_analysis.py`.
The downloader can refresh the source, subject to publisher availability.
Workbook and executed-notebook snapshots need explicit regeneration/review
after a refresh; the Python analysis runner does not silently update them.

The extracted-copy check reuses the tested Python environment; it does not claim
a second dependency installation or a remotely executed GitHub CI run. No public
dashboard or repository has been published. Power BI prototypes remain deferred
and excluded from the deliverables following the choice to use HTML.
