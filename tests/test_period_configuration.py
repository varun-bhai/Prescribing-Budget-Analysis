"""Period contracts must reject comparisons that merely happen to count 12 months."""

from copy import deepcopy
import unittest

from prescribing_budget.pipeline import validate_period_configuration


def config():
    return {
        'cohort': {'start_month': '2024-09', 'end_month': '2026-08'},
        'analysis': {'baseline_start': '2024-09', 'baseline_end': '2025-08',
                     'comparison_start': '2025-09', 'comparison_end': '2026-08'},
    }


class PeriodConfigurationTests(unittest.TestCase):
    def test_valid_adjacent_years_cover_all_24_months(self):
        result = validate_period_configuration(config())
        self.assertEqual(len(result['baseline']), 12)
        self.assertEqual(len(result['comparison']), 12)
        self.assertEqual(result['baseline'][-1], '2025-08')
        self.assertEqual(result['comparison'][0], '2025-09')
        self.assertEqual(result['extraction'], result['baseline'] + result['comparison'])
        # Manifest order is irrelevant, but each month must occur exactly once.
        self.assertEqual(validate_period_configuration(config(), source_months=reversed(result['extraction']),
                                                       observed_months=result['extraction']), result)

    def test_year_boundary_and_leap_year_are_month_based(self):
        cfg = {'cohort': {'start_month': '2023-01', 'end_month': '2024-12'},
               'analysis': {'baseline_start': '2023-01', 'baseline_end': '2023-12',
                            'comparison_start': '2024-01', 'comparison_end': '2024-12'}}
        result = validate_period_configuration(cfg)
        self.assertEqual(result['comparison'][1], '2024-02')
        self.assertEqual(len(result['extraction']), 24)

    def test_overlapping_12_month_ranges_are_rejected(self):
        cfg = config()
        cfg['analysis'].update(comparison_start='2025-08', comparison_end='2026-07')
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            validate_period_configuration(cfg)

    def test_identical_annual_ranges_are_rejected(self):
        cfg = config()
        cfg['analysis'].update(comparison_start='2024-09', comparison_end='2025-08')
        with self.assertRaisesRegex(ValueError, 'disjoint'):
            validate_period_configuration(cfg)

    def test_gap_between_complete_annual_ranges_is_rejected(self):
        cfg = config()
        cfg['analysis'].update(comparison_start='2025-10', comparison_end='2026-09')
        cfg['cohort']['end_month'] = '2026-09'
        with self.assertRaisesRegex(ValueError, 'without a gap'):
            validate_period_configuration(cfg)

    def test_disjoint_but_reversed_annual_periods_are_rejected(self):
        cfg = config()
        cfg['analysis'].update(baseline_start='2025-09', baseline_end='2026-08',
                               comparison_start='2024-09', comparison_end='2025-08')
        with self.assertRaisesRegex(ValueError, 'reversed order'):
            validate_period_configuration(cfg)

    def test_short_and_long_annual_ranges_are_rejected(self):
        for end in ['2025-07', '2025-09']:
            with self.subTest(end=end):
                cfg = config()
                cfg['analysis']['baseline_end'] = end
                with self.assertRaisesRegex(ValueError, 'exactly 12'):
                    validate_period_configuration(cfg)

    def test_adjacent_years_cannot_ignore_extra_extraction_months(self):
        cfg = config()
        cfg['cohort']['start_month'] = '2024-08'
        with self.assertRaisesRegex(ValueError, 'exactly cover'):
            validate_period_configuration(cfg)

    def test_shifted_24_month_extraction_is_rejected(self):
        cfg = config()
        cfg['cohort'].update(start_month='2024-08', end_month='2026-07')
        with self.assertRaisesRegex(ValueError, 'exactly cover'):
            validate_period_configuration(cfg)

    def test_reversed_bounds_are_rejected(self):
        cfg = config()
        cfg['analysis']['baseline_start'] = '2025-09'
        with self.assertRaisesRegex(ValueError, 'start must not be after'):
            validate_period_configuration(cfg)

    def test_month_format_and_calendar_values_are_strict(self):
        for value in ['2024-9', '2024-00', '2024-13', '2024-09-01', ' 2024-09', '0000-09', None, 202409]:
            with self.subTest(value=value):
                cfg = config()
                cfg['analysis']['baseline_start'] = value
                with self.assertRaises(ValueError):
                    validate_period_configuration(cfg)

    def test_missing_required_configuration_is_rejected(self):
        for cfg in [None, {}, {'analysis': []}, {'analysis': {}, 'cohort': {}},
                    {'analysis': config()['analysis'], 'cohort': None}]:
            with self.subTest(cfg=cfg):
                with self.assertRaises(ValueError):
                    validate_period_configuration(cfg)

    def test_missing_source_month_is_not_hidden_by_range_bounds(self):
        months = validate_period_configuration(config())['extraction']
        with self.assertRaisesRegex(ValueError, 'Source manifest.*Missing'):
            validate_period_configuration(config(), source_months=months[:7] + months[8:])

    def test_duplicate_source_month_is_rejected(self):
        months = validate_period_configuration(config())['extraction']
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            validate_period_configuration(config(), source_months=months + [months[0]])

    def test_extra_observed_month_is_rejected(self):
        months = validate_period_configuration(config())['extraction']
        with self.assertRaisesRegex(ValueError, 'Observed data.*extra'):
            validate_period_configuration(config(), observed_months=months + ['2026-09'])

    def test_nonconsecutive_observed_months_with_same_count_are_rejected(self):
        months = validate_period_configuration(config())['extraction']
        wrong = deepcopy(months)
        wrong[5] = '2024-08'
        with self.assertRaisesRegex(ValueError, 'Observed data.*Missing'):
            validate_period_configuration(config(), observed_months=wrong)


if __name__ == '__main__':
    unittest.main()
