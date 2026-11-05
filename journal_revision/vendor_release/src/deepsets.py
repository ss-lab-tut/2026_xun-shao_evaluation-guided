"""The two Deep Sets mediators, generic and diagnosis-informed.

Three pieces:

1. ``torch_group_eval`` -- a differentiable exact evaluator, verified against the numpy
   evaluator.
2. ``DeepSets`` -- the permutation-equivariant architecture
   h_i = phi(x_i^pub), g = rho(sum_j h_j), s_i = psi(h_i, g). The two variants share depth,
   width and parameter count exactly, and differ only in which public features enter phi
   and which aggregate scalar enters rho.
3. ``policy_pi`` -- extracts the per-type selection probabilities pi_{g,y} of a trained
   policy exactly, by enumerating the type-count realizations leave-one-out. Evaluation
   uses a hard top-k.

Following the frozen specification: the inputs are public information only
(DEGR_i, P_Y,i, y_i, z, w, k/N, 1/N), with the private state of charge and any future
information excluded; selection is a masked top-k of fixed size k, soft during training and
hard at evaluation; the network has two to four layers with hidden width 64 and learning
seed 10; the training teacher is exact welfare; and no test environment is touched.
"""
import numpy as np
import torch
from scipy.stats import binom

import seal
import synthesis as S

torch.set_default_dtype(torch.float64)
HOLD, SELL = S.HOLD, S.SELL
TYPES = [("L", 0), ("L", 1), ("H", 0), ("H", 1)]


# ============================================================
# 1. Differentiable exact evaluator for the fixed-size class
# ============================================================
def _er_table(N, k, degr_g):
    """ER[(z, rec, x, a)]. Independent of pi, hence constant: C == k when z = 1, else 0."""
    ER = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            cmi = (k - 1 if rec == SELL else k) if z == 1 else 0
            for a in (HOLD, SELL):
                C = cmi + (1 if a == SELL else 0)
                for x in range(2):
                    if a == SELL:
                        v = S.PI[z] - 2 * S.KAPPA * (C / N) - (degr_g if x == 1 else S.C_BUY)
                    else:
                        v = S.V_HOLD
                    ER[(z, rec, x, a)] = v - S.charge(C, N)
    return ER


def torch_group_eval(N, k, degr_g, py_g, pi0, pi1, pz=None):
    """Expected private reward of one DER of group g. Differentiable; pi0/pi1 are tensors."""
    seal.check('step4b.torch_group_eval', N=N, degr=degr_g, py=py_g, pz=pz)
    pz = S.PZ if pz is None else pz
    ER = _er_table(N, k, degr_g)
    pzt = torch.as_tensor(pz)
    def idx(x, z):
        return 2 * x + z

    def w(z, y, rec):
        py = py_g if y == 1 else 1 - py_g
        p = (pi0 if y == 0 else pi1) if z == 1 else torch.zeros((), dtype=torch.float64)
        return py * (p if rec == SELL else 1 - p)

    # Only the stationary distribution is needed here: this routine returns
    # expected welfare, and the compliant value function enters only p*, which
    # is computed exactly in numpy by design_class.welfare_from_pi.
    # stationary distribution over (x, z)
    prows = []
    for x in range(2):
        for z in range(2):
            coef = [torch.zeros((), dtype=torch.float64) for _ in range(4)]
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    ww = w(z, y, rec)
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        coef[idx(x2, z2)] = coef[idx(x2, z2)] + ww * pzt[z, z2]
            prows.append(torch.stack(coef))
    P = torch.stack(prows)
    M = torch.cat([(P.T - torch.eye(4))[:3], torch.ones(1, 4)])
    rhs = torch.tensor([0.0, 0.0, 0.0, 1.0])
    d = torch.linalg.solve(M, rhs).reshape(2, 2)

    ev = torch.zeros((), dtype=torch.float64)
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    ev = ev + d[x, z] * w(z, y, rec) * ER[(z, rec, x, rec)]
    return ev


def torch_welfare(N, k, nL, nH, degr, py, pi, pz=None):
    evL = torch_group_eval(N, k, degr[0], py[0], pi[0], pi[1], pz)
    evH = torch_group_eval(N, k, degr[-1], py[-1], pi[2], pi[3], pz)
    return nL * evL + nH * evH


# ============================================================
# 2. Deep Sets; the two variants are identical in size
# ============================================================
D_IN = 7
HID = 64


class DeepSets(torch.nn.Module):
    """h_i = φ(x_i^pub), g = ρ([Σ_j h_j / N, s_agg]), s_i = ψ(h_i, g)

    variant='generic'   : the public attributes entered naively; the aggregate scalar
                          passed to rho is n_{y=1}/N.
    variant='diagnosis' : the quantities identified by the diagnosis -- the y = 0
                          indicator first, then the cost rank -- and an aggregate scalar
                          (n_{y=0} - k)/N matching the coupling structure.

    Depth, width and parameter count are identical between the two.
    """

    def __init__(self, variant, hid=HID):
        super().__init__()
        self.variant = variant
        self.phi = torch.nn.Sequential(
            torch.nn.Linear(D_IN, hid), torch.nn.ReLU(),
            torch.nn.Linear(hid, hid), torch.nn.ReLU())
        self.rho = torch.nn.Sequential(
            torch.nn.Linear(hid + 1, hid), torch.nn.ReLU())
        self.psi = torch.nn.Sequential(
            torch.nn.Linear(2 * hid, hid), torch.nn.ReLU(),
            torch.nn.Linear(hid, 1))

    def type_features(self, env, z, w):
        """Input vectors for the four types. Independent of the realized counts, which
        enter only through rho."""
        N, k = env["N"], env["k"]
        dL, dH = env["degr_L"], env["degr_H"]
        pL, pH = env["py_L"], env["py_H"]
        feats = []
        for (g, y) in TYPES:
            dg = dL if g == "L" else dH
            pg = pL if g == "L" else pH
            if self.variant == "generic":
                f = [dg, pg, float(y), float(z), float(w), k / N, 1.0 / N]
            else:
                dbar = 0.5 * (dL + dH)
                dsp = max(1e-9, abs(dH - dL))
                pbar = 0.5 * (pL + pH)
                psp = abs(pH - pL) if abs(pH - pL) > 1e-12 else 1.0
                f = [1.0 - float(y), (dg - dbar) / dsp, (pg - pbar) / psp,
                     k / N, 1.0 / N, float(z), float(w)]
            feats.append(f)
        return torch.tensor(feats)

    def type_h(self, env, z, w):
        return self.phi(self.type_features(env, z, w))         # (4, hid)

    def scores_batch(self, env, h, counts, z, w):
        """counts: (R, 4) realized type counts -> scores (R, 4), all realizations at once."""
        N, k = env["N"], env["k"]
        pooled = (counts @ h) / N                              # (R, hid)
        nY1 = counts[:, 1] + counts[:, 3]
        agg = (nY1 / N) if self.variant == "generic" else ((N - nY1 - k) / N)
        g = self.rho(torch.cat([pooled, agg.unsqueeze(1)], dim=1))     # (R, hid)
        R = counts.shape[0]
        hid = h.shape[1]
        he = h.unsqueeze(0).expand(R, 4, hid)
        ge = g.unsqueeze(1).expand(R, 4, hid)
        return self.psi(torch.cat([he, ge], dim=2)).squeeze(2)         # (R,4)


# ============================================================
# 3. From a policy to the per-type selection probabilities, by full enumeration
# ============================================================
def _alloc_hard(scores, counts, k):
    """Vectorized masked top-k. scores/counts are (R, 4); returns selected counts (R, 4)."""
    order = np.argsort(-scores, axis=1)
    cs = np.take_along_axis(counts, order, axis=1)
    before = np.cumsum(cs, axis=1) - cs
    take = np.clip(k - before, 0, cs)
    c = np.zeros_like(counts)
    np.put_along_axis(c, order, take, axis=1)
    return c


def _alloc_soft(scores, counts, k, temp):
    """Soft top-k: bisect a per-row threshold, which is detached from the gradient."""
    with torch.no_grad():
        lo = scores.min(dim=1).values - 12.0
        hi = scores.max(dim=1).values + 12.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            tot = (counts * torch.sigmoid((scores - mid.unsqueeze(1)) / temp)).sum(1)
            gt = tot > k
            lo = torch.where(gt, mid, lo)
            hi = torch.where(gt, hi, mid)
        theta = 0.5 * (lo + hi)
    return torch.sigmoid((scores - theta.unsqueeze(1)) / temp)


def _realizations(env):
    """Enumerate (own type, realization of the others) and return counts and weights."""
    nL, nH = env["nL"], env["nH"]
    pyL, pyH = env["py_L"], env["py_H"]
    cnts, wts, own = [], [], []
    for j, (g, y) in enumerate(TYPES):
        n_own, py_own = (nL, pyL) if g == "L" else (nH, pyH)
        n_oth, py_oth = (nH, pyH) if g == "L" else (nL, pyL)
        for a in range(n_own):
            pa = binom.pmf(a, n_own - 1, py_own)
            if pa < 1e-14:
                continue
            for b in range(n_oth + 1):
                pb = binom.pmf(b, n_oth, py_oth)
                if pb < 1e-14:
                    continue
                own1 = a + (1 if y == 1 else 0)
                c = {}
                if g == "L":
                    c[("L", 1)], c[("L", 0)] = own1, n_own - own1
                    c[("H", 1)], c[("H", 0)] = b, n_oth - b
                else:
                    c[("H", 1)], c[("H", 0)] = own1, n_own - own1
                    c[("L", 1)], c[("L", 0)] = b, n_oth - b
                cnts.append([c[t] for t in TYPES])
                wts.append(pa * pb)
                own.append(j)
    return (np.array(cnts, dtype=float), np.array(wts), np.array(own))


def policy_pi(net, env, hard=True, temp=0.05, Wn=2):
    """Exact per-type selection probabilities (pi_L0, pi_L1, pi_H0, pi_H1) of a policy.

    Selling happens only in the high regime, matching the frozen matched-marginal setting.
    The shared signal w is shown to be inert, but is still supplied as an input as the
    specification requires, and averaged over. The type-count realizations are enumerated
    leave-one-out, so there is no sampling error.
    """
    k = env["k"]
    if "_real" not in env:
        env["_real"] = _realizations(env)
    cnts, wts, own = env["_real"]
    ct = torch.tensor(cnts)
    acc = [0.0] * 4 if hard else [torch.zeros((), dtype=torch.float64)] * 4
    for wsig in range(Wn):
        h = net.type_h(env, z=1, w=wsig)
        s = net.scores_batch(env, h, ct, z=1, w=wsig)
        if hard:
            c = _alloc_hard(s.detach().numpy(), cnts, k)
            frac = c / np.maximum(cnts, 1e-12)
        else:
            frac = _alloc_soft(s, ct, k, temp)
        for j in range(4):
            m = own == j
            if hard:
                acc[j] += float((wts[m] * frac[m, j]).sum()) / Wn
            else:
                acc[j] = acc[j] + (torch.tensor(wts[m]) * frac[m, j]).sum() / Wn
    return np.array(acc) if hard else torch.stack(acc)


def make_env(N, k, delta, delta_y, pz=None):
    import environments as ES
    degr, py, group = ES.attributes(N, delta, delta_y)
    nL = N // 2
    return dict(N=N, k=k, nL=nL, nH=N - nL, degr=degr, py=py, group=group,
                degr_L=float(degr[0]), degr_H=float(degr[-1]),
                py_L=float(py[0]), py_H=float(py[-1]), pz=pz,
                delta=delta, delta_y=delta_y)


# ============================================================
# Verification: the differentiable evaluator against the numpy evaluator
# ============================================================
if __name__ == "__main__":
    import environments as ES
    print("Differentiable evaluator against the exact numpy evaluator")
    worst = 0.0
    rng = np.random.default_rng(0)
    for e in ES.validation_envs():
        env = make_env(e["N"], e["k"], e["delta"], e["delta_y"])
        N, k, nL, nH = env["N"], env["k"], env["nL"], env["nH"]
        for _ in range(5):
            pi = rng.uniform(0.05, 0.95, 4)
            pi = pi * (k / (nL * ((1 - env["py_L"]) * pi[0] + env["py_L"] * pi[1])
                            + nH * ((1 - env["py_H"]) * pi[2] + env["py_H"] * pi[3])))
            if pi.max() > 1:
                continue
            wt = float(torch_welfare(N, k, nL, nH, env["degr"], env["py"],
                                     [torch.tensor(v) for v in pi]))
            from design_class import welfare_from_pi
            wn, _ = welfare_from_pi(N, k, nL, nH, env["degr"], env["py"], pi)
            worst = max(worst, abs(wt - wn))
    print(f"  largest difference = {worst:.2e} [{'OK' if worst < 1e-10 else 'FAIL'}]")

    for v in ("generic", "diagnosis"):
        net = DeepSets(v)
        n = sum(p.numel() for p in net.parameters())
        print(f"  {v:<10} parameters = {n}")
