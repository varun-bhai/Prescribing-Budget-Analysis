**Research Review and Implementation Decisions**

**Vishal**

The research question is to explain a prescribing-budget change using a traceable accounting model. Sources were reviewed for definitions, methods and implementation lessons. A professional reporting system or a research paper is a reference, not evidence that its complete method is appropriate for this cohort.

**Drug-expenditure decomposition**

1. **PMPRB, *The Drivers of Prescription Drug Expenditures—A Methodological Report* (2013).** [Full report](https://www.pmprb-cepmb.gc.ca/view.asp?ccid=887&lang=en&wbdisable=true). The report distinguishes price, prescription volume, prescription size, drug mix and demographic effects, with discussion of entering/exiting products and interactions. This motivated separating units per item from item counts. Demographic effects are not estimated because the project has no corresponding patient-level variables. Its Laspeyres formulas were not represented as the project's own order-averaged algorithm.

2. **Lungu et al., *A Practical Methodology for Disaggregating the Drivers of Drug Costs Using Administrative Data* (2017).** [PubMed record](https://pubmed.ncbi.nlm.nih.gov/28186712/). The indexed abstract describes drug-cost decomposition into volume, price and mix with sub-effects. This supports the use of an explicit cost identity rather than interpreting an average-cost chart as an explanation. The full paper was not available through the research browser; no claim is made to have replicated its complete specification.

**Interaction attribution**

3. **Shorrocks, *Decomposition procedures for distributional analysis: a unified framework based on the Shapley value*, Journal of Economic Inequality 11, 99–126 (2013).** [Publisher record](https://doi.org/10.1007/s10888-011-9214-z). The paper provides the foundational reference for order-averaged attribution. Publisher bibliographic information was checked; full subscription content was not accessed.

4. **Audoly, McGee, Ocampo and Paz-Pardo, *A Practitioner’s Note on the Shapley-Owen-Shorrocks Decomposition*, New York Fed Staff Report 1163 (2025).** [Open report](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1163.pdf). This readable methodological note explains how order averaging addresses nonlinear interactions and yields additive contributions. The project applies that principle to four accounting factors by evaluating all 24 orders. It is not a regression or machine-learning model, and the allocated changes are not causal effects.

**Prescribing cost and product definitions**

5. **OpenPrescribing, Price Per Unit FAQs.** [Official documentation](https://openprescribing.net/price-per-unit-faq/). The documentation explains why NIC is used for its PPU comparison: adjusted actual cost can include allowances and expenses. It also explains limits to realizing apparently cheaper prescribing. This project therefore provides parallel NIC and adjusted-cost bridges and labels the latter's unit factor “effective cost per unit.” It does not translate peer differences into achievable savings.

6. **Croker et al., *New mechanism to identify cost savings in English NHS prescribing: minimising ‘price per unit’, a cross-sectional study*, BMJ Open 8:e019643 (2018).** [Paper](https://bmjopen.bmj.com/content/8/2/e019643). This is relevant background on a professional PPU tool. The paper record and associated official documentation were reviewed; the publisher's full text was access-restricted in the research browser. Its historical [price-per-dose repository](https://github.com/ebmdatalab/price-per-dose) is a historical reference, not a drop-in dependency for this project.

7. **Bennett Institute, *Changes to Price-Per-Unit Tool* (25 March 2025).** [Official methods and SQL](https://www.bennett.ox.ac.uk/blog/2025/03/changes-to-price-per-unit-tool/). The explanation and embedded SQL show that formulation matching requires ingredient, strength, route, release and bioavailability safeguards. This informed the decision to keep source presentation identities and avoid constructing a clinical substitution tool or recommending medicine switches.

**Repository review**

| Reference | Material reviewed | Decision |
| --- | --- | --- |
| [bennettoxford/openprescribing](https://github.com/bennettoxford/openprescribing) | Reporting architecture and [public prescribing-table SQL](https://github.com/bennettoxford/openprescribing/blob/main/openprescribing/bq_public_tables/prescribing.sql), including code mapping and cost fields; related PPU documentation | Adopt traceability, explicit cost definitions and presentation-aware analysis. The project's local SQLite pipeline does not reproduce the full Django/BigQuery application or infer its historical mappings. MIT licence applies to its code. |
| [nhsbsa-data-analytics/open-data-portal-api](https://github.com/nhsbsa-data-analytics/open-data-portal-api) | Python notebook/R examples of filtered data queries and combining months | Adapt the public API pattern to current named resources, actual source schemas, pagination and independent controls. The local downloader is written for this project. Apache-2.0 applies to the reference code. |
| [ebmdatalab/price-per-dose](https://github.com/ebmdatalab/price-per-dose) | Link from the historical PPU study and its relationship to the original research | Retain as a historical citation. Do not claim the old code is a current, tested dependency or reuse historical results as present-day savings. |

**Choices made for this implementation**

- **Two equal annual periods:** matching calendar months reduce an obvious unequal-season comparison, while leaving the analysis descriptive.
- **One ICB and five monotherapies:** a bounded public-data question with chemical and presentation drilldowns rather than an unexplained national total.
- **Source identity, not guessed crosswalks:** SNOMED is used where provided, with a BNF fallback and original identifiers retained. Observed entries/exits therefore remain auditable.
- **Four drivers:** prescription items, product mix, physical units per item and effective unit cost are kept distinct. This prevents a larger prescription quantity from being casually described as a medicine-price rise.
- **Explicit interaction allocation:** all 24 replacement orders are averaged, rather than leaving an unexplained residual or selecting a convenient ordering.
- **Observed entries/exits and invalid factors:** those costs remain visible outside the common-cohort attribution. No zero quantity is quietly converted into a price.
- **Reconciliation over unsupported inference:** independent source controls, SQL comparisons and accounting properties are essential. No causal model, patient-outcome estimate or realized-savings claim is introduced.
- **Scenario workbook:** hypothetical exposure at explicit factor assumptions supports budget discussion. It is not presented as a prediction.

The main methodological limitation is that a complete explanation of the recorded accounting change is not a complete explanation of the underlying behaviour. Service demand, patient mix, clinical guidance, source revisions and reimbursement rules may all matter. Those require additional evidence before acting on the descriptive findings.
