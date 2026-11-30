#!/usr/bin/env python3
"""Offline rebuild using the included, independently reconciled source extracts."""
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'))
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'scripts'))
from prescribing_budget.pipeline import run
from build_dashboard import build_dashboard
if __name__=='__main__':
    report=run(ROOT)
    build_dashboard(ROOT)
    print(f"Rebuilt {len(report['quality'])} passing checks. Open reports/dashboard.html.")
