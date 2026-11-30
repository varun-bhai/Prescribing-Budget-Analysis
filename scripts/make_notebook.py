"""Create the annotated analysis notebook; execute_notebook.py saves executed outputs."""
from pathlib import Path
import nbformat as nbf
ROOT=Path(__file__).resolve().parents[1]
nb=nbf.v4.new_notebook()
nb.metadata.update({'authors':[{'name':'Vishal'}], 'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
cells=[]
def md(s): cells.append(nbf.v4.new_markdown_cell(s))
def code(s): cells.append(nbf.v4.new_code_cell(s))
md('''# Why did the prescribing budget change?
**Vishal**

I analyse five statin monotherapies in Greater Manchester, comparing September 2024–August 2025 with September 2025–August 2026. I separate changes in prescription-item volume, product mix, units per item and effective unit cost, then reconcile the explanation to NHSBSA source totals.

The decision is where to investigate a budget change. This is descriptive accounting analysis of a defined public-data cohort. Patient-level appropriateness and achievable savings require additional evidence.''')
md('## 1. Load the project and provenance\nThe included extracts support an offline rebuild. The online fetcher documents exact filters, queries, schemas, timestamps and independent source controls.')
code('''from pathlib import Path
import sys, json, sqlite3
import pandas as pd
from IPython.display import display, Image, Markdown

ROOT = Path.cwd()
if ROOT.name == 'notebooks': ROOT = ROOT.parent
assert (ROOT / 'config.json').exists(), 'Open this notebook from the project or notebooks folder.'
sys.path.insert(0, str(ROOT / 'src'))
from prescribing_budget.decomposition import decompose
config = json.loads((ROOT / 'config.json').read_text())
manifest = json.loads((ROOT / 'data/manifest.json').read_text())
print(config['project_title'])
print(f"{manifest['months']} months; {manifest['total_rows']:,} source rows")''')
code('''if not (ROOT / 'data/processed/prescribing_budget.sqlite').exists():
    from prescribing_budget.pipeline import run
    run(ROOT)
db = sqlite3.connect(ROOT / 'data/processed/prescribing_budget.sqlite')
def sql(query, params=()): return pd.read_sql_query(query, db, params=params)
sql("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') ORDER BY type,name")''')
md('## 2. Inspect grain, identifiers and source definitions\nThe raw grain includes quantity bands within a practice, month and presentation. I retain those records before aggregation. SNOMED IDs remain text and identify presentations where supplied; BNF is an explicit fallback. Code changes are not guessed from similar names.')
code('''sql("""SELECT source_month, practice_code, chemical, presentation_code, snomed_code,
quantity_per_item, items, total_quantity, nic, actual_cost
FROM prescribing_raw ORDER BY source_month,practice_code LIMIT 8""")''')
code('''sql("""SELECT COUNT(*) source_rows, COUNT(DISTINCT source_month) months,
COUNT(DISTINCT practice_code) practice_codes, COUNT(DISTINCT product_key) presentation_ids,
SUM(CASE WHEN snomed_code='' THEN 1 ELSE 0 END) bnf_fallback_rows
FROM prescribing_raw""")''')
md('''`ITEMS` counts appearances on prescription forms. `TOTAL_QUANTITY` equals per-item `QUANTITY × ITEMS`. Quantities may represent tablets, capsules or other presentation-specific units. NIC is a basic-cost measure; adjusted actual cost includes reimbursement adjustments and allowances. I report both and do not call cost differences market-price changes without qualification.''')
code('''sql("""SELECT MAX(ABS(total_quantity - quantity_per_item*items)) AS max_quantity_identity_error,
SUM(nic) AS total_nic_gbp, SUM(actual_cost) AS total_adjusted_cost_gbp
FROM prescribing_raw""")''')
md('## 3. Verify monthly source controls\nEach download was compared with an independent API aggregate query. Here I compare those published controls with the SQL monthly mart, rather than merely recounting the same dataframe.')
code('''controls = pd.read_csv(ROOT / 'data/processed/source_controls.csv')
monthly = sql('SELECT * FROM monthly_budget ORDER BY month')
audit = monthly.merge(controls, on='month', validate='one_to_one')
for key in ['items','nic','actual_cost']:
    audit[key+'_difference'] = audit[key] - audit['sum_'+key]
    assert audit[key+'_difference'].abs().max() < 0.03
audit[['month','items_difference','nic_difference','actual_cost_difference']]''')
md('## 4. Compare matching annual periods\nEqual twelve-month periods reduce simple seasonal imbalance. The analysis still reflects the selected medicines and published organisations, without adjustment for population, diagnosis or service changes.')
code('''a = config['analysis']
monthly['period'] = monthly.month.map(lambda m: 'Baseline' if a['baseline_start'] <= m <= a['baseline_end'] else 'Comparison')
annual = monthly.groupby('period', sort=False)[['items','nic','actual_cost']].sum()
annual''')
code("display(Image(filename=str(ROOT / 'reports/charts/01_monthly_actual_cost.png')))")
md('## 5. Build a comparable presentation cohort\nI aggregate items, quantities and costs by presentation within each period. Presentations observed in only one period receive separate entry/exit contributions. These are cohort events, not evidence of market launches or withdrawals.')
code('''pm = sql('SELECT * FROM product_month')
fields=['items','total_quantity','nic','actual_cost']
base = pm[pm.month.between(a['baseline_start'],a['baseline_end'])].groupby('product_key')[fields].sum().to_dict('index')
current = pm[pm.month.between(a['comparison_start'],a['comparison_end'])].groupby('product_key')[fields].sum().to_dict('index')
print('Observed in both periods:', len(base.keys() & current.keys()))
print('Newly observed:', len(current.keys() - base.keys()))
print('No longer observed:', len(base.keys() - current.keys()))''')
md('''## 6. Explain costs through four factors
For the valid common cohort:

**Cost = total items × Σ(item share × units per item × effective cost per unit).**

I switch the four factors in all 24 possible orders and average each factor's marginal contribution. This distributes interactions without choosing one arbitrary ordering. It is an accounting attribution, not a causal estimate. Quantities remain within presentations; different strengths or formulations are not treated as interchangeable.''')
code('''bridges = {basis: decompose(base,current,basis) for basis in ['nic','actual_cost']}
bridge_table = pd.DataFrame({k:v['components'] for k,v in bridges.items()})
bridge_table.index.name='Component'
bridge_table''')
code('''for basis, result in bridges.items():
    assert result['base_cost_complete'] and result['current_cost_complete']
    assert abs(sum(result['components'].values()) - result['delta']) < 0.01
    print(basis, 'observed change GBP:', round(result['delta'],2), 'residual:', result['reconciliation_error'])
display(Image(filename=str(ROOT / 'reports/charts/02_bridge_actual_cost.png')))''')
md('## 7. Investigate chemical and presentation contributions\nI use monetary contribution to identify records to inspect. A large contribution is not evidence of waste, clinical harm or a feasible substitution.')
code('''chemical = pd.read_csv(ROOT / 'data/processed/chemical_cost_changes.csv')
display(chemical)
display(Image(filename=str(ROOT / 'reports/charts/03_chemical_changes.png')))''')
code('''products = pd.read_csv(ROOT / 'data/processed/presentation_comparison.csv',dtype={'code':str,'bnf_code':str,'snomed_code':str})
products['adjusted_cost_change'] = products.current_actual_cost-products.base_actual_cost
products.sort_values('adjusted_cost_change',key=abs,ascending=False)[['name','chemical','base_items','current_items','adjusted_cost_change']].head(12)''')
md('## 8. Compare practices carefully\nThe table reports contributions within the extracted cohort. Practices differ in size and patient mix; this is not a league table of clinical quality. Newly appearing codes may reflect organisational changes rather than new service activity.')
code('''practices = pd.read_csv(ROOT / 'data/processed/practice_comparison.csv',dtype={'code':str})
practices['adjusted_cost_change'] = practices.current_actual_cost-practices.base_actual_cost
practices.sort_values('adjusted_cost_change',key=abs,ascending=False)[['code','name','base_items','current_items','adjusted_cost_change']].head(10)''')
md('## 9. A transparent cost scenario\nI hold product mix and units per prescription item constant, then change item volume and effective NIC per unit. The assumptions are hypothetical. This is not a forecast or a measured saving; the Excel workbook exposes equivalent editable inputs.')
code('''volume_assumption = 0.03
unit_cost_assumption = 0.10
current_nic = bridges['nic']['current_cost']
volume_adjusted = current_nic * (1+volume_assumption)
scenario_nic = volume_adjusted * (1+unit_cost_assumption)
pd.DataFrame({'Measure':['Current NIC','After item-volume assumption','After effective-unit-cost assumption','Scenario change'],
              'GBP':[current_nic,volume_adjusted,scenario_nic,scenario_nic-current_nic]})''')
md('## 10. Validation and recommendation\nThe full check log covers file integrity, source-control reconciliation, SQL aggregation, cohort definitions and exact accounting bridges. Algorithm tests separately exercise known cases, missing values, interactions and unit conversions.')
code('''validation = json.loads((ROOT / 'reports/validation.json').read_text())
assert validation['all_passed']
print(f"All {len(validation['checks'])} data and accounting checks passed.")
display(Markdown((ROOT / 'reports/executive_memo.md').read_text()))
db.close()''')
md('''## Sources and further reading
- [NHSBSA EPD with SNOMED](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code). NHSBSA Copyright 2021-2026. Open Government Licence 3.0.
- [OpenPrescribing unit-cost definitions](https://openprescribing.net/price-per-unit-faq/).
- [PMPRB drug-expenditure decomposition](https://www.pmprb-cepmb.gc.ca/view.asp?ccid=887&lang=en&wbdisable=true).
- [NY Fed practical decomposition note](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1163.pdf).

See `METHODOLOGY.md`, `DATA_SOURCES.md` and `references/RESEARCH_NOTES.md` for the source/code assessment, definitions and limitations.''')
nb.cells=cells
nbf.write(nb, ROOT/'notebooks/prescribing_budget_analysis.ipynb')
print(f'Created {len(cells)} notebook cells.')
