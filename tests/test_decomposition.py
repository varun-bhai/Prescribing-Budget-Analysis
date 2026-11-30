"""Independent accounting properties and edge cases for the cost bridge."""

import math
import unittest

from prescribing_budget.decomposition import COMPONENTS, FACTORS, decompose


def row(items, quantity, nic, actual_cost=None):
    return {"items": items, "total_quantity": quantity, "nic": nic,
            "actual_cost": nic if actual_cost is None else actual_cost}


class DecompositionTests(unittest.TestCase):
    def assert_reconciles(self, result):
        self.assertAlmostEqual(sum(result["components"].values()), result["delta"], places=9)
        for component in COMPONENTS:
            self.assertAlmostEqual(sum(p["components"][component] for p in result["product_contributions"]),
                                   result["components"][component], places=9)
        self.assertAlmostEqual(result["reconciliation_error"], 0.0, places=9)

    def test_identity_and_empty_inputs(self):
        records = {"cheap": row(80, 160, 320), "expensive": row(20, 100, 500)}
        result = decompose(records, records)
        self.assertEqual(result["delta"], 0)
        self.assertTrue(all(value == 0 for value in result["components"].values()))
        self.assert_reconciles(result)
        empty = decompose({}, {})
        self.assertEqual(empty["base_cost"], 0)
        self.assertEqual(empty["product_contributions"], [])
        self.assert_reconciles(empty)

    def test_only_volume_changes(self):
        result = decompose({"a": row(10, 20, 40), "b": row(5, 30, 150)},
                           {"a": row(20, 40, 80), "b": row(10, 60, 300)})
        self.assertAlmostEqual(result["components"]["volume"], 190)
        for component in ("mix", "quantity", "unit_cost"):
            self.assertAlmostEqual(result["components"][component], 0)
        self.assert_reconciles(result)

    def test_only_product_mix_changes(self):
        result = decompose({"cheap": row(80, 80, 80), "expensive": row(20, 20, 100)},
                           {"cheap": row(20, 20, 20), "expensive": row(80, 80, 400)})
        self.assertAlmostEqual(result["components"]["mix"], 240)
        for component in ("volume", "quantity", "unit_cost"):
            self.assertAlmostEqual(result["components"][component], 0)
        self.assert_reconciles(result)

    def test_only_quantity_per_item_changes(self):
        result = decompose({"a": row(10, 20, 40)}, {"a": row(10, 40, 80)})
        self.assertAlmostEqual(result["components"]["quantity"], 40)
        for component in ("volume", "mix", "unit_cost"):
            self.assertAlmostEqual(result["components"][component], 0)
        self.assert_reconciles(result)

    def test_only_unit_cost_changes(self):
        result = decompose({"a": row(10, 20, 40)}, {"a": row(10, 20, 70)})
        self.assertAlmostEqual(result["components"]["unit_cost"], 30)
        for component in ("volume", "mix", "quantity"):
            self.assertAlmostEqual(result["components"][component], 0)
        self.assert_reconciles(result)

    def test_two_factor_interaction_is_shared_equally(self):
        # cost starts at 1*1 and ends at 2*2; each factor receives 1 + 1/2.
        result = decompose({"a": row(1, 1, 1)}, {"a": row(2, 2, 4)})
        self.assertAlmostEqual(result["components"]["volume"], 1.5)
        self.assertAlmostEqual(result["components"]["unit_cost"], 1.5)
        self.assert_reconciles(result)

    def test_entries_exits_are_separate_from_common_volume(self):
        result = decompose({"a": row(10, 10, 20), "old": row(100, 100, 1000)},
                           {"a": row(10, 10, 20), "new": row(5, 10, 50)})
        self.assertEqual(result["components"]["entered"], 50)
        self.assertEqual(result["components"]["exited"], -1000)
        self.assertTrue(all(result["components"][factor] == 0 for factor in FACTORS))
        self.assertEqual(result["cohort_notes"]["common_codes"], ["a"])
        self.assert_reconciles(result)

    def test_zero_quantity_goes_to_unallocated(self):
        result = decompose({"a": row(5, 0, 10)}, {"a": row(5, 10, 25)})
        self.assertEqual(result["components"]["unallocated"], 15)
        self.assertEqual(result["cohort_notes"]["counts"]["unallocated"], 1)
        self.assertIn("base: total_quantity is nonpositive", result["product_contributions"][0]["reasons"])
        self.assert_reconciles(result)

    def test_negative_adjustment_is_retained_and_reconciled(self):
        result = decompose({"normal": row(10, 10, 10), "adjustment": row(1, 1, 2)},
                           {"normal": row(10, 10, 15), "adjustment": row(1, 1, -1)})
        self.assertEqual(result["current_cost"], 14)
        self.assertEqual(result["components"]["unallocated"], -3)
        self.assertEqual(result["components"]["unit_cost"], 5)
        self.assert_reconciles(result)

    def test_missing_and_nonfinite_factors_are_visible(self):
        result = decompose({"a": row(float("inf"), 10, 5)}, {"a": row(None, 10, 8)})
        self.assertEqual(result["components"]["unallocated"], 3)
        self.assertTrue(result["base_cost_complete"])
        self.assertTrue(result["current_cost_complete"])
        self.assertEqual(len(result["product_contributions"][0]["reasons"]), 2)
        self.assert_reconciles(result)

    def test_unknown_cost_is_never_claimed_complete_or_imputed(self):
        result = decompose({"a": row(2, 4, float("nan"))}, {"a": row(2, 4, 8)})
        self.assertFalse(result["base_cost_complete"])
        self.assertEqual(result["totals_scope"], "finite observed cost values only")
        self.assertEqual(result["cohort_notes"]["unknown_costs"], [{"period": "base", "code": "a"}])
        product = result["product_contributions"][0]
        self.assertIsNone(product["base_cost"])
        self.assertIsNone(product["delta"])
        self.assertEqual(result["components"]["unallocated"], 8)
        self.assertTrue(all(math.isfinite(x) for x in result["components"].values()))
        self.assert_reconciles(result)

    def test_reversing_periods_reverses_contributions(self):
        base = {"a": row(10, 20, 30), "b": row(4, 28, 98), "old": row(2, 2, 2)}
        current = {"a": row(14, 56, 112), "b": row(9, 18, 50), "new": row(8, 8, 24)}
        forward, reverse = decompose(base, current), decompose(current, base)
        for factor in FACTORS + ("unallocated",):
            self.assertAlmostEqual(forward["components"][factor], -reverse["components"][factor])
        self.assertEqual(forward["components"]["entered"], -reverse["components"]["exited"])
        self.assertEqual(forward["components"]["exited"], -reverse["components"]["entered"])
        self.assert_reconciles(forward)
        self.assert_reconciles(reverse)

    def test_cost_basis_and_string_inputs(self):
        base = {"a": row("10", "20", "40", "35")}
        current = {"a": row("10", "20", "40", "50")}
        self.assertEqual(decompose(base, current)["delta"], 0)
        actual = decompose(base, current, cost_basis="actual_cost")
        self.assertEqual(actual["delta"], 15)
        self.assertAlmostEqual(actual["components"]["unit_cost"], 15)
        self.assert_reconciles(actual)
        with self.assertRaises(ValueError):
            decompose(base, current, cost_basis="price")

    def test_presentation_specific_unit_conversion_does_not_change_bridge(self):
        base = {"a": row(10, 20, 40), "b": row(5, 300, 90)}
        current = {"a": row(15, 60, 150), "b": row(8, 400, 150)}
        original = decompose(base, current)
        # Rescale only presentation b's physical units in both periods.
        converted_base = {**base, "b": row(5, 3, 90)}
        converted_current = {**current, "b": row(8, 4, 150)}
        converted = decompose(converted_base, converted_current)
        for component in COMPONENTS:
            self.assertAlmostEqual(original["components"][component], converted["components"][component])
        self.assert_reconciles(converted)


if __name__ == "__main__":
    unittest.main()
