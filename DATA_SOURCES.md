**Data Sources, Provenance and Reuse**

**Vishal**

**Primary dataset**

[English Prescribing Dataset (EPD) with SNOMED Code](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code), published by the **NHS Business Services Authority (NHSBSA)**. The project extracts a filtered administrative cohort for Greater Manchester ICB and five statin monotherapies, September 2024–August 2026. The exact rules are versioned in `config.json`; extraction timestamps and source resource names are recorded in the saved files and manifest.

Citation: NHS Business Services Authority. *English Prescribing Dataset (EPD) with SNOMED Code*. NHSBSA Open Data Portal. Source retrieval dates: see `data/manifest.json`.

**NHSBSA Copyright 2021-2026.** Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). This project adapts the published data and is not endorsed by NHSBSA. The dataset publisher's copyright statement and attribution are retained in the project outputs.

**Acquisition and preserved evidence**

The public [CKAN API guidance](https://opendata.nhsbsa.net/pages/api) and [official Python/R examples](https://github.com/nhsbsa-data-analytics/open-data-portal-api) informed the acquisition design. The project's downloader was written for named monthly resources, source schema aliases, filtered pagination and nested API responses. It requests only the selected ICB and chemical/form cohort rather than national files.

| Saved artifact | Evidence retained |
| --- | --- |
| `data/source_package_metadata.json` | Publisher dataset/resource metadata returned for acquisition |
| `data/raw/epd_YYYY-MM.json.gz` | Canonical source records, source schema, canonical-to-source map, retrieval time, resource metadata, exact queries/URLs and source controls |
| `data/manifest.json` | Monthly file hashes, retrieval times, row counts, reconciliation results, source/cohort configuration and metadata/config hashes |
| `data/processed/source_controls.csv` | Source aggregate values used to reconcile the downloaded cohort |
| `reports/validation.json` | Checks run against the source snapshot, analytical model and cost bridges |

Monthly row counts and sums of `ITEMS`, `TOTAL_QUANTITY`, `NIC` and `ACTUAL_COST` come from a separate server aggregate query. They are compared with the values in downloaded pages. The saved extracts are consequently filtered, canonicalized snapshots with explicit provenance, not untouched copies of complete national files.

The analysis can run offline against these snapshots. Live acquisition requires network access. `scripts/fetch_data.py` reuses cached months by default; `--refresh` retrieves them again. A later source revision can change the extract or result, so retain snapshot manifests when comparing versions.

**Schema and interpretation sources**

- [August 2026 dictionary](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code/resource/30b74257-9912-4b54-8990-8eec2a4b7f14): source field meanings and units.
- [NHSBSA dataset caveats](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code): changing product codes, exclusions and financial methodology.
- [OpenPrescribing prescribing-data FAQ](https://openprescribing.net/faq/): items versus quantities and the absence of patient-level information.
- [OpenPrescribing price-per-unit FAQ](https://openprescribing.net/price-per-unit-faq/): NIC versus adjusted-cost comparison and limits of apparent price opportunities.

Historical resources can use earlier column names. The downloader probes the actual schema, maps recognized aliases and normalizes the month. The original field mapping remains in the extract. Source medicine codes, chemical labels and presentation labels are preserved. The analytical identity uses supplied SNOMED where available, otherwise source BNF; no inferred historical medicine mapping is introduced.

**Data boundaries**

The extract contains public institutional practice/organisation identifiers and names. Address fields are not requested, and the project does not contain patient-level records. All published practice types satisfying the filters are retained. The cohort excludes other prescribing and is not a full healthcare budget.

`ACTUAL_COST` is the publisher's adjusted measure, not a transaction-level retail price. Physical quantities have presentation-specific units. The data do not establish clinical appropriateness, patient outcomes, medicine substitutability, manufacturer production or achievable cost savings. See [METHODOLOGY.md](METHODOLOGY.md) for the accounting definitions and comparison limits.

**Reference code and research**

[OpenPrescribing](https://github.com/bennettoxford/openprescribing) and NHSBSA's API examples were reviewed to understand source handling and analytical practice. The local pipeline and order-averaged cost bridge are project implementations; the full applications and clinical swap logic were not copied. Their separate licences govern any reuse of their code. The particular ideas adopted, approaches excluded and research references are recorded in [RESEARCH_NOTES.md](references/RESEARCH_NOTES.md).
