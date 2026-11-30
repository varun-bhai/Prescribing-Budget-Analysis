import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
for key,sub in {'MPLCONFIGDIR':'matplotlib','IPYTHONDIR':'ipython','JUPYTER_CONFIG_DIR':'jupyter',
                'JUPYTER_DATA_DIR':'jupyter-data','JUPYTER_RUNTIME_DIR':'jupyter-runtime'}.items():
    p=ROOT/'tmp'/sub;p.mkdir(parents=True,exist_ok=True);os.environ.setdefault(key,str(p))
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter
from jupyter_client import KernelManager
path=ROOT/'notebooks/prescribing_budget_analysis.ipynb'
nb=nbformat.read(path,as_version=4)
km=KernelManager(kernel_name='python3')
km.kernel_spec.argv=[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}']
NotebookClient(nb,km=km,timeout=240,resources={'metadata':{'path':str(ROOT)}}).execute(cleanup_kc=True)
nbformat.write(nb,path)
html,_=HTMLExporter().from_notebook_node(nb)
(ROOT/'reports/notebook.html').write_text(html)
print('Saved executed notebook and standalone HTML.')
