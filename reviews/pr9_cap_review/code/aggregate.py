"""Aggregate the raw outputs into summary.json (region = sum over 64 cells, mean over seeds 108-119)."""
import json, sys
import numpy as np, pandas as pd
from scipy.stats import t

raw = sys.argv[1]
out = {}
c1 = pd.read_csv(f'{raw}/check1_cells.csv')
ref = pd.read_csv(f'{raw}/cap_cells_reproduced.csv')
m = c1.merge(ref, on=['seed', 'cell', 'mode'])
out['task1'] = dict(
    rows=len(m), model_array_max_abs_diff=c1.model_err.max(), pi_mismatch=int(c1.pi_diff_mydesign.sum()),
    pay_max_abs_diff_offered=c1.pay_err_mydesign.max(), learned_agents_mismatch=int(c1.agents_diff.sum()),
    welfare_max_abs_diff=float((m.welfare_x - m.welfare_y).abs().max()),
    kWh_max_abs_diff=float((m.kWh_x - m.kWh_y).abs().max()),
    paid_max_abs_diff=float((m.paid_x - m.paid_y).abs().max()),
    obey_gap_max_abs_diff=float((m.obey_gap - m.max_gain).abs().max()),
    learned_gap_max_abs_diff=float((m.learned_gap - m.learned_gain).abs().max()),
    count_mismatches=int((m.obey_count != m.objection).sum() + (m.learned_count != m.learned_objection).sum() + (m.refused_x != m.refused_y).sum()),
    offered_over_cap=c1.groupby('mode').n_offer_over_cap.sum().to_dict(),
    max_offered=c1.groupby('mode').max_offered.max().to_dict())
new = c1[c1.seed >= 108].groupby(['seed', 'mode'])[['welfare', 'kWh', 'paid', 'obey_count', 'learned_count']].sum()
out['task1_new_regions_mean'] = new.groupby('mode').mean().round(4).to_dict('index')

d = pd.read_csv(f'{raw}/check34_cells.csv')
b = d.binding_states > 0
out['task3'] = dict(cells=len(d), binding_cells=int(b.sum()),
    **{k: int(d.loc[b, k].sum()) for k in d.columns if 'pi0_feasible' in k},
    construct_equals_lp_min_payment_cells=int(d.pi0_construct_is_pointwise_min.sum()),
    construct_vs_lp_max_abs_diff=d.pi0_lp_vs_construct_maxdiff.max(),
    repair_iterations_total=int(d.reroute_iterations.sum()),
    repair_iterations_where_lp_was_already_feasible=int(d.reroute_iterations_with_feasible_lp.sum()),
    cells_with_unnecessary_iteration=int((d.reroute_iterations_with_feasible_lp > 0).sum()))
R = d.groupby('seed').sum(numeric_only=True)
designs = ['reference', 'reroute', 'reroute_lppay', 'hold', 'reinsert_m6', 'reinsert_kwh_m6', 'reinsert_m0']
out['task4_full_scale'] = {k: dict(operator_welfare=R[f'{k}_opW'].mean(), true_welfare=R[f'{k}_welfare'].mean(),
                                   kWh=R[f'{k}_kWh'].mean(), paid=R[f'{k}_paid'].mean(),
                                   obey_homes=R[f'{k}_obey_count'].mean(), learned_homes=R[f'{k}_learned_count'].mean(),
                                   max_offer=d[f'{k}_maxoffer'].max(), max_obey_gap=d[f'{k}_obey_gap'].max(),
                                   max_learned_gap=d[f'{k}_learned_gap'].max()) for k in designs}
out['task4_known_model'] = {k: dict(welfare=R[f'{k}_welfare'].mean(), kWh=R[f'{k}_kWh'].mean())
                            for k in ['known_reroute_m6', 'known_reinsert_m6', 'known_reroute_m0', 'known_reinsert_m0',
                                      'ub_truth_welfare', 'ub_truth_kwh']}
diffs = {}
for a, c in [('reinsert_m6', 'reroute'), ('reinsert_kwh_m6', 'reroute'), ('reroute', 'hold')]:
    for col in ['opW', 'welfare', 'kWh']:
        x = R[f'{a}_{col}'] - R[f'{c}_{col}']
        h = t.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
        diffs[f'{a}-{c}:{col}'] = [x.mean(), x.mean() - h, x.mean() + h, x.min()]
out['paired_region_differences_mean_lo_hi_min'] = diffs
out['task4_cells'] = dict(reinsert_m6_improved_cells=int((d.reinsert_m6_opW > d.reroute_opW + 1e-9).sum()),
                          restored_pairs_m6=int(d.reinsert_m6_restored_pairs.sum()),
                          reroute_below_hold_operator_cells=int((d.reroute_opW < d.hold_opW - 1e-9).sum()),
                          reroute_below_hold_true_cells=int((d.reroute_welfare < d.hold_welfare - 1e-9).sum()),
                          timeouts=d.filter(like='timeout').sum().astype(int).to_dict(),
                          seconds_mean=d.seconds.mean(), seconds_max=d.seconds.max())
try:
    s = pd.read_csv(f'{raw}/small_exact.csv')
    cols = [c for c in s.columns if c not in ('seed', 'cell', 'n_policies', 'seconds')]
    out['small_exact_mean'] = s[cols].mean().to_dict()
    sb = s[s.binding_states_m6 > 0]
    out['small_exact_binding'] = dict(n=len(sb), n_total=len(s),
        reroute_equals_exact_m6=int((abs(sb.reroute_W_m6 - sb.exact_W_m6) < 1e-9).sum()),
        reinsert_equals_exact_m6=int((abs(sb.reinsert_W_m6 - sb.exact_W_m6) < 1e-9).sum()),
        mean_gap_reroute_pct=float(((sb.exact_W_m6 - sb.reroute_W_m6) / sb.exact_W_m6).mean() * 100),
        max_gap_reroute_pct=float(((sb.exact_W_m6 - sb.reroute_W_m6) / sb.exact_W_m6).max() * 100),
        mean_gap_reinsert_pct=float(((sb.exact_W_m6 - sb.reinsert_W_m6) / sb.exact_W_m6).mean() * 100),
        max_gap_reinsert_pct=float(((sb.exact_W_m6 - sb.reinsert_W_m6) / sb.exact_W_m6).max() * 100),
        exact_m0_equals_unconstrained=int((abs(sb.exact_W_m0 - sb.unconstrained_W) < 1e-9).sum()),
        seconds_total=float(s.seconds.sum()))
except FileNotFoundError:
    pass
json.dump(out, open(f'{raw}/summary.json', 'w'), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
