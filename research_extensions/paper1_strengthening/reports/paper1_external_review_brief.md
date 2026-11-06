# Review brief: enforcement-constrained recommendation for household batteries

*Prepared 2026-11-07 for an independent researcher. Draft, not submitted, not distributed. The authors want a candid opinion on whether the contribution is journal-worthy.*

## 1. Research question

An operator (aggregator or distribution operator) privately recommends SELL or HOLD to N household batteries in two groups (L, H). In each high-price period at most an export limit of exactly k batteries may sell. The operator cannot compel compliance; it can only penalize an observed deviation. Given a penalty bound p̄, what is the structure of the welfare-maximizing recommendation scheme with required penalty p* ≤ p̄, and can such a scheme be constructed with verified compliance?

## 2. Model assumptions

- Binary private state of charge x ∈ {0,1}; selling empties a battery; holding with public generation y = 1 charges it. y ~ Bernoulli(p_g), i.i.d. across batteries and periods. Two-state Markov price z.
- Stage rewards include price impact, a congestion charge, a degradation cost d_g, and a purchase cost c_b when an empty battery sells.
- **Mechanism class (restrictive):** recommendations depend only on group labels, z, the current y profile and a fresh shared random signal. They never depend on x or on history, and are permutation-equivariant within groups.
- Compliance: one-shot deviation gains against discounted (γ = 0.95) continuation values. Welfare: undiscounted stationary average.
- **Known caveat:** under this model's dynamics, the state of charge is a deterministic function of public history (actions and y) after the first sale or charge. An operator using history would therefore know x after a few periods. The "hidden state" is hidden only because the class excludes history.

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

## 4. Novelty claim

The authors claim as new only the structure of the remainder in the main theorem and its consequences.

- **Not claimed as new:** the reduction to marginals, the realizability LP (reduced-form feasibility; existence follows from Budish–Che–Kojima–Milgrom 2013, Thm 1) and dependent rounding.
- **Closest known logic:** the first-order part (σ = binding private gain + uninternalized externality) resembles externality pricing (Bergemann–Välimäki 2010) and minimal implementation cost (Monderer–Tennenholtz 2004).
- **Closest structural analogue:** Anunrojwong–Iyer–Manshadi (2023), which has an action-driven state, steady-state welfare and obedience, but no continuation values, penalties or exactly-k.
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
- The value of enforcement dU/dp̄ (≈ ζ1·k to first order, preliminary check only) is not yet a theorem in the paper.

## 8. Three questions for an independent researcher

1. Is the second-order structure of the main theorem (group-independent slope, exactly O(χ²) remainder via the binary-state duality) a contribution you would consider journal-worthy, or a routine computation in a two-state chain?
2. Is the restriction to memoryless, state-blind recommendation rules acceptable as a well-defined mechanism class, given that history would reveal the state in this model? What justification would you require?
3. Would a closed-form value-of-enforcement result, dU/dp̄ ≈ ζ1·k plus an explicit O(χ) correction, make the paper substantially more relevant for an energy-market or networked-control journal (IEEE T-EMPR / IEEE TCNS)?
