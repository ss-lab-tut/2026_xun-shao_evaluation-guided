"""Small-case cross-checks of PR #7 dynamic_contract against the reviewer's independent model.

usage: python check_small_cases.py <path to dynamic_contract dir at 9b2bdf6> <out.json>
The original code is imported ONLY to obtain its outputs for comparison.
"""
import json
import sys
import numpy as np
import indep_model as IM

sys.path.insert(0, sys.argv[1])
import public_update as impl  # noqa: E402

out = {}
# (1) next-day reach predictions after ACK vs silence (hand derivation: .745 / .255)
out['reach_hi085'] = IM.reach_check(.85)
out['reach_hi050'] = IM.reach_check(.5)

cases = []
for seed, cell_id in [(96, 0), (97, 1), (101, 5), (107, 11)]:
    true, B, A, price = IM.draw_cell(seed, cell_id)
    for hi in (.5, .85):
        rec = dict(seed=seed, cell=cell_id, hi=hi)
        mB = IM.build(B, price, hi)
        mT = IM.build(true, price, hi)
        # --- model identity with the original (transition tensors / utilities)
        oB = impl.extend(impl.base.model(B, price), hi, True)
        rec['model_maxdiff'] = float(max(np.abs(oB[0] - mB['Tacc']).max(), np.abs(oB[1] - mB['Tref']).max(),
                                         np.abs(oB[2] - mB['Tmis']).max(), np.abs(oB[5] - mB['reach']).max(),
                                         np.abs(oB[3][:, :, :] - mB['own_exp']).max()))
        # --- planner: value iteration (mine) vs policy iteration (theirs)
        pi_mine, Q, v = IM.planner_vi(mB)
        pi_theirs = impl.planner(oB)
        I = np.arange(IM.N)
        rec['planner_states_differ'] = int((pi_mine != pi_theirs).sum())
        rec['planner_Q_loss_of_theirs'] = float((Q[I, pi_mine] - Q[I, pi_theirs]).max())
        # --- tariff: joint linear system (mine) vs reference-chain formula (theirs), margin 6
        d = IM.reduced(mB, pi_theirs)
        pay_mine = IM.tariff_joint(d, 6.0)
        pay_theirs = impl.tariff(impl.reduce_model(oB, pi_theirs), 6)
        asked = pi_theirs > 0
        rec['tariff_maxdiff_unclipped_vs_theirs'] = float(np.abs(np.clip(pay_mine, 0, 55) - pay_theirs)[asked].max())
        rec['tariff_unclipped_min'] = float(pay_mine[asked & (d['q'] > 0)].min())
        rec['tariff_unclipped_max'] = float(pay_mine[asked & (d['q'] > 0)].max())
        # --- accept advantage on receipt under that tariff equals margin in B's model (definition)
        allyes = np.ones(IM.N, bool)
        adv = []
        for i in range(4):
            V = IM.policy_value(d, allyes, pay_mine, i)
            s_ = np.flatnonzero((d['pi'] == i + 1) & (d['q'] > 0))
            adv += list(pay_mine[s_] + d['r1'][s_, i] - d['r0'][s_, i] + IM.G * (d['Y'][s_] - d['F'][s_]) @ V)
        rec['margin_check_min_max'] = [float(min(adv)), float(max(adv))]
        # --- latent-mode chain vs 128-state belief model (values of home 0 and welfare)
        dT = IM.reduced(mT, pi_theirs)
        Vbel = IM.policy_value(dT, allyes, pay_theirs, 0)
        Vi, Vw = IM.latent_values(true, price, hi, pi_theirs, allyes, pay_theirs, 0)
        post = np.array([IM.posterior0(s // IM.NS, hi) for s in range(IM.N)])
        Vmix = post * Vi[:, 0] + (1 - post) * Vi[:, 1]
        rec['latent_vs_belief_home0_maxdiff'] = float(np.abs(Vmix - Vbel).max())
        # --- obedience gap: my value-iteration BR vs their policy-iteration BR, true model
        oT = impl.reduce_model(impl.extend(impl.base.model(true, price), hi, True), pi_theirs)
        gaps = []
        for i in range(4):
            vopt_mine = IM.br_value_iteration(dT, allyes, pay_theirs, i)
            _, vopt_theirs = impl.best(oT, allyes, pay_theirs, i)
            gaps.append(float(np.abs(vopt_mine - vopt_theirs).max()))
        rec['br_value_maxdiff'] = max(gaps)
        cases.append(rec)
out['cases'] = cases

# (2) refuse vs miss: in one asked state on day 1, the next comm state differs while reserve is equal
true, B, A, price = IM.draw_cell(96, 0)
m = IM.build(true, price, .85)
s = 0 * 32 + 0 * 16 + 0b1111  # fresh block, normal, all full
a = 1                          # ask home 0 (class 0)
nb = lambda dist: sorted({int(k // 32) for k in np.flatnonzero(dist > 0)})
out['refuse_vs_miss_example'] = dict(
    state=int(s), action=a,
    next_comm_after_refuse=nb(m['Tref'][s, a]), next_comm_after_miss=nb(m['Tmis'][s, a]),
    next_comm_after_accept=nb(m['Tacc'][s, a]),
    physical_marginal_refuse_eq_miss=bool(np.allclose(m['Tref'][s, a][32:64], m['Tmis'][s, a][64:96])),
    reach_next_day_after_refuse=float(m['reach'][32 + 15, 1]),
    reach_next_day_after_miss=float(m['reach'][64 + 15, 1]))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(out, indent=1))
