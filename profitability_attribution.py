"""Read-only attribution of S79-pinned research reports. No strategy execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HURDLE_BP = 25
MANIFEST = ROOT / 'manifests/s78-portable-20261208T195215727838Z.json'
MANIFEST_SHA = 'b41b677c6f850e1323f0da7b0b5887c9589e0b7db826423b59289f5447fbc63c'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def archived(files, name):
    raw = (ROOT / name).read_bytes()
    if digest(raw) != files[name]:
        raise ValueError(f'Archive mismatch: {name}')
    return json.loads(raw)


def metrics(row, key):
    strategy, matched, bills = (row[name] for name in (key, 'matched', 'bills'))
    relative = 100 * (strategy['cagr'] - matched['cagr'])
    cash_excess = 100 * (strategy['cagr'] - bills['cagr'])
    return {
        'strategy_cagr_pct': strategy['cagr'], 'matched_cagr_pct': matched['cagr'],
        'bills_cagr_pct': bills['cagr'], 'matched_excess_bp': relative,
        'bills_excess_bp': cash_excess, 'matched_hurdle_gap_bp': HURDLE_BP - relative,
        'bills_hurdle_gap_bp': HURDLE_BP - cash_excess,
        'portfolio_drawdown_pct': strategy['dd'], 'matched_drawdown_pct': matched['dd'],
        'archived_average_marked_exposure_pct': strategy['exposure'],
        'annual_turnover_fraction': strategy['turnover'],
    }


def cost_drag(lower, higher):
    return {
        'absolute_strategy_cagr_drag_bp': 100 * (lower['strategy_cagr_pct'] - higher['strategy_cagr_pct']),
        'matched_relative_drag_bp': lower['matched_excess_bp'] - higher['matched_excess_bp'],
        'bills_relative_drag_bp': lower['bills_excess_bp'] - higher['bills_excess_bp'],
    }


def audit():
    raw = MANIFEST.read_bytes()
    if digest(raw) != MANIFEST_SHA:
        raise ValueError('Pinned manifest mismatch')
    files = json.loads(raw)['files']
    engine = 'shared_simulation.py'
    current = digest((ROOT / engine).read_bytes())
    if current not in (files[engine], '25374bafb5cb829e9443ce85bfb08961b453967389a71fcb206240d445de737d'):
        raise ValueError('FORTRESS engine differs from the archived baseline')
    s77 = archived(files, 'reports/s77_basis.json')
    basis = s77['candidates']['dated_basis']
    s69 = archived(files, 'reports/s69_economics.json')
    f68 = archived(files, 'reports/f68_results.json')
    uncertainty = archived(files, 'reports/f68_robustness.json')
    a = {k: metrics(v, 'basis') for k,v in basis['cases'].items()}
    b = {k: metrics(v, 'trend') for k,v in s69['runs'].items()}
    c = {k: metrics(v, 'trend') for k,v in f68.items() if k.startswith('trend/')}
    anchor = '2022-2026/'
    total = s77['decision_months']
    active = s77['active_months']
    return {
        'units': 'CAGR differences in annual account bp; F68 is an unscaled research portfolio',
        'archived_engine_sha256': files[engine], 'working_engine_sha256': current,
        'hurdle_bp': HURDLE_BP,
        'unavailable': {
            'exact_active_time_and_time_weighted_capacity': 'Need synchronized timestamped positions, marks, cash, reservations, stop intents and feasible capacity or veto traces. Archives store sampled mean marked exposure, not a FORTRESS equity or order series.',
            'sleeve_drawdown': 'Need separately capitalized sleeve equity. Portfolio drawdowns below include cash.',
            'actual_execution_costs': 'Archive cost scenario differences are simulated CAGR drag, not paid fees or execution shortfall.',
        },
        's77': {
            'cases': a,
            'gross_to_adverse': cost_drag(a[anchor+'0.0'],a[anchor+'0.005']),
            'gross_to_severe': cost_drag(a[anchor+'0.0'],a[anchor+'0.01']),
            'base_positive_cost_case': None,
            'active_signal_months_by_asset': active,
            'any_active_signal_months_bounds': [max(active.values()),min(total,sum(active.values()))],
            'decision_months': total,
            'adverse_mean_exposure_over_3pct_research_target': a[anchor+'0.005']['archived_average_marked_exposure_pct']/3,
            'reported_max_target_joint_shock_pct': s77['max_joint_stress_pct'],
            'registered_severe_subperiod_excess_bp': {
                k: row['excess_bp'] for k,row in basis['cases'].items()
                if k.endswith('/0.01') and not k.startswith(anchor)
            },
            'registered_drawdown_pass': a[anchor+'0.01']['portfolio_drawdown_pct'] <= a[anchor+'0.01']['matched_drawdown_pct'],
            'annual_consistency_computed': bool(basis['annual_consistency_bp']),
            'decision': basis['decision'],
        },
        's69': {
            'cases': b, 'gross_and_positive_base_case': None,
            'adverse_to_severe': cost_drag(b['2008-2026/0.005'],b['2008-2026/0.01']),
            'adverse_mean_exposure_over_3pct_research_target': b['2008-2026/0.005']['archived_average_marked_exposure_pct']/3,
            'registered_subperiod_economic_pass': all(
                min(row['excess_bp'].values()) > HURDLE_BP for case, row in s69['runs'].items()
                if not case.startswith('2008-2026/')
            ),
            'registered_full_period_drawdown_pass': all(
                row['portfolio_drawdown_pct'] <= row['matched_drawdown_pct']
                for case, row in b.items() if case.startswith('2008-2026/')
            ),
            'f68_uncertainty_is_separate_evidence': True, 'decision': s69['decision'],
        },
        'f68_unscaled': {
            'cases': c, 'gross_case': None, 'severe_100bp_side_case': None,
            'base_to_adverse': cost_drag(c['trend/2020-2026/0.001'],c['trend/2020-2026/0.005']),
            'year_block_uncertainty_2008_2025': uncertainty,
            'same_window_50bp_side_matched_excess_difference_unscaled_vs_scaled_bp':
                c['trend/2020-2026/0.005']['matched_excess_bp'] - b['2020-2026/0.005']['matched_excess_bp'],
        },
        'deployment_eligibility': 'Neither qualified. No prospective validation or sealed holdout evaluated.',
    }


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2, allow_nan=False))
