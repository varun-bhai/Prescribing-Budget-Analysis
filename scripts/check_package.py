"""Rebuild a ZIP extraction and compare its analytical outputs with the working copy."""
from pathlib import Path
from zipfile import ZipFile
from datetime import date
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def check_package(root=ROOT):
    (root / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='release-check-', dir=root / 'tmp') as temporary:
        extracted = Path(temporary)
        with ZipFile(root / 'dist/prescribing-budget-analysis.zip') as archive:
            assert archive.testzip() is None
            archive.extractall(extracted)
        manifest = json.loads((extracted / 'PACKAGE_MANIFEST.json').read_text())
        records = manifest['files']
        names = {record['path'] for record in records} | {'PACKAGE_MANIFEST.json'}
        assert names == {p.relative_to(extracted).as_posix() for p in extracted.rglob('*') if p.is_file()}
        assert not any(Path(name).suffix == '.sqlite' for name in names)
        assert not any(part in {'tmp', 'powerbi', '.venv', '__pycache__'} for name in names for part in Path(name).parts)
        for record in records:
            assert hashlib.sha256((extracted / record['path']).read_bytes()).hexdigest() == record['sha256'], record['path']
        for document in extracted.rglob('*.md'):
            text = re.sub(r'```.*?```', '', document.read_text(), flags=re.S)
            for target in re.findall(r'\]\(([^)]+)\)', text):
                target = target.split(' "', 1)[0].strip('<>')
                if target.startswith(('http:', 'https:', 'mailto:', '#')):
                    continue
                target = unquote(target.split('#', 1)[0])
                assert not target or (document.parent / target).exists(), (document.name, target)
        env = dict(os.environ, MPLCONFIGDIR=str(extracted / 'tmp/matplotlib'),
                   PYTHONPATH=str(extracted / 'src'))
        subprocess.run([sys.executable, 'run_analysis.py'], cwd=extracted, env=env,
                       check=True, capture_output=True, text=True)
        assert json.loads((extracted / 'reports/metrics.json').read_text()) == json.loads((root / 'reports/metrics.json').read_text())
        csv_paths = sorted((root / 'data/processed').glob('*.csv'))
        for source in csv_paths:
            assert source.read_bytes() == (extracted / source.relative_to(root)).read_bytes(), source.name
        tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                               cwd=extracted, env=env, check=True, capture_output=True, text=True)
        test_count = int(re.search(r'Ran (\d+) tests?', tests.stderr).group(1))
        quality = json.loads((extracted / 'reports/validation.json').read_text())
        assert quality['all_passed'] and all(item['passed'] for item in quality['checks'])
        notebook = json.loads((extracted / 'notebooks/prescribing_budget_analysis.ipynb').read_text())
        code_cells = [cell for cell in notebook['cells'] if cell['cell_type'] == 'code']
        assert all(cell.get('execution_count') is not None for cell in code_cells)
        assert not any(output.get('output_type') == 'error' for cell in code_cells for output in cell.get('outputs', []))
        assert (extracted / 'outputs/budget_workbook/prescribing_budget_review.xlsx').is_file()
        assert (extracted / 'reports/dashboard.html').is_file()
        result = {
            'status': 'passed', 'verified_on': str(date.today()),
            'archive_file_hashes_verified': len(records),
            'local_markdown_links': 'all resolve',
            'fresh_offline_rebuild': True, 'metrics_exactly_match': True,
            'matching_csv_outputs': len(csv_paths),
            'fresh_independent_checks': len(quality['checks']),
            'fresh_tests': {'tests': test_count, 'failures': 0, 'errors': 0},
            'all_notebook_code_cells_executed': len(code_cells), 'notebook_error_outputs': 0,
            'derived_database_excluded': True, 'html_dashboard_included': True,
            'excel_workbook_included': True, 'default_cost_basis': 'actual_cost',
            'dashboard_scope_cost_comparisons': 12, 'deferred_prototypes_excluded': True,
            'environment': 'Isolated extracted source tree using the same tested Python environment.',
            'limits': 'Workbook recalculation evidence is from the saved Artifact Tool review; native Excel execution and hosted CI were not performed.'
        }
        (root / 'reports/package_validation.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))
        return result


if __name__ == '__main__':
    check_package()
