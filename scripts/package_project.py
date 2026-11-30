"""Create matching GitHub upload files and ZIP; rebuild the derived database locally."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKIP = {'.venv', 'node_modules', '__pycache__', '.ipynb_checkpoints', 'tmp',
        'dist', '.git', '.pbi', 'powerbi', 'github_upload'}


def package_project(root=ROOT):
    target = root / 'dist/prescribing-budget-analysis.zip'
    target.parent.mkdir(exist_ok=True)
    (root / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='package-', dir=root / 'tmp') as temporary:
        stage = Path(temporary) / 'upload'
        stage.mkdir()
        records = []
        for source in sorted(root.rglob('*')):
            rel = source.relative_to(root)
            if not source.is_file() or source.is_symlink() or any(x in SKIP for x in rel.parts):
                continue
            if source.name == '.env' or (source.name.startswith('.env.') and source.name != '.env.example'):
                continue
            if source.name in {'.DS_Store', 'PACKAGE_MANIFEST.json'} or source.suffix in {'.sqlite', '.pyc', '.pbip', '.pbix', '.pbit', '.abf'} or source.name.endswith('.inspect.ndjson'):
                continue
            content = source.read_bytes()
            if len(content) >= 25_000_000:
                raise ValueError(f'File exceeds the chosen GitHub web-upload size limit: {rel}')
            destination = stage / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
            records.append({'path': rel.as_posix(), 'bytes': len(content),
                            'sha256': hashlib.sha256(content).hexdigest()})
        (stage / 'PACKAGE_MANIFEST.json').write_text(json.dumps({
            'project': 'Prescribing Budget Analysis: Greater Manchester Statins',
            'file_count': len(records), 'files': records,
            'rebuild_command': 'python run_analysis.py',
            'derived_database_excluded': True,
        }, indent=2) + '\n')
        upload = root / 'github_upload'
        if upload.exists():
            backup = root / 'tmp/previous_github_upload'
            if backup.exists():
                shutil.rmtree(backup)
            upload.replace(backup)
        shutil.copytree(stage, upload)
    with ZipFile(target, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
        for source in sorted(upload.rglob('*')):
            if source.is_file():
                archive.write(source, source.relative_to(upload).as_posix())
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        print(f'{target.name}: {len(archive.namelist())} files, {target.stat().st_size:,} bytes')


if __name__ == '__main__':
    package_project()
