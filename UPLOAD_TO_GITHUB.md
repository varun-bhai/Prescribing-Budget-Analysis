# GitHub upload instructions

Create a repository such as `prescribing-budget-analysis`. Place the **contents of `github_upload/`** at its root, or extract `dist/prescribing-budget-analysis.zip` and use the extracted contents. Preserve the folders, `.gitignore` and `PACKAGE_MANIFEST.json`. Upload the source files themselves rather than only the ZIP.

The package contains the 24 monthly public source extracts, provenance manifest, analysis code, SQL, tests, executed notebook, interactive HTML report, charts, executive memo, Excel scenario workbook and documentation. The derived SQLite database is excluded and can be rebuilt offline with `python run_analysis.py`.

Use GitHub Desktop or Git for the upload. The ordinary GitHub HTML file view shows source; download `reports/dashboard.html` to use its interactive controls. No public hosting has been configured.

Keep the NHSBSA copyright and Open Government Licence attribution in `DATA_SOURCES.md`, `LICENSE` and the README. The portfolio presentation uses Vishal's name, and clearly distinguishes observed budget changes from hypothetical scenarios.

Do not upload the outer development folder: it contains local caches, temporary audits and deferred Power BI prototypes. After changing the analysis, regenerate and review the affected deliverables, then run `python scripts/package_project.py` to refresh the upload folder and ZIP.
