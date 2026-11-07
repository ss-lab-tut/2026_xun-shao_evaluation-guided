# Review brief: enforcement-constrained recommendation for household batteries

*Prepared 2026-11-07 for an independent researcher; revised the same day after Proposition 9 entered the manuscript (see the correction log at the end). Draft, not submitted, not distributed. The authors want a candid opinion on whether the contribution is journal-worthy.*

## 1. Research question

An operator (aggregator or distribution operator) privately recommends SELL or HOLD to N household batteries in two groups (L, H). In each high-price period at most an export limit of exactly k batteries may sell. The operator cannot compel compliance; it can only penalize an observed deviation. Given a penalty bound p̄, what is the structure of the welfare-maximizing recommendation scheme with required penalty p* ≤ p̄, how much welfare does relaxing p̄ buy, and can such a scheme be constructed with verified compliance?

## 2. Model assumptions

- Binary private state of charge x ∈ {0,1}; selling empties a battery; holding with public generation y = 1 charges it. y ~ Bernoulli(p_g), i.i.d. across batteries and periods. Two-state Markov price z.
- Stage rewards include price impact, a congestion charge, a degradation cost d_g, and a purchase cost c_b when an empty battery sells.
- **Mechanism class (restrictive):** recommendations depend only on group labels, z, the current y profile and a fresh shared random signal. They never depend on x or on history, and are permutation-equivariant within groups.
- Compliance: one-shot deviation gains against discounted (γ = 0.95) continuation values. Welfare: undiscounted stationary average.
- **Information structure (stated this way in the manuscript):** under this model's dynamics, the state of charge is a deterministic function of public history (actions and y) after the first sale or charge. The paper therefore studies a *class of rules* (stationary, using neither x nor history), not an environment in which x is unobservable. The class is adopted for tractability and comparability with an earlier preregistered study, not because of a privacy or communication rule; the welfare a history-dependent rule would add is not evaluated.

## 3. Main theorem

For a group, let (s, a) be the probabilities of a SELL recommendation and of an empty battery being charged at high price.

Along the locus where the binding temptation (a charged battery told to HOLD sells anyway) equals p̄, group welfare per battery is

  w(s) = K + σ s − H(s),
  σ = ζ1 [ p̄ + 2κ/N + η(2k+1)/N² ],
  H(s) = ζ1 Ψ*² χ² / ((c_b − d) ε (1 − ε b(s))),

where:
- ζ1 is the stationary high-price probability;
- Ψ* = c_11H − p̄;
- ε and the discount gap χ = 1 − ε/(γ e) come from the coupling of a charged and an empty battery.

Properties:
- σ does not depend on the group's degradation cost, generation probability or purchase cost.
- H = O(χ²) = O((1−γ)²), with an explicit bound.

Ingredients:
- (i) The binding constraint pins the compliance value at c_11H − p̄.
- (ii) With a binary state, the stationary probability of being charged at high price equals one minus ε times the *undiscounted* version of the coupling probability that defines the compliance value.
- (iii) Polynomial division.

Consequences:
- On the region where both groups bind, welfare is flat up to O(χ²) in the split of the k sales.
- The temptation-equalizing split has an a-priori loss bound Γ in the relaxed problem.
- The optimal split has a closed form under checkable conditions.
- When the both-bind region is empty, the optimum is the unconstrained optimum clipped to a slack interval.
- That optimum puts both groups at a corner, which is not exactly-k realizable except in an edge case.

**Proposition 9 (value of enforcement; a consequence of the main theorem, relaxed problem only).** For a bound group define λ_g(s) = ζ1 s (1 + |χ_g|/(1 − ε_g b_g(s)))².
- Both groups bound (p̄ < q, the threshold of the a-priori test), optimal split interior: dU_R/dp̄ = Σ_g n_g λ_g(s_g*) = ζ1 k + Σ_g n_g 2ζ1Ψ*_g|χ_g|/((c_b − d_g)ε_g) + R, with 0 < R ≤ (explicit constant independent of γ)·χ². The leading term ζ1 k is k·dσ/dp̄; the first-order term is Σ n_g dK_g/dp̄ — **it depends on the groups (degradation cost, generation probability) but not on the split**; R = −Σ n_g ∂H_g/∂p̄. So the derivative exceeds ζ1 k (at a clip of the split at a crossing point τ_g a negative O(χ²)|τ'| term is added, and the inequality then needs an a-priori checkable condition).
- One group bound (q < p̄ < p̄_slack): only that group's term counts, the derivative lies in (0, n_g λ_g) and falls to 0; ζ1 k is **not** the leading term here.
- p̄ ≥ p̄_slack: U_R is constant. At q the derivative drops discontinuously (concave kink).
- For p̄ ≥ q the relaxed optimum is not exactly-k realizable, so nothing transfers to realizable mechanisms; for p̄ < q, Method 3's relaxed value has the same derivative formula and the safety-margin cost has an a-priori bound.
- Numerically (96 synthetic environments, 82 with both groups bound): dU_R/dp̄ = 1.12–1.15 ζ1 k, first-order term 10–12 %, remainder ≤ 1.4 %; agreement with finite differences 6×10⁻⁸, with a 50-digit evaluator 6×10⁻¹⁶. Where one group is bound, 0–0.34 ζ1 k.

## 4. Novelty claim

The authors claim as new only the structure of the remainder in the main theorem and its consequences.

- **Not claimed as new:** the reduction to marginals, the realizability LP (reduced-form feasibility; existence follows from Budish–Che–Kojima–Milgrom 2013, Thm 1) and dependent rounding.
- **Closest known logic:** the first-order part (σ = binding private gain + uninternalized externality) resembles externality pricing (Bergemann–Välimäki 2010) and minimal implementation cost (Monderer–Tennenholtz 2004).
- **Closest structural analogue:** Anunrojwong–Iyer–Manshadi (2023), which has an action-driven state, steady-state welfare and obedience, but no continuation values, penalties or exactly-k.
- **Closest in form (TCNS):** Niazi, Cho, Dahleh, Dong, Wu (IEEE TCNS 13(1), 2026). Compared on its arXiv version 2410.07952v2 (the published text was not available): incentive payments under a total budget make following eco-driving recommendations a Nash equilibrium of a static game, with a truthful second-best version; the budget's effect is studied numerically. Here the instrument is a penalty not paid under compliance, the state evolves with the recommended actions, exactly k agents are selected, and the value of the bound is in closed form.
- **Literature check:** no checked work (16 read in full) states a group-independent slope with an exactly second-order remainder.

## 5. Algorithmic contribution (modest)

"Method 3" is a switching rule:
- If the both-bind region is nonempty, use the temptation-equalizing split. It is explainable, and its loss is bounded by Γ.
- Otherwise, use the clipped unconstrained optimum.

Each candidate then goes through a realizability LP, systematic-rounding construction, and verification of p* ≤ p̄ in a double-precision and an independent 50-digit evaluator. If the premises fail, the rule falls back to unconditional candidates, and the hand design is verified like any other candidate.

It offers **no welfare or runtime advantage** over a one-dimensional search over the split. Its value is the a-priori test and the bound.

## 6. Most important experiment

Synthetic environments, chosen to test the theory's conditions.
- In 56 environments where both groups bind:
  - relaxed welfare varies by a median 4.7% of the hand-design welfare across feasible splits, but only by a median 8×10⁻⁶ inside the both-bind region;
  - Γ (median 3×10⁻⁷, max 8.3×10⁻⁶) held in all cases.
- A confirmation set of 26 environments was fixed (seed, strata, predictions, six hypotheses) before evaluation and evaluated once. Five hypotheses held. One failed (E17), because of a realizability loss of 1.17×10⁻⁴.
- Replaying the mechanisms on metered household PV data: the advantage over a hand design disappeared, because generation is serially correlated, violating the i.i.d. assumption.

## 7. Known limitations

- Two groups, binary state of charge, i.i.d. generation, γ = 0.95 (not calibrated), equal group sizes in the constructed mechanisms.
- The memoryless class (see §2); its welfare cost relative to history-dependent schemes is unknown.
- Quantitative consequences are small inside the both-bind region; the split matters mainly outside it.
- No bound on the realizability loss after repair. The reference optimizer for the realizable set is not proven optimal.
- No comparison with operational allocation rules (rotation, slot auctions, price signals).
- The value of enforcement (Proposition 9) is a statement about the relaxed problem; above the threshold q it says nothing about realizable mechanisms, and nothing is shown about the derivative of the realizable optimum.

## 8. Three questions for an independent researcher

1. Is the second-order structure of the main theorem (group-independent slope, exactly O(χ²) remainder via the binary-state duality) a contribution you would consider journal-worthy, or a routine computation in a two-state chain?
2. Is the restriction to memoryless, state-blind recommendation rules acceptable as a well-defined mechanism class, given that history would reveal the state in this model? What justification would you require?
3. Does the value-of-enforcement result (Proposition 9: ζ1·k plus a first-order term that depends on the groups but not on the split, valid while both groups are bound, dropping at an a-priori threshold) make the paper substantially more relevant for an energy-market or networked-control journal (IEEE T-EMPR / IEEE TCNS), given that it is a corollary of the main theorem?

## Correction log (2026-11-07, after the Phase 3.9 integration)

The first version of this brief (same date, commit e632fab) contained three statements that the later analysis showed to be inaccurate. They were replaced above; the original wording is kept here.

| Where | Original wording | Why it was wrong | Now |
|---|---|---|---|
| §7, last item | "The value of enforcement dU/dp̄ (≈ ζ1·k to first order, preliminary check only) is not yet a theorem in the paper." | ζ1·k is the zeroth-order term; the first-order term is 10–12 % of the derivative. The formula holds only while both groups are bound (p̄ < q). | Proposition 9, stated in §3 |
| §8, Q3 | "dU/dp̄ ≈ ζ1·k plus an explicit O(χ) correction" | Correct only for p̄ < q; did not say the correction depends on the groups (but not on the split) | Q3 rewritten |
| §2 | "Known caveat … The 'hidden state' is hidden only because the class excludes history." | Not wrong, but the manuscript now states the class as a restriction on the operator's rules rather than an information constraint; the brief follows that wording | §2 rewritten |

The earlier internal records (`paper1_go_improve_stop.md`) are not changed; their corrections are listed in `phase39_integration_audit.md`.
