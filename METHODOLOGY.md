**Methodology and Metric Definitions**

**Vishal**

The decision is to explain the change in a defined prescribing budget and identify presentations for further financial or service investigation. This is a descriptive accounting analysis of public administrative data.

**Population and comparison**

The source cohort is Greater Manchester ICB (`QOP`) and five statin monotherapies in tablet/capsule presentations. The downloader applies exact source chemical-name matches and case-insensitive presentation-name filters, as recorded in `config.json`. The scope retains every published practice/organisation type satisfying those rules. It excludes other chemicals, combination products and liquid forms through these filters.

The baseline is September 2024–August 2025 and the comparison September 2025–August 2026: two complete 12-month periods covering matching calendar months. These are equal-length descriptive comparisons, not a controlled before/after intervention study.

**Source preparation and identity**

Monthly resources are discovered through publisher metadata. The acquisition script probes each resource's actual fields before querying. Historical field aliases are mapped to canonical names; a six-digit `YEAR_MONTH` is normalized to `YYYY-MM`. Source schema details, mappings, exact requests and monthly controls remain with each compressed extract.

The analytical source-row grain retains practice, month, presentation and prescribed quantity-per-item information. Multiple rows for one practice/presentation/month can be valid because quantity patterns differ. The pipeline does not silently deduplicate these records.

Presentation identity is `SNOMED:<source SNOMED code>` where supplied; otherwise it is `BNF:<source BNF presentation code>`. Both source identifiers remain available. No inferred historical product crosswalk is applied. Thus, changed or missing identifiers can affect cohort entry/exit, and those categories require source review before interpretation as a medicine change.

Rosuvastatin calcium, pravastatin sodium and fluvastatin sodium labels are normalized to their shorter chemical names for grouping; original chemical labels and codes are retained. The latest observed presentation/practice label is used in comparison tables. That is a display choice, not an assumption that the latest label was valid throughout history.

**SQLite model**

| Object | Grain / purpose |
| --- | --- |
| `prescribing_raw` | Canonical extracted records retaining published quantities, costs and source labels |
| `product_month` | Month × presentation identity × normalized chemical; sums items, total quantity, NIC and adjusted cost |
| `practice_month` | Month × practice/organisation code × chemical |
| `monthly_budget` | Monthly items and costs for the defined cohort; distinct presentation count |

The annual decomposition aggregates product-month values to presentation × comparison period. The SQL business query uses conditional aggregation and a window rank to identify chemical-level cost changes. Monetary rollups are additive; physical quantities are retained within presentation and are not interpreted as a common dose across chemicals.

**Metric definitions**

| Metric | Definition |
| --- | --- |
| Prescription items | Sum of source `ITEMS`; not unique patients, prescriptions forms or treatment days |
| Total quantity within a presentation | Sum of `TOTAL_QUANTITY`; source row identity is `QUANTITY × ITEMS` |
| Units per item | Presentation total quantity divided by presentation items |
| NIC | Sum of net ingredient cost, GBP; a basic-cost measure |
| Adjusted actual cost | Sum of source `ACTUAL_COST`, GBP; includes source reimbursement adjustments and allowances |
| NIC per unit | Presentation NIC divided by its total quantity |
| Effective adjusted cost per unit | Presentation adjusted cost divided by its total quantity |
| Cost per item | Cost divided by item count; combines units-per-item, product composition and unit-cost effects |
| Annual cost change | Comparison cost minus baseline cost |
| Percentage cost change | Annual change divided by baseline cost, when baseline is nonzero |
| Product or practice contribution | Its comparison-period cost minus baseline-period cost |

The [publisher's field dictionary](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code/resource/30b74257-9912-4b54-8990-8eec2a4b7f14) supplies the source definitions. OpenPrescribing explains why [NIC and adjusted actual cost have different interpretations for price-per-unit work](https://openprescribing.net/price-per-unit-faq/). This project calculates both bridges. The adjusted-cost unit effect is labelled effective cost, never a pure market-price effect.

**Four-factor cost bridge**

For presentations with positive items and total quantities and valid nonnegative cost in both periods, define:

- `N[t]`: total item count within this comparable presentation cohort.
- `s[k,t]`: presentation `k`'s share of these items.
- `q[k,t]`: its physical units per item.
- `p[k,t]`: its cost per physical unit for the chosen cost basis.

The identity is:

```text
Cost[t] = N[t] × sum over k of (s[k,t] × q[k,t] × p[k,t])
```

Each term in the sum contributes GBP per item, so presentation-specific physical units cancel within its term. This avoids adding tablets, capsules, strengths or formulations as a single clinical quantity.

The four drivers are total item volume (`N`), presentation mix (`s`), units per item (`q`) and cost per unit (`p`). For each of the 24 orders, the algorithm starts with baseline factors and replaces one at a time with comparison factors. It records each marginal cost change and averages over the orders. This distributes interactions without privileging one replacement order, and the contributions add to the common-cohort change up to numerical tolerance. It is an exact Shapley accounting attribution implemented independently for this project.

The decomposition is calculated for NIC and adjusted actual cost, for all five chemicals together and each chemical separately. A chemical-level decomposition is recalculated within that chemical's own comparable population. Its individual factor contributions need not sum to the same factors in the all-chemical decomposition because the item-volume and mix populations differ. The chemical cost changes themselves do sum to the overall change.

**Entries, exits and undefined factors**

Presentations valid only in the comparison period contribute their observed comparison cost as cohort entries. Valid presentations observed only in the baseline contribute negative baseline cost as cohort exits. These are observation categories, not drug-market events.

Invalid or undefined factors and negative-cost adjustments are retained in a separate unallocated component. The generic decomposition function preserves unknown/nonfinite costs as null and marks the associated totals incomplete; finite observed totals must not then be presented as complete budgets. The production pipeline rejects nonfinite source numbers and checks source completeness, positive quantities and complete decomposition totals.

The full bridge is:

```text
Observed cost change = volume + mix + quantity-per-item + unit-cost
                     + observed entry + observed exit + unallocated
```

Rounding is applied only for display. Reconciliation uses unrounded values, and displayed rounded components can differ slightly from displayed rounded totals.

**Validation and reconciliation**

The acquisition process independently queries each resource for row count and sums of items, total quantity, NIC and adjusted cost. Downloaded pages must reconcile before the monthly file is accepted. The analysis checks its hash against the manifest, verifies cohort fields and quantity identities, compares SQL rollups with source values, checks product identity consistency and identical analytical rows, and reconciles practice and decomposition contributions to scope-level changes.

Unit tests cover unchanged data, isolated factor changes, shared interactions, entries/exits, invalid quantities, negative adjustments, missing/nonfinite values, period reversal and presentation-specific unit conversion. These tests verify the accounting implementation; source-control checks verify the acquired real cohort.

**Decision use and limitations**

Presentations and practices with large absolute changes are investigation priorities. Practice differences are not adjusted for population size, age, diagnosis, disease severity, case mix or organisational changes. The source contains no patient-level treatment history for this analysis. Item growth must not be interpreted directly as more patients or higher adherence.

A unit-cost change can reflect published reimbursement rules, discounts, pack effects or other changes. A product-mix contribution does not establish a clinical cause or a substitute medicine. Apparent entrants/exits may reflect identifiers or source coverage. Aggregate findings do not establish inappropriate prescribing, treatment effectiveness or achievable savings.

The Excel workbook's scenario formulas vary explicit cost/quantity assumptions around published inputs. They hold other model factors fixed as documented in the workbook. These are sensitivity scenarios, not forecasts or measured intervention outcomes.

The methods are informed by [drug-cost decomposition research](https://www.pmprb-cepmb.gc.ca/view.asp?ccid=887&lang=en&wbdisable=true) and [order-averaged decomposition methods](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1163.pdf). Research and code decisions are documented in [RESEARCH_NOTES.md](references/RESEARCH_NOTES.md).
