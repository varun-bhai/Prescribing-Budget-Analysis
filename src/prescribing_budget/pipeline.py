"""Rebuild local SQLite marts, accounting bridges, quality evidence and reports."""
from __future__ import annotations
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import pandas as pd
import numpy as np
from .decomposition import decompose

FACTORS = ['volume', 'mix', 'quantity', 'unit_cost', 'entered', 'exited', 'unallocated']
LABELS = ['Prescription-item volume', 'Presentation mix', 'Units per prescription item',
          'Effective cost per unit', 'Newly observed presentations',
          'No longer observed presentations', 'Undefined factors / adjustments']


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def money(x):
    return f'£{x:,.0f}' if x >= 0 else f'−£{abs(x):,.0f}'


def validate_period_configuration(cfg, *, source_months=None, observed_months=None):
    """Require adjacent annual periods that exactly cover the extraction cohort.

    Month counts alone do not establish comparable periods: two 12-month ranges
    can overlap, have a gap between them, or omit months in the downloaded data.
    Validate the declared ranges before reading source files, then validate the
    actual monthly coverage before performing comparisons. Return the expected
    month lists so callers/tests can inspect the contract without source data.
    """
    if not isinstance(cfg, dict) or not isinstance(cfg.get('analysis'), dict) or not isinstance(cfg.get('cohort'), dict):
        raise ValueError('Configuration requires analysis and cohort objects.')

    def month_index(value, label):
        if not isinstance(value, str) or re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', value) is None:
            raise ValueError(f'{label} must use canonical YYYY-MM format.')
        year, month = map(int, value.split('-'))
        if year == 0:
            raise ValueError(f'{label} must have a valid calendar year.')
        return year * 12 + month - 1

    def months(start, end, label):
        first, last = month_index(start, f'{label} start'), month_index(end, f'{label} end')
        if first > last:
            raise ValueError(f'{label} start must not be after its end.')
        return [f'{i // 12:04d}-{i % 12 + 1:02d}' for i in range(first, last + 1)]

    a, c = cfg['analysis'], cfg['cohort']
    baseline = months(a.get('baseline_start'), a.get('baseline_end'), 'Baseline')
    comparison = months(a.get('comparison_start'), a.get('comparison_end'), 'Comparison')
    extraction = months(c.get('start_month'), c.get('end_month'), 'Extraction')
    if len(baseline) != 12 or len(comparison) != 12:
        raise ValueError('Baseline and comparison must each span exactly 12 consecutive months.')
    if set(baseline) & set(comparison):
        raise ValueError('Baseline and comparison periods must be disjoint; overlapping months are not allowed.')
    if month_index(comparison[0], 'Comparison start') != month_index(baseline[-1], 'Baseline end') + 1:
        raise ValueError('Comparison must immediately follow baseline without a gap or reversed order.')
    if len(extraction) != 24 or baseline + comparison != extraction:
        raise ValueError('The two annual periods must exactly cover the configured 24-month extraction cohort.')

    for label, actual in [('Source manifest', source_months), ('Observed data', observed_months)]:
        if actual is None:
            continue
        actual = list(actual)
        for value in actual:
            month_index(value, f'{label} month')
        if len(actual) != len(set(actual)):
            raise ValueError(f'{label} contains duplicate monthly entries.')
        if set(actual) != set(extraction):
            missing = sorted(set(extraction) - set(actual))
            extra = sorted(set(actual) - set(extraction))
            raise ValueError(f'{label} must cover every extraction month exactly once. Missing: {missing}; extra: {extra}.')
    return {'baseline': baseline, 'comparison': comparison, 'extraction': extraction}


def run(root: Path):
    cfg = json.loads((root / 'config.json').read_text())
    manifest = json.loads((root / 'data/manifest.json').read_text())
    validate_period_configuration(cfg, source_months=[entry['month'] for entry in manifest['files']])
    out = root / 'data/processed'
    out.mkdir(parents=True, exist_ok=True)
    reports = root / 'reports'
    reports.mkdir(exist_ok=True)
    checks, source_controls, records = [], [], []

    def check(name, passed, detail):
        checks.append({'check': name, 'passed': bool(passed), 'detail': str(detail)})

    check('Configured cohort matches source manifest',manifest.get('cohort') == cfg['cohort'],
          'Change the cohort only with a newly fetched source manifest')
    if not checks[-1]['passed']:
        raise ValueError('Configuration and downloaded cohort differ; fetch the configured cohort first.')

    aliases = {'Rosuvastatin calcium': 'Rosuvastatin', 'Pravastatin sodium': 'Pravastatin',
               'Fluvastatin sodium': 'Fluvastatin'}
    for entry in sorted(manifest['files'], key=lambda e: e['month']):
        p = root / entry['path']
        check(f"Source hash {entry['month']}", hashlib.sha256(p.read_bytes()).hexdigest() == entry['sha256'], p.name)
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            raw = json.load(f)
        source_controls.append({'month': entry['month'], **raw['source_controls']})
        for r in raw['records']:
            snomed = str(r.get('SNOMED_CODE') or '').strip()
            code = str(r['BNF_PRESENTATION_CODE'])
            chem = r['BNF_CHEMICAL_SUBSTANCE']
            vals = [float(r[k]) for k in ('QUANTITY','ITEMS','TOTAL_QUANTITY','NIC','ACTUAL_COST')]
            if not all(math.isfinite(v) for v in vals):
                raise ValueError(f'Nonfinite source number in {p.name}')
            records.append((entry['month'], str(r['PRACTICE_CODE']), r['PRACTICE_NAME'],
                r['ICB_CODE'], r['ICB_NAME'], aliases.get(chem, chem), chem,
                str(r['BNF_CHEMICAL_SUBSTANCE_CODE']), 'SNOMED:' + snomed if snomed else 'BNF:' + code,
                code, r['BNF_PRESENTATION_NAME'], snomed, *vals, str(r.get('UNIDENTIFIED') or '')))
    columns = ['source_month','practice_code','practice_name','icb_code','icb_name','chemical',
        'chemical_source_name','chemical_code','product_key','presentation_code','presentation_name',
        'snomed_code','quantity_per_item','items','total_quantity','nic','actual_cost','unidentified']
    df = pd.DataFrame.from_records(records, columns=columns)
    del records
    db = sqlite3.connect(out / 'prescribing_budget.sqlite')
    db.executescript((root / 'sql/01_schema.sql').read_text())
    df.to_sql('prescribing_raw', db, if_exists='append', index=False, chunksize=5000)
    db.executescript((root / 'sql/02_marts.sql').read_text())
    db.commit()
    read = lambda sql, params=(): pd.read_sql_query(sql, db, params=params)
    pm = read('SELECT * FROM product_month ORDER BY month,product_key')
    monthly = read('SELECT * FROM monthly_budget ORDER BY month')
    a = cfg['analysis']
    validate_period_configuration(cfg, observed_months=monthly.month.tolist())
    validate_period_configuration(cfg, observed_months=pm.month.unique().tolist())
    check('Two complete comparable annual periods', True,
          f"Adjacent, disjoint 12-month periods exactly cover the 24-month extract: {a['baseline_start']}–{a['baseline_end']} vs {a['comparison_start']}–{a['comparison_end']}")
    check('ICB filter', df.icb_code.eq(cfg['cohort']['icb_code']).all(), cfg['cohort']['icb_code'])
    check('Five normalized statin monotherapies', df.chemical.nunique() == 5, ', '.join(sorted(df.chemical.unique())))
    check('Oral solid presentation filter', df.presentation_name.str.contains('tablet|capsule',case=False,regex=True).all(), 'Source names contain tablet or capsule')
    check('Per-item quantity identity', np.allclose(df.quantity_per_item*df['items'],df.total_quantity,atol=1e-6,rtol=1e-10), 'TOTAL_QUANTITY = QUANTITY × ITEMS')
    check('Source fields complete', not df[['practice_code','product_key','items','total_quantity','nic','actual_cost']].isna().any().any(), 'No required analytical values missing')
    check('Positive items and quantities', df['items'].gt(0).all() and df.total_quantity.gt(0).all(), 'Nonpositive factors are separately handled by the decomposition module')
    # Source controls come from an independent API aggregate query, not the downloaded page sums.
    for ctl in source_controls:
        g = df[df.source_month.eq(ctl['month'])]
        check(f"API row reconciliation {ctl['month']}",len(g)==int(ctl['n_rows']),f"{len(g):,} rows")
        for key in ['items','total_quantity','nic','actual_cost']:
            diff = float(g[key].sum())-float(ctl['sum_'+key])
            check(f"API {key} reconciliation {ctl['month']}",abs(diff)<0.03,f'difference {diff:.8f}')
    for k in ['items','nic','actual_cost']:
        check(f'SQL monthly rollup {k}',math.isclose(monthly[k].sum(),df[k].sum(),rel_tol=1e-10,abs_tol=.01),'SQL mart vs raw extract')
    chemical_key_counts = df.groupby('product_key').chemical.nunique()
    check('Product keys identify one chemical',chemical_key_counts.le(1).all(),f'{df.product_key.nunique()} presentation identities')
    exact_dupes = int(df.duplicated().sum())
    check('No identical analytical source rows',exact_dupes == 0, f'{exact_dupes} duplicate rows; no rows silently removed')
    # Keep labels traceable to the last published observation. No guessed historical code crosswalk.
    latest = df.sort_values('source_month',kind='stable').drop_duplicates('product_key',keep='last')
    names = latest.set_index('product_key')[['presentation_name','presentation_code','snomed_code','chemical']].to_dict('index')
    practices_names = df.sort_values('source_month',kind='stable').drop_duplicates('practice_code',keep='last').set_index('practice_code').practice_name.to_dict()
    measures = ['items','total_quantity','nic','actual_cost']

    def maps(sub, mask):
        return sub[mask].groupby('product_key')[measures].sum().to_dict('index')

    scopes, bridge_rows, contribution_rows = [], [], []
    for chem in [None] + sorted(pm.chemical.unique()):
        sub = pm if chem is None else pm[pm.chemical.eq(chem)]
        base = maps(sub,sub.month.between(a['baseline_start'],a['baseline_end']))
        current = maps(sub,sub.month.between(a['comparison_start'],a['comparison_end']))
        sid = 'all' if chem is None else chem.lower().replace(' ','_')
        summary = {}
        for basis in ['nic','actual_cost']:
            result = decompose(base,current,basis)
            summary[basis] = result
            check(f'Bridge reconciliation {sid} {basis}',abs(result['reconciliation_error'])<.01,
                  f"bridge residual {result['reconciliation_error']:.10f} GBP")
            check(f'Complete cost totals {sid} {basis}',result['base_cost_complete'] and result['current_cost_complete'],result['totals_scope'])
            for key, label in zip(FACTORS,LABELS):
                bridge_rows.append({'scope':sid,'cost_basis':basis,'component':key,'label':label,'contribution':result['components'][key]})
            for row in result['product_contributions']:
                contribution_rows.append({'scope':sid,'cost_basis':basis,'product_key':row['code'],
                    'name':names[row['code']]['presentation_name'],'cohort':row['cohort'],
                    'base_cost':row['base_cost'],'current_cost':row['current_cost'],
                    'observed_cost_delta':row['observed_cost_delta'],**row['components']})
        product_rows=[]
        for code in sorted(base.keys() | current.keys()):
            info=names[code]
            row={'code':code,'name':info['presentation_name'],'chemical':info['chemical'],
                 'bnf_code':info['presentation_code'],'snomed_code':info['snomed_code']}
            for period, values in [('base',base),('current',current)]:
                for field in measures:
                    row[period+'_'+field]=float(values.get(code,{}).get(field,0))
            product_rows.append(row)
        cond='' if chem is None else ' WHERE chemical=?'
        pr = read('SELECT * FROM practice_month'+cond,() if chem is None else (chem,))
        pb=pr[pr.month.between(a['baseline_start'],a['baseline_end'])].groupby('practice_code')[measures].sum()
        pc=pr[pr.month.between(a['comparison_start'],a['comparison_end'])].groupby('practice_code')[measures].sum()
        prrows=[]
        for code in sorted(set(pb.index)|set(pc.index)):
            row={'code':code,'name':practices_names[code]}
            for label,frame in [('base',pb),('current',pc)]:
                for field in measures:
                    row[label+'_'+field]=float(frame.loc[code,field]) if code in frame.index else 0.
            prrows.append(row)
        for field in ['nic','actual_cost']:
            check(f'Practice contribution reconciliation {sid} {field}',abs(sum(r['current_'+field]-r['base_'+field] for r in prrows)-summary[field]['delta'])<.02,'Practice costs sum to scope delta')
        mon=sub.groupby('month')[['items','nic','actual_cost']].sum().reset_index()
        scopes.append({'id':sid,'label':'All five statins' if chem is None else chem,'summary':summary,
                       'monthly':mon.to_dict('records'),'products':product_rows,'practices':prrows})
    params={'base_start':a['baseline_start'],'base_end':a['baseline_end'],'current_end':a['comparison_end']}
    read((root/'sql/03_business_queries.sql').read_text(),params).to_csv(out/'chemical_cost_changes.csv',index=False)
    monthly.to_csv(out/'monthly_budget.csv',index=False)
    pm.to_csv(out/'presentation_month.csv',index=False)
    pd.DataFrame(source_controls).to_csv(out/'source_controls.csv',index=False)
    pd.DataFrame(bridge_rows).to_csv(out/'cost_bridge.csv',index=False)
    pd.DataFrame(contribution_rows).to_csv(out/'presentation_contributions.csv',index=False)
    pd.DataFrame(scopes[0]['products']).to_csv(out/'presentation_comparison.csv',index=False)
    pd.DataFrame(scopes[0]['practices']).to_csv(out/'practice_comparison.csv',index=False)
    latest[['product_key','presentation_code','snomed_code','presentation_name','chemical']].to_csv(out/'product_dictionary.csv',index=False)
    scope_counts={'source_rows':len(df),'months':monthly.month.nunique(),'practices':df.practice_code.nunique(),
        'presentations':df.product_key.nunique(),'snomed_fallback_rows':int(df.snomed_code.eq('').sum()),
        'identical_rows':exact_dupes,'bnf_codes':df.presentation_code.nunique()}
    report={'meta':{'title':cfg['project_title'],'author':cfg['author'],'icb':cfg['cohort']['icb_name'],
        'base_period':a['baseline_start']+' to '+a['baseline_end'],
        'current_period':a['comparison_start']+' to '+a['comparison_end'],
        'extracted_at':max(f['retrieved_at'] for f in manifest['files']),
        'source_url':cfg['source']['dataset_url'],'counts':scope_counts},'scopes':scopes,'quality':checks,
        'notes':['Accounting attribution is descriptive and is not a causal estimate.',
          'NIC is a basic-cost measure; adjusted actual cost includes reimbursement adjustments and allowances.',
          'Practice comparisons are unadjusted for patient mix and do not measure prescribing quality.',
          'A newly/no-longer observed presentation is an extract-cohort event, not a market launch/withdrawal.',
          'Presentation identity uses source SNOMED where present, otherwise source BNF; no inferred code remapping.',
          'NHSBSA Copyright 2021-2026. Source: NHSBSA EPD with SNOMED, Open Government Licence 3.0.']}
    write_json(reports/'report_data.json',report)
    write_json(reports/'validation.json',{'all_passed':all(c['passed'] for c in checks),'checks':checks,'counts':scope_counts})
    write_json(reports/'metrics.json',{'counts':scope_counts,'meta':report['meta'],'bridges':scopes[0]['summary']})
    # Inputs for the authoring workbook, with computations remaining formulas in Excel.
    write_json(out/'workbook_inputs.json',{'meta':report['meta'],'monthly':scopes[0]['monthly'],
        'products':scopes[0]['products'],'bridges':scopes[0]['summary'],'checks':checks})
    db.close()
    if not all(c['passed'] for c in checks):
        failed=[c['check'] for c in checks if not c['passed']]
        raise RuntimeError(f'Quality checks failed: {failed}. Results require investigation.')
    make_charts(root, report)
    write_findings(root,report)
    return report


def make_charts(root, report):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,
                         'axes.titlesize':15,'axes.labelsize':11,'figure.facecolor':'#FAFAF7','axes.facecolor':'#FAFAF7'})
    out=root/'reports/charts';out.mkdir(exist_ok=True)
    allscope=report['scopes'][0]
    for basis in ['nic','actual_cost']:
        fig,ax=plt.subplots(figsize=(11,4.8))
        m=pd.DataFrame(allscope['monthly'])
        ax.plot(pd.to_datetime(m.month),m[basis]/1e6,color='#174C58',linewidth=2.5,marker='o',markersize=4)
        ax.set(title=f"Monthly {'NIC' if basis=='nic' else 'adjusted actual cost'}",ylabel='GBP millions')
        ax.grid(axis='y',alpha=.2);fig.autofmt_xdate();fig.tight_layout()
        fig.savefig(out/f'01_monthly_{basis}.png',dpi=160);plt.close(fig)
        bridge=allscope['summary'][basis]
        vals=[bridge['components'][f] for f in FACTORS]
        fig,ax=plt.subplots(figsize=(11,5))
        ax.barh(LABELS[::-1],[v/1000 for v in vals[::-1]],color=['#AD6436' if v>0 else '#187970' for v in vals[::-1]])
        ax.axvline(0,color='#263649',linewidth=.8)
        ax.set(title=f"Annual cost change attribution ({'NIC' if basis=='nic' else 'adjusted actual cost'})",xlabel='Contribution to change, GBP thousands')
        ax.grid(axis='x',alpha=.15);fig.tight_layout();fig.savefig(out/f'02_bridge_{basis}.png',dpi=160);plt.close(fig)
    rows=[{'chemical':s['label'],'delta':s['summary']['actual_cost']['delta']} for s in report['scopes'][1:]]
    fig,ax=plt.subplots(figsize=(10,4));rows=sorted(rows,key=lambda x:x['delta'])
    ax.barh([r['chemical'] for r in rows],[r['delta']/1000 for r in rows],color='#174C58')
    ax.set(title='Contribution by chemical',xlabel='Adjusted actual cost change, GBP thousands');ax.axvline(0,color='#333',lw=.8)
    fig.tight_layout();fig.savefig(out/'03_chemical_changes.png',dpi=160);plt.close(fig)


def write_findings(root,report):
    s=report['scopes'][0];b=s['summary']['actual_cost'];n=s['summary']['nic'];c=report['meta']['counts']
    drivers=sorted(zip(FACTORS,LABELS),key=lambda kv:abs(b['components'][kv[0]]),reverse=True)
    top=sorted(s['products'],key=lambda r:abs(r['current_actual_cost']-r['base_actual_cost']),reverse=True)[:8]
    pct=b['delta']/b['base_cost']*100 if b['base_cost'] else 0
    lines=['# Prescribing budget review','',f"**Vishal** | {report['meta']['icb']}",'',
        f"Comparison: {report['meta']['base_period']} versus {report['meta']['current_period']}.",'',
        f"Adjusted actual cost changed from **{money(b['base_cost'])}** to **{money(b['current_cost'])}**, a change of **{money(b['delta'])} ({pct:+.1f}%)**. Basic NIC changed by {money(n['delta'])}.",'',
        f"The extract contains {c['source_rows']:,} source rows, {c['practices']:,} practice/organisation codes and {c['presentations']:,} presentation identities across {c['months']} months. This is a defined ICB/statin cohort, not all prescribing or all NHS costs.",'',
        '## What accounts for the change','', '| Component | Adjusted actual cost contribution |','|---|---:|']
    lines += [f"| {label} | {money(b['components'][key])} |" for key,label in zip(FACTORS,LABELS)]
    lines += ['',f"The largest absolute component is **{drivers[0][1].lower()}**, at **{money(b['components'][drivers[0][0]])}**. The order-averaged bridge allocates interactions across all 24 orders and reconciles exactly to the observed change, subject to floating-point tolerance.",'',
        '## Presentations to investigate','', '| Presentation | Adjusted actual cost change |','|---|---:|']
    lines += [f"| {r['name']} | {money(r['current_actual_cost']-r['base_actual_cost'])} |" for r in top]
    lines += ['', '## Recommended follow-up','',
        '1. Review the leading presentation contributions in the source-linked dictionary and compare NIC and adjusted-cost bridges. A reimbursement adjustment can affect the latter without being a market-price change.',
        '2. Check whether the dominant volume, mix or quantity component aligns with service activity and prescribing policy. Patient-level or case-mix evidence is needed before judging clinical appropriateness.',
        '3. Use the Excel scenario controls to quantify hypothetical cost exposure at constant product mix and units per item. Treat the result as a scenario, not a forecast or a claim of achievable savings.','',
        '## Interpretation and quality','',f"All {len(report['quality'])} source, SQL and accounting checks passed. The detailed checks and source-control totals are included with the project.",'',
        'Quantity is kept within the same presentation. Cross-chemical physical quantities are not interpreted as a common dose. Entries/exits mean presence in this extracted cohort. No clinical swaps, patient outcomes or realised savings have been estimated.','',
        'Source: [NHSBSA EPD with SNOMED]('+report['meta']['source_url']+'). NHSBSA Copyright 2021-2026. Open Government Licence 3.0.']
    (root/'reports/executive_memo.md').write_text('\n'.join(lines)+'\n')
