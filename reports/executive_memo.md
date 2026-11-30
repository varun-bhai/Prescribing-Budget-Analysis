# Prescribing budget review

**Vishal** | NHS GREATER MANCHESTER INTEGRATED CARE BOARD

Comparison: 2024-09 to 2025-08 versus 2025-09 to 2026-08.

Adjusted actual cost changed from **£4,624,798** to **£4,296,661**, a change of **−£328,137 (-7.1%)**. Basic NIC changed by −£555,219.

The extract contains 435,705 source rows, 523 practice/organisation codes and 80 presentation identities across 24 months. This is a defined ICB/statin cohort, not all prescribing or all NHS costs.

## What accounts for the change

| Component | Adjusted actual cost contribution |
|---|---:|
| Prescription-item volume | £143,050 |
| Presentation mix | £31,704 |
| Units per prescription item | −£38,724 |
| Effective cost per unit | −£464,847 |
| Newly observed presentations | £759 |
| No longer observed presentations | −£79 |
| Undefined factors / adjustments | £0 |

The largest absolute component is **effective cost per unit**, at **−£464,847**. The order-averaged bridge allocates interactions across all 24 orders and reconciles exactly to the observed change, subject to floating-point tolerance.

## Presentations to investigate

| Presentation | Adjusted actual cost change |
|---|---:|
| Atorvastatin 20mg tablets | −£209,661 |
| Rosuvastatin 10mg tablets | £175,037 |
| Atorvastatin 80mg tablets | −£124,273 |
| Atorvastatin 40mg tablets | −£112,646 |
| Rosuvastatin 5mg tablets | £97,106 |
| Simvastatin 20mg tablets | −£79,062 |
| Atorvastatin 10mg tablets | −£61,783 |
| Rosuvastatin 20mg tablets | £46,704 |

## Recommended follow-up

1. Review the leading presentation contributions in the source-linked dictionary and compare NIC and adjusted-cost bridges. A reimbursement adjustment can affect the latter without being a market-price change.
2. Check whether the dominant volume, mix or quantity component aligns with service activity and prescribing policy. Patient-level or case-mix evidence is needed before judging clinical appropriateness.
3. Use the Excel scenario controls to quantify hypothetical cost exposure at constant product mix and units per item. Treat the result as a scenario, not a forecast or a claim of achievable savings.

## Interpretation and quality

All 193 source, SQL and accounting checks passed. The detailed checks and source-control totals are included with the project.

Quantity is kept within the same presentation. Cross-chemical physical quantities are not interpreted as a common dose. Entries/exits mean presence in this extracted cohort. No clinical swaps, patient outcomes or realised savings have been estimated.

Source: [NHSBSA EPD with SNOMED](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code). NHSBSA Copyright 2021-2026. Open Government Licence 3.0.
