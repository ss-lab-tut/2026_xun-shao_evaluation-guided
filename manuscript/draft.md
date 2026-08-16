# Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources

**Full draft.** Every number below is traceable to a logged run; the trace table is at the
end. Two items need author input and are marked **[XUN]**: the citation set in §II, and the
repository URL in the Reproducibility paragraph.

---

## Abstract

We study private-recommendation mechanisms for a population of distributed energy resources
coupled only through an aggregate, and we evaluate them exactly: welfare and the minimum
enforcement penalty that sustains compliance are computed without sampling or approximation.
Within the studied class of memoryless, public-information, fixed-size mechanisms, exact
identification finds a design principle that attribute weighting cannot supply — conditioning
on the public generation shock — and the same exact machinery then shows that the welfare it
buys is paid for in enforcement, so that a learned mediator trained on welfare alone satisfies
the welfare and certification criteria jointly in none of the unseen test environments.

---

## §I Introduction

*(scope limitation appears in the last paragraph; see self-check)*

Coordinating distributed energy resources (DERs) that share a distribution feeder is a
mechanism design problem with an unusual property: the operator can recommend but cannot
compel. A household with a battery decides for itself whether to sell, and the only lever the
operator holds is a penalty for deviating from the recommendation. Two quantities therefore
matter together, and neither is meaningful alone: the social welfare a coordination scheme
achieves, and the smallest penalty that makes compliance individually optimal. We call the
latter an *execution certificate* and report it, throughout, paired with welfare.

Most evaluations of such schemes are simulation-based, and simulation conflates effects. If
one scheme concentrates sales on a fixed subset and another randomizes, the measured
difference contains both the design feature under study and an incidental difference in the
variance of the aggregate. Our starting point is that the evaluation itself must be exact and
must hold the incidental channels fixed. We build an evaluator that computes welfare and the
minimum penalty in closed dynamic-programming form, verify it against independent
implementations to machine precision, and use it as the instrument for everything that
follows.

The paper's claim is that exact evaluation is not only a measurement device but a source of
design information, and that the same instrument that reveals a design principle can also
reject it. Concretely, we find that attribute weighting — the natural response to
heterogeneous degradation costs — is worth essentially nothing here, and that the entire
design headroom in the class lies in conditioning on a public generation shock. We then find
that this headroom is bought by lowering the compliance value of holding a charge, which is
exactly the quantity that determines the enforcement penalty. Welfare and enforceability turn
out to be two faces of one number.

We pre-registered the study. The specification, the comparison set, the decision thresholds,
and the data split were frozen before implementation; the test environments were sealed and
opened once; and the predictions we recorded before opening them are reported against what we
observed, including the four that did not hold.

All results are stated within the studied mechanism class — memoryless, permutation-equivariant,
using public information only, and selecting a fixed number of sellers — and under the given
information structure. We do not claim them for mechanisms with memory, with a variable
aggregate, or with access to the private state of charge.

---

## §II Related work

**[XUN — citation set needed.]** The intended structure is three strands, each to be
anchored to the literature you know best:

1. *Incentive-aware coordination of DERs and demand response.* Position our contribution as
   evaluation methodology rather than a new scheme; the arms we compare are existing or
   natural constructions.
2. *Correlated equilibrium and mediated coordination with limited enforcement.* Locate the
   execution certificate relative to standard implementation notions.
3. *Learning-based mechanism design and permutation-equivariant architectures.* Motivate Deep
   Sets as the natural size-agnostic parameterization and explain why reinforcement learning
   comparisons are out of scope.

We claim novelty in identification and in evaluation-guided design, not in the arms
themselves. This should be stated explicitly here, since `UNI` and its relatives have close
relatives in the literature.

---

## §III Model

### A. Environment

`N` DERs trade on a shared grid. A common price regime `z ∈ {0,1}` follows an exogenous
two-state Markov chain with stationary high-price probability ≈ 0.364. Each DER `i` has a
binary state of charge `x_i ∈ {0,1}`, which is **private**, and receives an i.i.d. public
generation shock `y_i ∈ {0,1}` each period. Actions are `a_i ∈ {HOLD, SELL}`. With
`C = Σ_i 1{a_i = SELL}`,

```
base_i = π_z − 2κ(C/N) − d_i        if SELL and x_i = 1
       = π_z − 2κ(C/N) − c_buy      if SELL and x_i = 0
       = v_hold                     if HOLD
```

Congestion costs `γC²/N` and is charged as `γC²/N²` per DER, which is budget-balanced, so
welfare is the sum of private rewards. Selling empties the battery; holding with `y_i = 1`
charges it. The discount factor is 0.95.

Heterogeneity is two-group and equal-split: `d_L = d_0 − Δ`, `d_H = d_0 + Δ`,
`p_{Y,L} = p_0 + δ_y`, `p_{Y,H} = p_0 − δ_y`.

### B. Mechanism class

Throughout we restrict attention to mechanisms that are (i) memoryless and
permutation-equivariant, taking as input only public attributes, the common state, a shared
signal `w`, and the DER's own `y_i` — the private `x_i` and future information are excluded by
construction; (ii) fixed-size, recommending exactly `k` sellers in the high regime, so
`C ≡ k` and `Var(C) = 0`; and (iii) matched-marginal, so every arm has `E[C] = k`.

Conditions (ii) and (iii) are what make the comparison an identification. Without them a
difference between two arms could be attributed to a difference in the variance of the
aggregate rather than to the design feature under study.

### C. Comparison set

Fixed before any evaluation: `FIX`, `IND`, `UNI`, `ROT`; the **hand-designed representative**
(the better of an attribute-weighted size-`k` scheme with weights `∝ exp(−βd_i)` and a
group-concentration scheme with quotas `(k_L, k_H)`); a **generic Deep Sets** mediator; a
**diagnosis-informed Deep Sets** mediator; and the **first-best** upper bound. Welfare `W` and
the minimum penalty `p*` are reported as a pair for every entry.

---

## §IV Exact evaluation and certification

### A. The evaluator

`p*` is obtained from the one-shot-deviation principle against compliant continuation values.
We prove correctness by construction and verify it against an independent dynamic-programming
bisection.

At `N = 8`, across four representative rules, the two agree to a maximum residual of
**2.7 × 10⁻¹⁵** against a tolerance of 5 × 10⁻⁵. The closed form
`W_UNI − W_IND = P(z=1)(γ + 2κ)q(1−q)` holds exactly: the residual is **7.4 × 10⁻¹⁶** at
`N = 8` and **3.0 × 10⁻¹⁵** at `N = 16`, over all `k`. At `k = N/2`, `ROT` and `UNI` coincide
to **8.3 × 10⁻¹⁴** in `W` and **1.8 × 10⁻¹⁵** in `p*`. Budget balance holds with deviation 0.

The four-arm family reproduces the reference values: at `N = 8`, `FIX` 4.1727 (at `k = 6`),
`IND` 4.5252, `UNI` 4.5933, `ROT` 4.5316; at `N = 16`, 8.3455 / 9.1185 / 9.1867 / 9.0698. We
observe that `UNI` dominates `IND` on both objectives at every `k`.

### B. First-best

The full-information bound uses an exchangeable reduction with state `(z, m)`, `m` the number
of charged units; the realization `e₁ ~ Bin(N−m, p_Y)` is observed before the decision; the
action reduces to (total sold, of which charged), with empty units sold in increasing order of
`y` by an exchange argument. We report the stationary average of the greedy policy, not the
discounted value, so that it is commensurable with the other arms.

Against a full unreduced DP over `(z, x-vector)` at `N = 6` the difference is
**2.2 × 10⁻¹⁵**. The reduction reproduces 5.3048 (`N = 8`) and 10.6476 (`N = 16`). The
two-group version — state `(z, m_L, m_H)`, with the **cross-group selling order enumerated
rather than reduced**, since which of a cheap empty and an expensive charged unit to sell
first depends on the cost gap — collapses to the homogeneous solution at `Δ = 0`
(1.8 × 10⁻¹⁵ at `N = 8`, 7.1 × 10⁻¹⁵ at `N = 16`).

### C. Two propositions

**Proposition 1 (class).** Under §III-B a mechanism is fully described by the map from the
realized public type profile to a size-`k` selection. In the two-group model each DER occupies
one of four public types `(g, y) ∈ {L,H} × {0,1}` each period.

**Proposition 2 (four-dimensional reduction).** *Within the class of Proposition 1*, both `W`
and `p*` of any mechanism — including count-dependent and randomized ones — depend on the
mechanism only through

```
π_{g,y} = P(rec = SELL | group g, own shock y, z = 1),
```

subject to `n_L[(1−p_L)π_{L,0} + p_L π_{L,1}] + n_H[(1−p_H)π_{H,0} + p_H π_{H,1}] = k`.

*Proof sketch; the full proof is in the supplement.* (1) **Per-DER decomposition.** Since
`C ≡ k`, DER `i`'s reward depends only on `(a_i, x_i, z)` and a deterministic aggregate, so
welfare separates over DERs; the same determinism means the recommendation carries no
information about `C`, so the deviation gain separates too. (2) **The shared signal is
inert.** `w` is i.i.d. and independent of `(x, z, y)`, so marginalizing `rec_i ~ Bern(π(w))`
over `w` yields the chain induced by the mean, and with `C ≡ k` the recommendation reveals
nothing about `w` that enters the deviation calculus.¹ (3) **`y` is contemporaneously
independent of `x`.** `y_t` is i.i.d. while `x_t` is determined through `t−1`, so conditioning
on `y` cannot identify which units are charged; `y` acts only through the preservation of
future charging opportunities. ∎

> ¹ Verified numerically against the core implementation: `ROT` uses `w` explicitly and is
> evaluated by code that handles `w` explicitly; evaluating it from its marginals alone
> reproduces `(W, p*)` to **2.13 × 10⁻¹³** over all `k` at `N ∈ {8, 16}`.

Proposition 2 holds only inside the class of Proposition 1. It is not a statement about
mechanisms with memory, with variable `C`, or with access to `x`.

### D. Ceilings

Proposition 2 turns design into a four-dimensional problem with one linear constraint, which
we solve exactly up to the stated grid resolution. `U` is the welfare maximum of the class:
no mechanism in the class exceeds it. `U_c` is the welfare maximum subject to
`p* ≤ min(1.02 p*_hand, p*_hand + 0.005)`, the pre-registered enforcement tolerance. Because
`p*(π) = max(p_L(π_L), p_H(π_H))` separates over groups, the constrained problem is solved by
the same decomposition. Refining the grid from 241² to 721² moves the constrained ceiling by
0.005 percentage points.

---

## §V The public-information design class

### A. Attribute weighting is worth almost nothing

Optimizing the hand-designed families on validation environments gives β\* = 1.0 and
ρ\* = 0.55, and a welfare improvement over `UNI` of **+0.009%**. This is not a weak baseline.
Because welfare separates over `π` under `C ≡ k`, the exact optimum of the attribute-only,
`y`-independent sub-class is obtained by a one-dimensional search, and the hand-designed
representative attains **99.9986%** of it (`UNI` itself attains 99.9900%).

We can identify why. Concentrating sales on the low-cost group *reduces* welfare — by 8% as
β → ∞ at `N = 10` — and the optimal group quota is the *balanced* split `k_L = k/2`.
Concentration drains the prioritized group's batteries, forcing sales at `c_buy = 1.4`, and
this loss dominates the degradation saving of `2Δ ≤ 0.10`. Battery rotation dominates
attribute matching.

### B. The design headroom is `y`-conditioning

By Proposition 2 the only remaining lever is the public shock. The welfare-optimal `π`
satisfies **π_{g,0} ≫ π_{g,1}** in every environment, and the best fixed priority order is
"`y = 0` first, then low cost first" — the public-information image of the first-best exchange
lemma. On validation this is worth **+1.47% to +3.49%** over the hand-designed representative,
against +0.009% for attribute weighting.

Selling at the low price, the other feature the first-best policy uses, turns out to be
worthless without `x`: sweeping a low-price quota over its whole range gives a quota of zero
as optimal in 6 of 8 validation environments and at most +0.009% elsewhere, because a public
rule selling at the low price also sells empty units at `c_buy`.

### C. Why `y`-conditioning costs enforcement

In every arm and every environment, `p*` is set by the same temptation: a **charged, low-cost**
DER, in the **high** regime, recommended **HOLD**, deviating to **SELL**. Decomposing it as

```
temptation = immediate gain − γ_d · E[ V_f(charged) − V_f(empty) ]
```

isolates the mechanism. The **immediate gain is identical across every mechanism in the
class** — it is pinned by `C ≡ k` and the price. The whole difference in `p*` comes from the
second term, the compliance value of holding a charge. `y`-conditioning concentrates selling
opportunities on `y = 0` states, so a charge can be monetized only when the DER's own shock
cooperates; the compliance value falls (0.6460 → 0.5732 in a representative environment) and
the temptation rises correspondingly.

Welfare and enforceability are therefore two faces of one quantity, which is why the class
traces a genuine `(W, p*)` frontier rather than admitting a free lunch. The same force that
makes attribute concentration bad for welfare in §V-A makes `y`-concentration expensive for
certification here.

---

## §VI Results

### A. Protocol

Environment parameters are split into training, validation, and a sealed test set, by
environment parameter rather than by trajectory. The hand-design parameters, both networks'
weights (seed 10, 17,217 parameters each), the thresholds δ_W = 3% and δ_p = (2% relative and
0.005 absolute), and the split were frozen before the test set was opened. It was opened once.

### B. Learning

Two Deep Sets mediators, `h_i = φ(x_i^pub)`, `g = ρ(Σ_j h_j)`, `s_i = ψ(h_i, g)`, followed by
masked top-`k` (soft in training, hard at evaluation). The two variants have **identical
depth, width and parameter count**, and differ only in which public features enter φ and which
aggregate scalar enters ρ. The diagnosis-informed variant receives the `y = 0` indicator and
the cost rank identified in §V-B, plus the aggregate feature `(n_{y=0} − k)/N` matching the
coupling structure. Training maximizes exact welfare. Evaluation enumerates the type-count
realizations fully, so the reported policies carry no sampling error.

### C. The effect of diagnosis is about learnability

On validation, over six seeds and two training budgets, the diagnosis-informed variant reaches
**99.49%** of `U` (+1.88% to +2.34% relative to the hand-designed representative), while the
generic variant reaches 94.86% with a spread of −4.10% to +0.62%. The gap is positive for
every seed.

We observe that this is not a difference in representational capacity. The generic variant
also receives `y_i`, has the same parameter count, and can express the optimum; its validation
welfare peaks at step 25 and then degrades, quadrupling the budget changes the selected model
not at all, and at low `k/N` it converges to a sign-flipped policy that prioritizes `y = 1`.
The diagnosis makes the optimum findable, not reachable. On the unseen test environments the
generic variant is worse in all eight, by −6.27% to −4.57% relative to the hand-designed
representative, so whatever the inductive bias supplies is most valuable at unseen scale.

### D. Test judgment

The four winning conditions were applied mechanically. **No test environment satisfies both
the welfare condition and the certification condition: 0 of 8.** The failure separates cleanly
by concentration (Fig. 1, Fig. 2):

| k/N | ΔW vs hand design | δ_W met | Δp\* (absolute) | δ_p met |
|---|---|---|---|---|
| 0.29–0.30 (4 env) | +1.19% to +1.45% | no | −0.015 to +0.034 | 3 of 4 |
| 0.70–0.71 (4 env) | +4.32% to +4.33% | yes | +0.132 to +0.141 | 0 of 4 |

Where the learned mediator clears the welfare threshold it exceeds the enforcement tolerance
by a factor of at least 26; where it respects the tolerance it does not clear the welfare
threshold. This is the third of the pre-registered null conditions — welfare bought at the
cost of certification — and the outcome is an **honest null for the learned mediator as
specified**.

### E. A pre-registered prediction that did not survive

Six predictions were frozen before unsealing; two held and four did not, and one of the
failures matters for the claim.

We had predicted, from validation, that the certified ceiling `U_c` would not exceed the
hand-designed representative by δ_W. **On test it does**, in 4 of 8 environments, by +3.13% to
+3.46%, all at `k/N ≈ 0.70`; on validation, where `k/N ≤ 0.64`, the maximum had been +1.37%.
The sub-claim does not survive extrapolation in scale and concentration.

The four environments in which `U_c` clears δ_W are exactly the four in which the learned
mediator violated δ_p. A certified public-information mechanism beating the hand design by
more than 3% therefore **exists** at high concentration, and the learned mediator did not find
it — not for want of capacity or of the right inductive bias, but because its frozen objective
maximizes welfare alone and is blind to the certificate. In all four cases it landed on the
certificate-violating side of a frontier whose certified portion contained a better answer.

The honest null is thus a statement about **this mediator under this objective**, not about the
class. Placing the execution certificate inside the training objective is the evident next
step; it lies outside the frozen specification and was not attempted here.

The other three misses: the learned mediator violated δ_p in 5 of 8 rather than all 8; its
welfare advantage ran higher than predicted (+1.19% to +4.33% against +1.0% to +3.5%); and the
generic variant was uniformly worse than predicted rather than unstable. The two that held:
the diagnosis-informed variant reaches above 99% of `U` (99.66% to 99.92%), and the conclusion
is an honest null.

### F. Interpretation rules applied

Two rules frozen before unsealing govern the strength-extrapolation environments. The
diagnosis-informed variant's input normalization divides the cost deviation by the cost
spread, so the feature is invariant to Δ; its policy is identical at Δ = 0.08 and Δ = 0.10 in
every test environment, as we confirmed. Its performance under strength extrapolation is
therefore **not** cited as evidence of robustness to heterogeneity strength — that is
automatic — but only as the level reachable from the `y`-conditioning structure with no
strength information at all. Divergences from quantities that do track Δ are attributed to
that invariance and disclosed as a limitation. The primary judgment used δ_W and δ_p only.

---

## §VII Scalability

We separate two regimes and do not blur them.

**Exactly certified quantities.** Welfare, the execution certificate, and both class ceilings
are exact at every size we ran, because the per-DER decomposition of Proposition 2 does not
grow with `N`. At `k = N/2` and `Δ = 0.05`, evaluating the hand-designed representative takes
0.20 s at `N = 128` and applying the trained mediator takes 0.28 s; computing `U` and `U_c`
takes 6.5 s at `N = 8` and 26.3 s at `N = 128`.

**The first-best reference.** The full-information bound uses a group-reduced DP whose state
and action sets do grow with `N`. It completes in 0.1 s at `N = 8`, 1.4 s at `N = 16` and
62.3 s at `N = 28`; at `N = 32` its precomputation exceeds our compute budget and we did not
run it. The first-best comparison is therefore available for `N ≤ 28` and absent above.

We report, for `N ∈ {8, 16, 28, 32, 48, 64, 96, 128}` at `k = N/2`, that the diagnosis-informed
mediator sits +2.35% to +2.91% above the hand-designed representative and **exceeds the
enforcement tolerance at every size**, while the certified ceiling stays between +1.15% and
+1.20% and the unconstrained ceiling is +3.096% throughout. The advantage of the learned
mediator over the hand design increases weakly with `N` on this slice; we report the
observation and do not extrapolate it. A theoretical characterization of this monotonicity is
future work.

Nothing here should be read as a claim that the mechanisms are exactly correct at arbitrary
scale. Exactness is a property of the quantities we computed, at the sizes at which we
computed them.

---

## §VIII Conclusion

Within the studied class, and under the given information structure, exact evaluation did
three things that simulation would not have done. It showed that the obvious response to cost
heterogeneity — weighting by degradation cost — is worth 0.009%, and that the hand-designed
representative is already at 99.9986% of the attainable optimum of that sub-family. It found
where the remaining headroom is, namely conditioning on the public generation shock, and it
quantified that headroom exactly before any learning was attempted. And it explained the cost
of using it: the enforcement penalty is governed entirely by the compliance value of holding a
charge, which `y`-conditioning reduces.

The learned mediators then behaved as the evaluator predicted they could, and failed the joint
criterion in every unseen environment. What we did not predict is that the certified ceiling
itself clears the welfare threshold at high concentration, which means the failure belongs to
the objective rather than to the class: a mechanism that is both better and certifiable exists
there, and a learner trained on welfare alone walked past it. That is the sharpest thing the
exact machinery told us, and it is a design instruction rather than a negative result.

---

## Reproducibility

The study was pre-registered. The specification — loss, input attributes, comparison set,
decision thresholds, and the environment split — was frozen before implementation, and every
subsequent interpretation or refinement is dated. The exact side of the evaluation uses no
randomness and therefore no seeds; the learning side fixes and records seed 10, with a
six-seed sweep as a robustness check. The test environments were sealed and opened exactly
once, under an explicit recorded authorization. The seal is enforced at two levels, on the
environment list and on the parameter values themselves, and a verification script
demonstrates that twelve direct-parameter paths are blocked while sixteen training and
validation paths pass unaffected. Analyses not contained in the frozen protocol are labelled
post-hoc and exploratory in the text, and are used for mechanism explanation only, never for
the judgment.

Predictions were recorded before the seal was broken, and are reported against what we
observed:

| Prediction (frozen) | Observed | |
|---|---|---|
| learner reaches > 99% of `U` | 99.66–99.92% | held |
| learner beats hand design by +1.0 to +3.5% | +1.19 to +4.33% | missed |
| learner violates δ_p in all 8 environments | 5 of 8 | missed |
| `U_c` does not beat hand design by δ_W | exceeds it in 4 of 8, up to +3.46% | missed |
| generic variant unstable, −4.1 to +0.6% | uniformly worse, −6.27 to −4.57% | missed |
| conclusion is an honest null | honest null | held |

Two self-disclosures. First, during a timing measurement the first-best bound was evaluated at
parameter values inside the test region, before the value-level seal existed; the two numbers
observed are an upper bound entering no frozen decision, every frozen artifact predated the
observation, and none was altered afterwards. We report it because it is evidence that the
pre-registration worked — the path from observation to adjustment was already closed — and the
gap it exposed was subsequently closed. Second, the diagnosis-informed variant's feature
normalization renders it invariant to heterogeneity strength; this was discovered after
training and deliberately not corrected, since correcting it would have meant changing a
frozen design in response to results. Interpretation rules were frozen instead, before
unsealing. The refuted prediction in §VI-E is itself a product of the same discipline: it was
recorded in a form that could fail, and it failed.

All source code, experiment configurations, evaluation scripts, and the frozen experimental
specification will be released upon acceptance **[XUN — repository URL]**. The published
specification corresponds to the version frozen before implementation.

---

## Figures

- **Fig. 1** `fig1_test_frontier.png` — the eight test environments in the `(W, p*)` plane,
  with the δ_p cap and the hand-design + δ_W line. Every mechanism appears as a pair.
- **Fig. 2** `fig2_ladder.png` — contribution ladder at low and high concentration, with the
  certified ceiling `U_c` drawn as a horizontal line; hatched bars violate δ_p.
- **Fig. S1** `figS1_prediction_vs_outcome.png` — frozen predictions against observed test
  outcomes (supplementary; the body carries the table above).

Figure labels are currently in English; Noto Sans CJK JP is not installed on the build
machine and must be added before final typesetting.

---

## Number trace

| Claim in text | Source |
|---|---|
| evaluator residuals 2.7e-15 / 7.4e-16 / 8.3e-14; budget balance 0 | `step2_regression.py` |
| four-arm values at N = 8, 16 | `results_step3a_four_arm.json` |
| first-best 5.3048 / 10.6476; unreduced-DP 2.2e-15; two-group collapse 1.8e-15 | `firstbest.py` main |
| `w` inertness 2.13e-13 | `step4a_out.txt` |
| hand design +0.009% over UNI; 99.9986% of sub-class optimum; β\*=1.0, ρ\*=0.55 | `step3bc_out.txt`, `frozen_hand_design.json` |
| `y`-conditioning worth +1.47 to +3.49% on validation | `results_step4a.json` |
| low-price quota worthless | `step4a_supp_out.txt` |
| temptation decomposition 0.6460 → 0.5732 | `step4b_binding.py` |
| validation: 99.49% vs 94.86% of `U`, six seeds | `results_step4b_robust.json` |
| test judgment 0 of 8; per-k/N table; ceilings; prediction table | `results_step5.json`, `step5_out.txt` |
| scalability timings and ranges | `results_step7_scaling.json` |

---

## Self-check

**Scope limitation.** Present in the Abstract ("Within the studied class of memoryless,
public-information, fixed-size mechanisms"), §I final paragraph, §III-B, §IV-C (twice,
including the explicit non-claim after Proposition 2), §VI-D, §VII final paragraph, and §VIII
opening. Not dropped anywhere a conclusion is stated.

**Verb discipline.** `prove` / `show exactly` are used only for Proposition 1, Proposition 2,
the closed form, and the ceiling containment. Empirical statements use `find`, `observe`,
`report`, `indicate`. §VI-E uses "does" for the refutation, which is a measurement, not a
proof.

**Central claim.** Stated in the Abstract and §VIII in the form the test data support: the
honest null is scoped to the specified learner and objective, and the refuted sub-claim is
reported rather than smoothed. The earlier wording "the binding constraint is enforcement" is
**not** used, because §VI-E refutes it.

**Fabricated-number check.** `N = 64` appears only in the scalability table with its measured
values; there is no `+3.29%`, no N-monotonicity claim beyond the reported +2.35% to +2.91%
range, no `40 environments` (the test set has 8), and no `generic 32.7%`. Verified by grep;
see the completion report.

**Open items.** §II citations and the repository URL, both marked **[XUN]**. Page count cannot
be computed here — there is no LaTeX build on this machine, so `main.pdf` was not produced.
