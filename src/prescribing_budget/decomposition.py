"""Exact, order-averaged accounting decomposition of prescribing costs.

For presentations observed with valid quantities in both periods,
    cost = item_volume * sum(item_share * units_per_item * cost_per_unit).
Each of the four factors is switched in all 24 orders. Its mean marginal
contribution is a Shapley accounting attribution; it is not a causal estimate,
an ML explanation, or a claim to reproduce a Laspeyres implementation.

Method references:
https://www.pmprb-cepmb.gc.ca/view.asp?ccid=887&lang=en&wbdisable=true
https://doi.org/10.1007/s10888-011-9214-z
https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1163.pdf
NHS definitions and the reason to distinguish NIC from adjusted actual cost:
https://openprescribing.net/price-per-unit-faq/

NIC per unit is a basic-cost measure. ACTUAL_COST per unit is an effective
adjusted-cost measure and can reflect allowances and reimbursement adjustments.
Physical units are retained within each presentation, never summed as though
different formulations/strengths were equivalent. Entries/exits mean observed
cohort membership, not market launches/withdrawals.
"""

from __future__ import annotations

from collections.abc import Mapping
from itertools import permutations
import math
from typing import Any


FACTORS = ("volume", "mix", "quantity", "unit_cost")
COMPONENTS = FACTORS + ("entered", "exited", "unallocated")


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _normalize(row: Mapping[str, Any], basis: str) -> dict[str, Any]:
    values = {key: _finite_number(row.get(key)) for key in ("items", "total_quantity", basis)}
    reasons = []
    for key in ("items", "total_quantity"):
        if values[key] is None:
            reasons.append(f"{key} missing or nonfinite")
        elif values[key] <= 0:
            reasons.append(f"{key} is nonpositive")
    cost = values[basis]
    if cost is None:
        reasons.append(f"{basis} missing or nonfinite")
    elif cost < 0:
        reasons.append(f"{basis} is a negative cost/adjustment")
    return {"items": values["items"], "total_quantity": values["total_quantity"],
            "cost": cost, "valid": not reasons, "reasons": reasons}


def _checked_sum(values: Any) -> float:
    try:
        total = math.fsum(values)
    except OverflowError as exc:
        raise ValueError("Cost or factor totals overflowed; inspect input scale.") from exc
    if not math.isfinite(total):
        raise ValueError("Cost or factor totals are nonfinite; inspect input scale.")
    return total


def decompose(
    base: Mapping[str, Mapping[str, Any]],
    current: Mapping[str, Mapping[str, Any]],
    cost_basis: str = "nic",
) -> dict[str, Any]:
    """Return a reconciled four-factor cost bridge and presentation contributions.

    ``base`` and ``current`` map a presentation code to already aggregated
    ``items``, ``total_quantity``, ``nic`` and ``actual_cost`` values. Fields may
    be numeric strings. Only ``nic`` or ``actual_cost`` is accepted as the basis.
    Absent codes are absent observations, not missing values in an existing row.

    Undefined factors and negative-cost adjustments are explicitly unallocated.
    A missing/nonfinite cost has no known numerical value: it stays ``None`` in
    product results and sets cost completeness false. Overall monetary totals
    then cover *finite observed cost values only*. No cost is imputed. The
    unallocated bridge records the difference between known finite costs in an
    affected presentation, clearly flagged as partial if a cost is unknown.

    The returned components reconcile the finite observed monetary totals.
    Unknown-cost flags must be displayed by consumers; these partial totals
    must not be described as the complete budget. Arithmetic overflow raises
    ValueError rather than emitting infinity into results.
    """
    if cost_basis not in ("nic", "actual_cost"):
        raise ValueError("cost_basis must be 'nic' or 'actual_cost'")
    for name, records in (("base", base), ("current", current)):
        if not isinstance(records, Mapping):
            raise TypeError(f"{name} must map presentation codes to records")
        if any(not isinstance(code, str) or not isinstance(row, Mapping)
               for code, row in records.items()):
            raise TypeError(f"{name} must have string codes and mapping records")

    b = {code: _normalize(row, cost_basis) for code, row in base.items()}
    c = {code: _normalize(row, cost_basis) for code, row in current.items()}
    common = sorted(code for code in b.keys() & c.keys() if b[code]["valid"] and c[code]["valid"])
    common_set = set(common)
    parts = {code: {key: 0.0 for key in COMPONENTS} for code in b.keys() | c.keys()}

    if common:
        n0 = _checked_sum(b[code]["items"] for code in common)
        n1 = _checked_sum(c[code]["items"] for code in common)
        factors = []
        for records, n in ((b, n0), (c, n1)):
            factors.append({
                "volume": n,
                "mix": [records[k]["items"] / n for k in common],
                "quantity": [records[k]["total_quantity"] / records[k]["items"] for k in common],
                "unit_cost": [records[k]["cost"] / records[k]["total_quantity"] for k in common],
            })

        def evaluate(values: dict[str, Any]) -> list[float]:
            result = [values["volume"] * s * q * p for s, q, p in
                      zip(values["mix"], values["quantity"], values["unit_cost"])]
            if any(not math.isfinite(value) for value in result):
                raise ValueError("Counterfactual factor arithmetic overflowed; inspect input scale.")
            return result

        marginal = {factor: [[] for _ in common] for factor in FACTORS}
        for order in permutations(FACTORS):
            state = factors[0].copy()
            previous = evaluate(state)
            for factor in order:
                state[factor] = factors[1][factor]
                updated = evaluate(state)
                for index, (after, before) in enumerate(zip(updated, previous)):
                    marginal[factor][index].append(after - before)
                previous = updated
        for index, code in enumerate(common):
            for factor in FACTORS:
                parts[code][factor] = _checked_sum(marginal[factor][index]) / 24.0

    product_results = []
    counts = {key: 0 for key in ("common_valid", "entered", "exited", "unallocated")}
    unknown_costs = []
    for code in sorted(parts):
        before, after = b.get(code), c.get(code)
        base_cost = before["cost"] if before else 0.0
        current_cost = after["cost"] if after else 0.0
        complete = base_cost is not None and current_cost is not None
        known_delta = _checked_sum((current_cost if current_cost is not None else 0.0,
                                   -(base_cost if base_cost is not None else 0.0)))
        reasons = []
        for period, record in (("base", before), ("current", after)):
            if record:
                reasons.extend(f"{period}: {reason}" for reason in record["reasons"])
                if record["cost"] is None:
                    unknown_costs.append({"period": period, "code": code})
        if code in common_set:
            cohort = "common_valid"
        elif before is None and after["valid"]:
            cohort = "entered"
            parts[code]["entered"] = known_delta
        elif after is None and before["valid"]:
            cohort = "exited"
            parts[code]["exited"] = known_delta
        else:
            cohort = "unallocated"
            parts[code]["unallocated"] = known_delta
        counts[cohort] += 1
        product_results.append({
            "code": code, "cohort": cohort, "base_cost": base_cost,
            "current_cost": current_cost, "delta": known_delta if complete else None,
            "observed_cost_delta": known_delta, "cost_complete": complete,
            "components": parts[code], "reasons": reasons,
        })

    base_total = _checked_sum(row["cost"] for row in b.values() if row["cost"] is not None)
    current_total = _checked_sum(row["cost"] for row in c.values() if row["cost"] is not None)
    delta = _checked_sum((current_total, -base_total))
    components = {key: _checked_sum(part[key] for part in parts.values()) for key in COMPONENTS}
    reconciliation_error = _checked_sum((*components.values(), -delta))
    complete0 = all(row["cost"] is not None for row in b.values())
    complete1 = all(row["cost"] is not None for row in c.values())
    return {
        "cost_basis": cost_basis,
        "base_cost": base_total, "current_cost": current_total, "delta": delta,
        "base_cost_complete": complete0, "current_cost_complete": complete1,
        "totals_scope": "complete observed costs" if complete0 and complete1 else "finite observed cost values only",
        "components": components, "reconciliation_error": reconciliation_error,
        "product_contributions": product_results,
        "cohort_notes": {
            "counts": counts, "unknown_costs": unknown_costs,
            "common_codes": common,
            "factor_population": "presentations valid in both periods; volume and mix are defined within this common cohort",
            "entry_exit_meaning": "observed cohort membership, not market entry/exit",
            "unit_cost_meaning": "basic NIC per presentation unit" if cost_basis == "nic" else "effective adjusted actual cost per presentation unit",
            "unallocated_meaning": "known cost change for invalid factors/adjustments; partial when a cost is unknown",
            "interpretation": "accounting attribution, not causal effects or achievable savings",
        },
        "method": "mean marginal accounting contributions across all 24 factor orders",
    }
