#!/usr/bin/env python3
"""Fetch a bounded, auditable NHSBSA cohort; Python standard library only.

The NHSBSA CKAN facade accepts a named BigQuery resource, not the PostgreSQL
UUID convention used by generic CKAN examples. It also wraps records twice.
Each monthly extract is checked against independently queried server controls.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def months_between(start, end):
    y, m = map(int, start.split("-"))
    while f"{y:04d}-{m:02d}" <= end:
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def literal(value):
    return "'" + value.replace("'", "''") + "'"


def cohort_where(config, field_map=None):
    c = config["cohort"]
    field_map = field_map or {}
    chemical = field_map.get("BNF_CHEMICAL_SUBSTANCE", "BNF_CHEMICAL_SUBSTANCE")
    presentation = field_map.get("BNF_PRESENTATION_NAME", "BNF_PRESENTATION_NAME")
    names = ", ".join(literal(n.lower()) for n in c["chemical_names"])
    forms = " OR ".join(
        f"LOWER({presentation}) LIKE {literal('%' + p.lower() + '%')}"
        for p in c["presentation_name_contains_any"]
    )
    return (
        f"ICB_CODE = {literal(c['icb_code'])} AND "
        f"LOWER({chemical}) IN ({names}) AND ({forms})"
    )


def request_json(url, settings):
    for attempt in range(settings["max_attempts"]):
        try:
            request = Request(url, headers={"User-Agent": "PrescribingBudgetAnalysis/1.0 public-data research"})
            with urlopen(request, timeout=settings["timeout_seconds"]) as response:
                body = response.read()
            parsed = json.loads(body)
            if parsed.get("success") not in (True, "true"):
                raise RuntimeError(f"API reported failure: {str(parsed)[:700]}")
            return parsed
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            if exc.code not in (429, 500, 502, 503, 504) or attempt + 1 == settings["max_attempts"]:
                raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError, ConnectionError):
            if attempt + 1 == settings["max_attempts"]:
                raise
        time.sleep(min(2 ** (attempt + 1), 10))
    raise RuntimeError("Request attempts exhausted")


def sql_records(base, resource_name, sql, settings):
    url = base + "datastore_search_sql?" + urlencode({"resource_id": resource_name, "sql": sql})
    result = request_json(url, settings)
    payload = result
    while isinstance(payload, dict) and "records" not in payload:
        if payload.get("success") not in (None, True, "true"):
            raise RuntimeError(f"Nested API failure: {str(payload)[:700]}")
        payload = payload.get("result")
    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
        raise RuntimeError(f"Unexpected API response: {str(result)[:700]}")
    return payload["records"], url


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cohort_signature(config):
    return hashlib.sha256(json.dumps(config["cohort"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_extract(path, extract):
    temporary = path.with_suffix(".tmp.gz")
    with gzip.open(temporary, "wt", encoding="utf-8") as f:
        json.dump(extract, f, ensure_ascii=False, separators=(",", ":"))
    temporary.replace(path)


def reconcile(records, controls):
    checks = {"row_count": len(records) == int(controls["n_rows"])}
    computed = {}
    for field in ("ITEMS", "TOTAL_QUANTITY", "NIC", "ACTUAL_COST"):
        value = sum((Decimal(str(r[field])) for r in records), Decimal(0))
        control = Decimal(str(controls["sum_" + field.lower()]))
        tolerance = Decimal("0.02") if field in ("NIC", "ACTUAL_COST") else Decimal("0.000001")
        checks[field] = abs(value - control) <= tolerance
        computed[field] = str(value)
    if not all(checks.values()):
        raise RuntimeError(f"Source reconciliation failed: {checks}; local={computed}; source={controls}")
    return {"checks": checks, "computed_totals": computed}


def fetch_month(month, resource, config, refresh):
    raw_path = ROOT / "data" / "raw" / f"epd_{month}.json.gz"
    if raw_path.exists() and not refresh:
        with gzip.open(raw_path, "rt", encoding="utf-8") as f:
            extract = json.load(f)
        expected_where = cohort_where(config, extract.get("canonical_to_source_field_map"))
        if extract.get("cohort_where_sql") != expected_where:
            raise RuntimeError(f"Cached cohort query differs for {month}; use --refresh after reviewing config")
        signature = cohort_signature(config)
        if extract.get("cohort_sha256") not in (None, signature):
            raise RuntimeError(f"Cached cohort signature differs for {month}; use --refresh after reviewing config")
        if extract["source_resource"]["name"] != resource["name"] or extract["source_resource"]["id"] != resource["id"]:
            raise RuntimeError(f"Cached resource identity differs for {month}; use --refresh")
        if any(str(r["YEAR_MONTH"]) != month for r in extract["records"]):
            raise RuntimeError(f"Cached extract includes unexpected month for {month}")
        # One-time provenance upgrade for this initial acquisition: the exact
        # saved SQL has already been checked against the current cohort above.
        if "cohort_sha256" not in extract:
            extract["cohort_sha256"] = signature
            extract["cohort"] = config["cohort"]
            write_extract(raw_path, extract)
        reconciliation = reconcile(extract["records"], extract["source_controls"])
        return {"month": month, "path": str(raw_path.relative_to(ROOT)), "sha256": sha256(raw_path),
                "resource_id": resource["id"], "resource_name": resource["name"],
                "rows": len(extract["records"]), "source_controls": extract["source_controls"],
                "reconciliation": reconciliation, "retrieved_at": extract["retrieved_at"]}
    base = config["source"]["api_base"]
    settings = config["acquisition"]
    name = resource["name"]
    # Historical SNOMED backfills retain an earlier naming convention. Probe
    # actual fields rather than inferring a schema from the publication date.
    schema_rows, schema_url = sql_records(base, name, f"SELECT * FROM `{name}` LIMIT 1", settings)
    if not schema_rows:
        raise RuntimeError(f"Source resource is empty: {name}")
    source_fields = schema_rows[0]
    legacy = {
        "BNF_CHEMICAL_SUBSTANCE_CODE": "BNF_CHEMICAL_SUBSTANCE",
        "BNF_CHEMICAL_SUBSTANCE": "CHEMICAL_SUBSTANCE_BNF_DESCR",
        "BNF_PRESENTATION_CODE": "BNF_CODE",
        "BNF_PRESENTATION_NAME": "BNF_DESCRIPTION",
        "ADQ_USAGE": "ADQUSAGE",
    }
    old_schema = "BNF_PRESENTATION_NAME" not in source_fields
    field_map = {f: legacy.get(f, f) if old_schema else f for f in config["raw_fields"]}
    absent = [source for source in field_map.values() if source not in source_fields]
    if absent:
        raise RuntimeError(f"Unrecognized source schema for {month}; missing {absent}")
    where = cohort_where(config, field_map)
    controls_sql = (
        "SELECT COUNT(*) AS n_rows, SUM(CAST(ITEMS AS FLOAT64)) AS sum_items, "
        "SUM(CAST(TOTAL_QUANTITY AS FLOAT64)) AS sum_total_quantity, "
        "SUM(CAST(NIC AS FLOAT64)) AS sum_nic, "
        f"SUM(CAST(ACTUAL_COST AS FLOAT64)) AS sum_actual_cost FROM `{name}` WHERE {where}"
    )
    control_rows, controls_url = sql_records(base, name, controls_sql, settings)
    controls = control_rows[0]
    if int(controls["n_rows"]) == 0:
        raise RuntimeError(f"No source rows for {month}: investigate cohort/source changes")
    fields = ", ".join(f"{source} AS {canonical}" for canonical, source in field_map.items())
    order = ", ".join(field_map[f] for f in ("PRACTICE_CODE", "BNF_PRESENTATION_CODE", "SNOMED_CODE", "QUANTITY", "ITEMS", "NIC", "ACTUAL_COST"))
    records = []
    queries = []
    offset = 0
    page_size = int(settings["page_size"])
    while len(records) < int(controls["n_rows"]):
        sql = f"SELECT {fields} FROM `{name}` WHERE {where} ORDER BY {order} LIMIT {page_size} OFFSET {offset}"
        page, url = sql_records(base, name, sql, settings)
        if not page:
            raise RuntimeError(f"Premature empty page for {month}, offset {offset}")
        records.extend(page)
        queries.append({"offset": offset, "rows": len(page), "url": url, "sql": sql})
        offset += len(page)
    reconciliation = reconcile(records, controls)
    # Canonicalize YYYYMM integers from older resources; retain the source
    # schema and exact query so this normalization is auditable.
    for record in records:
        value = str(record["YEAR_MONTH"])
        record["YEAR_MONTH"] = value[:4] + "-" + value[4:] if len(value) == 6 and value.isdigit() else value
        if record["YEAR_MONTH"] != month:
            raise RuntimeError(f"Unexpected month {record['YEAR_MONTH']} in {name}")
    extract = {
        "month": month, "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "cohort": config["cohort"], "cohort_sha256": cohort_signature(config),
        "source_resource": resource, "cohort_where_sql": where,
        "source_schema": {k: type(v).__name__ for k, v in source_fields.items()},
        "canonical_to_source_field_map": field_map, "schema_probe_url": schema_url,
        "control_query": {"url": controls_url, "sql": controls_sql},
        "source_controls": controls, "reconciliation": reconciliation,
        "page_queries": queries, "records": records,
    }
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    write_extract(raw_path, extract)
    return {"month": month, "path": str(raw_path.relative_to(ROOT)), "sha256": sha256(raw_path),
            "resource_id": resource["id"], "resource_name": name, "rows": len(records),
            "source_controls": controls, "reconciliation": reconciliation,
            "retrieved_at": extract["retrieved_at"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Replace cached source extracts")
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--start", help="Optional start month YYYY-MM")
    parser.add_argument("--end", help="Optional end month YYYY-MM")
    args = parser.parse_args()
    config = json.loads((ROOT / "config.json").read_text())
    start = args.start or config["cohort"]["start_month"]
    end = args.end or config["cohort"]["end_month"]
    required = list(months_between(start, end))
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    metadata = request_json(config["source"]["api_base"] + "package_show?" + urlencode({"id": config["source"]["dataset"]}), config["acquisition"])
    metadata_path = data_dir / "source_package_metadata.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    resources = {r["name"].replace("EPD_SNOMED_", "")[:4] + "-" + r["name"].replace("EPD_SNOMED_", "")[4:6]: r
                 for r in metadata["result"]["resources"] if r.get("name", "").startswith("EPD_SNOMED_")}
    missing = sorted(set(required) - resources.keys())
    if missing:
        raise RuntimeError(f"Required complete months absent from source metadata: {missing}")
    results = []
    errors = []
    with ThreadPoolExecutor(max_workers=args.workers or config["acquisition"]["workers"]) as executor:
        futures = {executor.submit(fetch_month, m, resources[m], config, args.refresh): m for m in required}
        for future in as_completed(futures):
            try:
                result = future.result()
                results.append(result)
                print(f"{result['month']}: {result['rows']:,} rows; source counts and totals reconciled", flush=True)
            except Exception as exc:
                errors.append({"month": futures[future], "error": str(exc)})
                print(f"ERROR {futures[future]}: {exc}", flush=True)
    if errors:
        (data_dir / "acquisition_errors.json").write_text(json.dumps(errors, indent=2))
        raise RuntimeError(f"{len(errors)} monthly extracts failed; see data/acquisition_errors.json. Successful months are cached.")
    results.sort(key=lambda r: r["month"])
    if [r["month"] for r in results] != required:
        raise RuntimeError("Completed monthly files do not exactly match the requested month sequence")
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": config["source"], "cohort": config["cohort"],
        "cohort_sha256": cohort_signature(config),
        "complete_configured_cohort": required == list(months_between(config["cohort"]["start_month"], config["cohort"]["end_month"])),
        "requested_start": start, "requested_end": end,
        "months": len(results), "total_rows": sum(r["rows"] for r in results),
        "metadata_sha256": sha256(metadata_path), "config_sha256": sha256(ROOT / "config.json"),
        "files": results,
    }
    (data_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"Saved {len(results)} complete months / {manifest['total_rows']:,} rows", flush=True)


if __name__ == "__main__":
    main()
