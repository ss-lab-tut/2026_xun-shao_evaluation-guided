"""Task 2: seed 108, cell 0, state 89. Hand-level check of '4番 43.97円 -> 1番 33.37円'
without the study's tariff function. The study's code is used only to read its final
policies (to confirm they coincide with ours)."""
import sys, json
import numpy as np
sys.path.insert(0, sys.argv[1])
import indep_core as ic
from check1_reproduce import my_design

S0, SEED, CELL = 89, 108, 0
price, tp, op, hp = ic.draw(SEED, CELL)
T, O, H = (ic.build(p, price) for p in (tp, op, hp))
b, k = divmod(S0, 32); z, x = ic.PHYS[k]
out = {'state': dict(block=b, stress=int(z), reserve=x.tolist(), q_by_action=O['q'][S0].round(6).tolist())}

pi0, v0 = ic.planner(O)
piR, payR, it, blocked = my_design(O, pi0, 'reroute')
piH, payH, _, _ = my_design(O, pi0, 'hold')
out['policy'] = dict(original=int(pi0[S0]), reroute=int(piR[S0]), hold=int(piH[S0]),
                     n_changed_reroute=int((piR != pi0).sum()), n_blocked_pairs=int(blocked.sum()),
                     blocked_at_89=np.flatnonzero(blocked[S0]).tolist())


def decompose(model, pi, s, margin):
    """Price at s for the asked home from first principles:
    p = margin + [own0 - own1] + delta * E[V_i | refuse] - delta * E[V_i | accept],
    where V_i is the home's value under all-obey with the constructed prices."""
    r = ic.reduce(model, pi)
    pay = ic.construct_tariff(r, margin)
    i = pi[s] - 1
    yes = np.ones(ic.NS, bool)
    V = ic.value(ic.kernel(r, yes), ic.home_reward(r, yes, pay, i))
    lost_now = r['own0'][s, i] - r['own1'][s, i]
    cont_acc = ic.G * r['acc'][s] @ V; cont_ref = ic.G * r['ref'][s] @ V
    # Bellman check: home i's value at s equals the definition
    lhs = V[s]
    rhs = (1 - r['q'][s]) * (r['own0'][s, i] + ic.G * r['mis'][s] @ V) + \
          r['q'][s] * (r['own1'][s, i] + pay[s] + cont_acc)
    adv = pay[s] - lost_now + cont_acc - cont_ref
    return dict(home=int(i + 1), price=pay[s], lost_today=lost_now,
                demand_prob=float(model and 0) if False else None,
                cont_refuse=cont_ref, cont_accept=cont_acc,
                continuation_gap=cont_ref - cont_acc, advantage=adv,
                bellman_residual=abs(lhs - rhs)), pay


res = {}
for name, pi in (('original', pi0), ('reroute', piR)):
    for m in (6., 0.):
        d, pay = decompose(O, pi, S0, m)
        d.pop('demand_prob')
        res[f'{name}_margin{int(m)}'] = d
out['decomposition_operator_model'] = res
out['immediate_loss_detail'] = {
    f'home{i+1}': dict(h=float(op['h'][z, i]), price=float(price[i]),
                       avoided_purchase_lost=float(op['h'][z, i] * price[i]), wear=2.0)
    for i in (0, 3)}

# minimum price at 89 under the LP (others free), margins 0/6, caps 35/none
mins = {}
for name, pi in (('original', pi0), ('reroute', piR)):
    r = ic.reduce(O, pi)
    for m in (0., 6.):
        for cap in (35., 1e4):
            off = np.flatnonzero(r['pi'] > 0)
            rows, rhs = [], []
            for i in range(4):
                A, c, ask = ic.obedience_operator(r, i)
                for s in np.flatnonzero(ask):
                    rows.append(-A[s, off]); rhs.append(c[s] - m)
            cost = (off == S0).astype(float)
            from scipy.optimize import linprog
            lp = linprog(cost, A_ub=np.array(rows), b_ub=np.array(rhs), bounds=[(0, cap)] * len(off), method='highs')
            mins[f'{name}_m{int(m)}_cap{"35" if cap == 35 else "none"}'] = (float(lp.fun) if lp.status == 0 else 'infeasible')
out['lp_min_price_at_89'] = mins

# continuation values after the policy change, all 128 states
def values(model, pi, pay, agents=None):
    r = ic.reduce(model, pi)
    agents = np.ones(ic.NS, bool) if agents is None else agents
    P = ic.kernel(r, agents)
    W = ic.value(P, r['w0'] + r['q'] * agents * (r['pi'] > 0) * (r['w1'] - r['w0']))
    Vh = np.column_stack([ic.value(P, ic.home_reward(r, agents, pay, i)) for i in range(4)])
    return W, Vh

payO = np.clip(ic.construct_tariff(ic.reduce(O, pi0), 6.), 0, 55)
W0, V0 = values(O, pi0, payO); WR, VR = values(O, piR, payR)
out['continuation_values_operator'] = dict(
    welfare_change_min=float((WR - W0).min()), welfare_change_max=float((WR - W0).max()),
    states_welfare_changed=int((np.abs(WR - W0) > 1e-9).sum()),
    home_value_change_min=(VR - V0).min(0).tolist(), home_value_change_max=(VR - V0).max(0).tolist(),
    welfare_at_89=[W0[S0], WR[S0]])
# after the change: re-derive every price of the new policy and check all obedience advantages
r = ic.reduce(O, piR)
adv_min = np.inf; adv_max = -np.inf
for i in range(4):
    A, c, ask = ic.obedience_operator(r, i)
    adv = A @ payR + c
    if ask.any():
        adv_min = min(adv_min, adv[ask].min()); adv_max = max(adv_max, adv[ask].max())
out['reroute_all_states_operator'] = dict(adv_min=adv_min, adv_max=adv_max, max_offered=float(payR[piR > 0].max()))
# same in the true model (post-audit)
rT = ic.reduce(T, piR); a_min = np.inf
for i in range(4):
    A, c, ask = ic.obedience_operator(rT, i)
    if ask.any(): a_min = min(a_min, (A @ payR + c)[ask].min())
out['reroute_all_states_truth_adv_min'] = a_min
# compare with the study's final pi/pay (read only)
import public_update as pub, capped_dispatch as cd
truth, operator, home = cd.models(SEED, CELL)
p0 = pub.planner(operator); pay0 = pub.tariff(pub.reduce_model(operator, p0), 6.)
sp, spay, _ = cd.design(operator, p0, pay0, 'reroute', 35.)
out['study_match'] = dict(pi_equal=bool(np.array_equal(sp, piR)),
                          pay_maxdiff_offered=float(np.abs(np.where(sp > 0, spay - payR, 0)).max()),
                          study_price_89_original=float(pay0[S0]), study_price_89_reroute=float(spay[S0]))
print(json.dumps(out, indent=1, default=float))
