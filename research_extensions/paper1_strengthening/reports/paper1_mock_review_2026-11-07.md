# Referee report (mock)

**Manuscript:** "Enforcement-Constrained Recommendation for Distributed Energy Resources: Exact Evaluation, Structure of the Optimal Split, and Certified Mechanism Construction"
**Material read:** main.tex (all 856 lines), supplement.tex (all), numbers.tex, tab_main.tex, tab_E.tex. I also spot-checked src/design_v3.py, design35.py (split_rule, verify) and locus.py against Algorithm 1.

## Summary of the submission

An operator sends private sell/hold recommendations to N batteries in two groups. Each battery has a 1-bit state of charge that the operator does not see. Exactly k batteries sell in each high-price period, and deviations are penalized. The paper reduces welfare W and the minimal penalty p* to four selection marginals (Prop. 1), with realizability given by a Border-type LP (Prop. 2). The core result is Theorem 1: on the locus where the hold-to-sell temptation binds, group welfare is K_g + σs − H_g(s). The slope σ is common to both groups, and H_g = O(χ_g²), where χ is a gap between the discounted and undiscounted coupling. From this the paper derives:
- a bound Γ on the loss of the temptation-equalizing split (Cor. 1);
- a closed-form optimal split when 𝓑 ≠ ∅ (Thm. 2);
- a clipped unconstrained optimum when 𝓑 = ∅ (Prop. 8);
- a switching rule, "Method 3", followed by LP, rounding and floating-point verification.

All experiments are synthetic.

I checked the algebra of Lemma 3, Theorem 1, H′, Lemma S1, Lemma S3 and Props. 3–4 line by line, and it is correct. The problems are significance, modelling, and a set of proof gaps and overclaims, listed below.

---

## Answers to the ten questions

### 1. What is the newest mathematical result?
Theorem 1 (eq. (5)). It has two parts:
- After substituting the h₁ = p̄ locus b(s) = 1/(γe) − s/(γθ) into the stationary-charge formula (Lemma 3), polynomial division gives a slope σ = ζ₁[p̄ + 2κ/N + η(2k+1)/N²] that does not depend on d_g or p_g.
- The term linear in χ falls into the constant K (K = A(0) + ζ₁Ψ₁*γθχ/ε). Only a χ² remainder H(s) depends on s.

Everything downstream follows mechanically from this one identity plus monotonicity: Prop. 7(b), Cor. 1 and the t_ext equation, and the monotonicity in Thm. 2. Props. 1–2 are the paper's own reduction and an application of reduced-form feasibility (the authors say so). Props. 3–6 are routine calculations in a 2-state chain.

### 2. Is it merely complementary slackness or the equimarginal principle?
**Partly yes.** The first-order part is the binding obedience constraint read as a marginal value. On the locus the private net gain of a charged battery from selling is pinned at p̄ (Lemma 2). The social marginal value of a sale is that private gain plus the price-impact and congestion externality that the deviator does not internalize, which gives exactly σ. This is a Pigouvian/envelope identity. The externality term is common because k and N are common, and p̄ is common because the constraint is shared.

What is not implied by KKT:
- the equality holds along the whole locus, not only at the optimum;
- the residual is exactly second order in the discount wedge, because the linear-in-χ term is s-independent.

So Remark "What Theorem 1 adds…" (supp. l.380–388) overclaims when it says "neither statement follows from the general principles alone". The first-order statement essentially does. Only the O(χ²) order and its closed form are new.

*Fixable in the text:* say plainly that σ = ζ₁ × (binding deviation gain + uninternalized externality), and claim only the second-order structure.

### 3. Does Theorem 1 yield substantive new conclusions?
**Only qualitatively.** The substantive conclusion is that inside 𝓑 the split is irrelevant up to O(χ²).

Quantitatively the paper's own numbers make this a non-result:
- Plateau variation on 𝓑 is 1.7·10⁻⁷ to 4·10⁻⁵ of W_hand.
- Method 1 (hand split, with only the within-group conditioning of Prop. 5) already gets +1.45 % against +1.50 % for solve_F (Table III). The whole split theory is worth about 0.05 percentage points on the pool.

The conclusion that does matter for policy is that enforcement is the binding resource: +0.01 in p̄ moves the gain from 1.50 % to 1.82 % (Sec. VIII(i)). The paper only shows this numerically. Theorem 1 contains it in closed form: K and σ depend on p̄, and an envelope argument would give dU_𝓡/dp̄. The paper does not derive it. That is the missed result.

Whether the theory itself is limited depends on χ:
- If the model period is a day, γ = 0.95 is an implausible discount factor. As γ → 1, χ → 0 and the whole fine structure (H, Γ, t* ≠ t_b) disappears.
- The paper never states the period length or justifies γ.

**Genuine limitation, compounded by an unexplained calibration.**

### 4. Is Γ useful for design decisions?
**No, except as a certificate that the split does not matter.**
- Γ_max = 8.3·10⁻⁶ of W_hand on the pool and 3.5·10⁻⁹ to 7·10⁻⁶ on E. That is the same order as the LP acceptance tolerance (10⁻⁷ in t) and the margin cost (≤ 7·10⁻⁷).
- It is far below any modelling error: binary SoC, i.i.d. shocks, and an unexplained γ. The paper's own data replay reverses the sign of the benefit.
- No decision changes at this scale.
- Γ applies only when 𝓑 ≠ ∅, which is exactly the regime where the split does not matter.
- In the regime where the split does matter (𝓑 = ∅, Method 2 losing up to 3.5·10⁻³ and capture as low as 0.095), there is no Γ. There is also no bound at all for the constructed mechanism, because every 𝓑 = ∅ design goes through repair (Table IV, "repaired 14/14"), and the transfer explicitly claims nothing after repair.

"The bound holds in 82/82" (l.574) checks a theorem against its own implementation, not evidence of usefulness.

**Genuine limitation of significance.** The text could be honest about it, but the magnitude cannot be fixed.

### 5. How does Method 3 essentially differ from a 1-D search over the split?
**In value, it does not.** Section VI admits this (l.505–506): a 0.10 s 1-D search with closed form (4) reaches the relaxed optimum.
- **𝓑 ≠ ∅:** Method 3 returns t_b, which is weakly *worse* than the 1-D search (by up to Γ). It does not even use the closed-form t* of Theorem 2. Algorithm 1 l.485 and design35.split_rule (variant "balanced") both use t_b. **Theorem 2 plays no algorithmic role.**
- **𝓑 = ∅:** Method 3 returns clip(t_∞,[τ_L,τ_H]), which is what the 1-D search finds whenever Prop. 8's slope condition holds.

The claimed added value is the "a-priori test" and Γ. But the 1-D search gives the whole F(t) curve, and hence:
- whether 𝓑 is empty, by evaluating p_g^free on the same grid;
- the exact loss of t_b, not just a bound;
in 0.1 s. What remains is interpretability: "equal enforcement burden" for 𝓑 ≠ ∅. That is a policy argument the paper never develops, for example as a fairness or explainability requirement from a regulator.

**Partly fixable:** reframe Method 3 as an explainable allocation rule with a certified price of explainability. Do not present it as an algorithm.

### 6. Is there an unexplained gap between the relaxed problem and exactly-k realizability?
**Yes, and it is structural, not incidental as the paper suggests** ("where it binds (small N, 𝓑 = ∅, as in E17)", l.744).
- When a group is slack, its design is a ≡ a_max(s). That means π_{g,1} = 0 (if s ≤ 1−p) or π_{g,0} = 1 (if s > 1−p), a corner of [0,1]².
- If both groups are slack (Prop. 8(a), and Method 2's t_b whenever 𝓑 = ∅), either the all-y=1 profile needs zero sellers or the all-y=0 profile needs N sellers. Both profiles have positive probability under (A3). So **the relaxed optimum of Prop. 8(a) is never in 𝓕 for any N.**
- This exactly explains "repaired 14/14" for both methods in Table IV, and the E17 failure (H4).

The authors state "no structural result for 𝓕" (l.517, 745), but this one is elementary. Two further results look attainable:
- an asymptotic statement, e.g. U_𝓡 − U_𝓕 = O(1/√N) via concentration or contention-resolution / ex-ante-relaxation results (Alaei et al.);
- an exact computation of U_𝓕. At fixed t the constraint p^lim ≤ p̄ is an interval in each a_g, hence linear in π, and w_g is monotone in a_g. So U_𝓕(t) is the maximum of a monotone function over a 2-D polygon (the projection of the polytope 𝓕). That is a 1-D search along its Pareto frontier, with LPs.

This would also replace solve_F ("not a proven optimum") as the reference. The current reference is so weak that Method 3 sometimes beats it (negative gaps in Fig. 5).

**Fixable in substance, not just in text**, and necessary: the paper's headline confirmation numbers are realizability losses measured against an unverified optimizer.

### 7. Is there enough value under two groups, equal sizes and independent generation?
**No.**
- **Two groups is self-imposed.** Theorem 1, Prop. 7(b) and Cor. 1 extend verbatim to G groups: σ is common, W = const − Σ_g n_g H_g on the all-bind region, and the problem is a separable concave resource allocation with a KKT/water-filling solution. The statement "three or more groups make the split multidimensional and are not covered" (l.751) undersells the theory. *Fixable.*
- **Equal sizes:** constructed mechanisms were tested only with n_L = n_H and γ = 0.95. *Fixable.*
- **Independence is a genuine limitation, and the paper's own evidence is negative.** On Sydney PV data the Method 3 advantage reverses: −0.025 against +0.012 per battery-day (l.762).
- **Worse, a modelling inconsistency.** Dynamics are deterministic given (x₀, actions, y): sell → 0, hold → 1{x ∨ y}, with no consumption or self-discharge. Actions are observed (A4 requires it to penalize), and y is public. So **an operator with memory knows x exactly after a battery's first sale.** The "hidden, action-driven state of charge" that motivates the paper exists only because (A2) and Definition 1 forbid the use of history. The informational friction is an artefact of the mechanism class.
  - The paper mentions history only as "informative… a natural extension" (l.765). It is fully revealing.
  - Either justify memorylessness on institutional grounds (privacy regulation, data minimization), or add stochastic consumption or self-discharge so that x is genuinely private.
  - Likewise, the omission of mechanisms that let batteries report x (communication equilibrium, Myerson 1986, which the paper cites) needs justification.
  - **Genuine scientific limitation of the model as posed.**

### 8. Are the synthetic experiments sufficient to verify the theory?
They verify the *implementation*, not the *theory's relevance*.
- "Closed form matches evaluator to 6·10⁻¹⁶", "σ agrees to 3·10⁻¹⁶" and "bound holds 82/82" check algebra already proved.
- The random search (1492 environments) is relaxed-only.
- Set E is pre-registered, which is commendable. But its criteria sit at the 10⁻⁴–10⁻⁵ level, below any meaningful welfare difference, and one hypothesis failed at the fourth decimal.

Missing:
- an exact class optimum U_𝓕 (see Q6);
- standard alternatives an operator would actually use: price signals, rotating or round-robin export slots, auctioning the k slots, SoC reporting;
- a history-dependent benchmark, which by Q7 should dominate;
- scaling beyond N = 60;
- unequal sizes and other γ for constructed mechanisms;
- calibration of any parameter to data, since all parameters are hand-set.

The Deep Sets baseline is "saved, not retrained" and violates p̄ everywhere. It is not a comparison and should be removed or retrained with the constraint.

The frontier figure (Fig. 4) comes from "the earlier pipeline (margin 10⁻⁹)", and its right panel is a d_L = 0 case that the main results exclude.

The baseline "hand design" was frozen from earlier work, so "+1.5 % over hand design" is relative to an arbitrary anchor.

**Partly fixable**; the lack of an operationally meaningful benchmark is the key gap.

### 9. Is the market-design question clear?
**No.** The stated question (l.109–111) is an operator's constrained optimization at a given p̄.

The market or regulatory objects are all exogenous or unmodelled:
- prices ρ_z, and k (an "export limit or bid quantity");
- participation / individual rationality, budget balance, legal enforceability and observability of penalties (all "assumed, not modelled", l.725–727).

The one policy-relevant quantity, the value of enforcement dU/dp̄, is reported only numerically for 17 environments. The required penalty, 0.40–0.71 ρ₁ per deviation, is large, but neither its acceptability nor a participation constraint is examined.

The "allocation rule between household classes" framing (l.718) is the most market-relevant content. Yet the paper shows the allocation barely matters (Q3).

**Fixable only by changing the paper's centre of gravity:** a value-of-enforcement theorem, participation constraints, and comparison with price- or auction-based allocation.

### 10. Would it survive review at T-EMPR or TCNS?
- **T-EMPR:** No.
  - It hits the explicit out-of-scope clause: the primary focus is an analysis and optimization technique for a stylized model, and market and regulatory issues are incidental (Sec. VIII is a paragraph of interpretation).
  - It also violates the no-supplementary-material rule. The manuscript defers "complete proofs of (i)–(ii)" to a companion document (l.522, 781), while the appendix gives only "key steps".
  - Likely desk reject.
- **TCNS:** Weak fit.
  - There is no network: two groups, no topology, and the "feeder limit" is a scalar k. TCNS wants analytical foundations of *networked* systems.
  - The analytical contribution reduces to one algebraic identity in a 2-state chain whose quantitative consequences are around 10⁻⁵.
  - Format is not the issue: the proofs (about 8 pages at 11pt) could be condensed to a 2-page appendix.
  - Likely reject on fit and significance. Major revision at best, if recast as a population-control or mean-field result for G groups with a value-of-enforcement theorem.

---

## Proof check (supplement.tex)

Algebra verified correct for:
- Lemma 3 (stationary charge; c₀ = ζ₁(1−ε) and the elimination);
- Theorem 1 (division u²/(χ+u) = u − χ + χ²/(χ+u); slope reduction to 2κ/N + η(2k+1)/N²; H′);
- Lemma S1 (ρ′ and its bound);
- Lemma S3 (junction derivatives u² ≥ 1 − 2ε(1−p));
- Prop. 3(a) recursion and φ(1) = s/(1 − γeb);
- Prop. 4 (Ψ(1) − Ψ(0) = γ(c_b−d)(P₁₁−P₀₁)(1−ρ)φ(1); enumeration of the 12 information sets);
- Prop. 2 (systematic rounding, and the strictness example (0,1,1,0));
- Lemma 1 (coupling);
- Props. 6 and 8.

Gaps and errors:
1. **Prop. 1, Step 5 (one-shot deviation).** "Compliance optimal iff Δ(I) ≤ p at every information set reached with positive probability." The one-shot deviation principle needs the condition at every information set reachable under *any* strategy, including x-states reached after a deviation. "P(I) > 0" must therefore mean P(z, y, rec) > 0 for both values of x, not stationary probability.
   - These differ at edge cases. For example, s_g = 0: x = 0 at z = 1 has zero stationary mass but is reachable by deviating.
   - Fix: define the information-set support explicitly.
2. **Prop. 7(b).** "Under Condition 2 … h₀ is nondecreasing in a, so a_hi is the h₁-root" is incomplete. It must show that p_g^free > p̄ is caused by h₁, not by h₀ or ℓ₁. The missing step: h₀, h₁ and ℓ₁ are all affine in φ(1) (Prop. 3, φ(0) = ρφ(1)), so Condition 2 at φ* = θ/e implies:
   - h₀ > p̄ ⇒ h₁ > p̄;
   - ℓ₁ > p̄ at a_max ⇒ the split is infeasible.
   The statement also needs "t feasible". The supplement has it; main Prop. 7 (l.395–396) omits it.
3. **Theorem 2 proof.** "A maximizer of F over 𝒯 lies in 𝓑̄ ∩ 𝒯" assumes 𝓑̄ ∩ 𝒯 ≠ ∅, which is not shown. It is true: L is feasible at τ_L and H at τ_H, so T_lo ≤ τ_L and T_hi ≥ τ_H. Add the line.
   - The code shows why it matters: design35.split_rule (variant "opt") clips t_ext only to 𝓑̄, finds it infeasible in some cases ("counterexamples.md Sec. 9.4"), and silently falls back to t_b.
4. **Prop. 7(a) and Theorem 1** need p̄ < c₁₁H (θ > 0) for b(s) to be defined. The supplement states this for Theorem 1. Main Theorem 1 and both versions of Prop. 7(a) omit it.
5. **Prop. 5.** a_hi denotes both "the right end of the feasible interval" and the h₁-root formula (4), which can exceed a_max. The statement a* = min{a_max, a_hi} is then either redundant (supplement: "= a_hi") or mixes the two meanings (main).
6. **Corollary 1.** T* = {t : b_L, b_H ≤ 1} is not intersected with [t_lo, t_hi]. The bound remains valid but looser. The code intersects (locus.gamma_bound), so text and code compute different Γ.
   - Γ is described as "computed from closed forms". The code evaluates a 200 001-point grid plus a bounded refinement, although t_ext has a closed form.
7. **Prop. 6 / Algorithm 1.** t_b is "the root (Brent)", and Prop. 6 holds only "if t_b exists". The code falls back to the grid point minimizing |p_L^free − p_H^free| when there is no sign change. Uniqueness and existence of t_b are not established in the text, and Γ is defined at an undefined point in that case.
8. **Main Prop. 4** is stated for p_g, the maximum over positive-probability sets, but proved for p^lim. p_g = max{0, h₁, h₀, ℓ₁} is false when some π_{g,y} ∈ {0, 1}. For example, at the slack corner π₁ = 0 the set (x=0, z=1, y=1, sell) has probability zero, so ℓ₁ is not part of p*. State it for p^lim, as the supplement does.
9. **"Transfer of Γ"** (supp. l.485–495; main l.415–418, 515) is a triangle inequality with two terms that are not bounded, only measured. Listing it under "(ii) Proved for exactly-k mechanisms" is an overclaim. The margin term U_𝓡(p̄) − U_𝓡(p̄−ε) can probably be bounded via Theorem 1, since K and σ are smooth in p̄. Do so or demote the claim.
10. **Prop. 8 / Algorithm 1.** The clip is proved optimal only under the slope condition σ ≥ w_H^free′(s_H(τ_L)) (or its mirror). Algorithm 1 (l.483–486) and the code (split_rule) check only Condition 1, never the slope condition. locus.slope_conditions exists but is not called in the design path.
    - So the abstract's "applied only where its premises are verified" (l.75–76) is false for the 𝓑 = ∅ branch.
    - The abstract's "the optimum is the unconstrained optimum projected on an enforcement-slack interval" omits the condition.

## Consistency: main text, Algorithm 1, status table, supplement, code

- Algorithm 1: margin ε = 10⁻⁶. The code then subtracts D.MARGIN = 10⁻⁹ again inside split_rule, crossings and Locus, so the actual design level is p̄ − 10⁻⁶ − 10⁻⁹. This is negligible, but Algorithm 1 is not what runs.
- Status table (Table I) row "Prop. 7 (second part), Cor. 1: Condition L, q > p̄" omits "t_b feasible" (the supplement includes it). The row for Thm. 2 / Prop. 8 lists Condition S, but Algorithm 1 never checks S or Prop. 8's slope condition.
- Main l.414 says Γ "needs neither Condition C nor S". True for the inequality, but t_b's existence and uniqueness, and the Brent computation, rely on the monotonicity proved under Condition C.
- Main Prop. 8 lists "Conditions C and L"; L is implied by C, so it is redundant.
- Theorem 2's t* is not used by Method 3 (l.485 uses t_b). The contribution list (l.127–129) and the conclusion imply that the construction "uses" the optimal-split results.
- "Certified" / "certificate-aware" in the title and Sec. VI versus "(iv) numerically verified … not a formal proof" (l.517–519). p* is a closed-form rational function of π, so exact rational-arithmetic verification is cheap. Either do it or replace "certified" with "verified".
- Some numbers in the text are typed rather than macro-generated, contrary to the stated provenance discipline: 8.1×10⁻⁶, 1.1×10⁻⁴ and 6.5×10⁻³ (l.613–614), 1.7×10⁻⁹ (l.690), "13 of" (l.703; \ndevEmptyNonPosN exists), and "up to 10⁻⁴" (l.745). They currently agree with tab_main.tex.
- Fig. 4 was produced by a superseded pipeline.

## Overclaims, and claims stated as proven that are only numerical

- Abstract: "applied only where its premises are verified" (see item 10 above).
- Supp. Remark after Thm. 1: "Neither statement follows from the general principles alone" (see Q2).
- "(ii) Proved for exactly-k mechanisms: … the transfer of Γ" (see item 9 above).
- "Certified mechanism": the checks are floating point.
- "Γ … computed from closed forms": the code uses a grid.
- Abstract and conclusion: "matches a numerical optimizer to within 1.2·10⁻⁴". The reference is not optimal; Method 3 sometimes exceeds it.
- "Condition C … evaluating it is a proof for that environment" in exact arithmetic, but it is evaluated in floating point. The slack is large (≥ 0.36), so this is fine, but say so in the main text as the supplement does.
- "Realizability … where it binds (small N, 𝓑 = ∅)": it binds always when both groups are slack (see Q6).
- Intro l.102–103: "lets a scheme sell batteries that are likely to recharge". The optimal conditioning at a_max sets π₁ = 0: it *holds* generating batteries so that they charge, and sells the others. The sentence misdescribes the mechanism.

## Notation inconsistencies

- **p_g** is both the generation probability (y_i ∼ Bern(p_g)) and the group temptation p_g(s_g, a_g) (Props. 1, 4). This is the worst clash.
- **ρ_z** (prices) versus **ρ** (the coupling ratio).
- **Δ** (deviation gain) versus **Δ** (cost heterogeneity, d_{L,H} = 0.10 ∓ Δ).
- **t**: the split, the LP slack ("min t", "t* ≤ 10⁻⁷", Algorithm l.492), and t* the optimal split. "t*" is used for both the LP value and the optimal split.
- **τ**: the types τ ∈ {L0, L1, H0, H1} versus the crossings τ_L, τ_H.
- **ε**: the margin (Algorithm 1) versus **ε** = e|_{γ=1} (Lemma 3). The \epsilon / \varepsilon distinction is not enough. The code also names χ "kappa", clashing with price impact κ.
- **𝒯** (feasible interval) versus **T*** (envelope domain).
- **a_g** (charge probability) versus **a_i** (actions).
- **H** (group) versus **H_g(·)** (remainder), giving "H_H".
- c_I subscripts mix orders: c₁₁H is (x, z, rec), c₀₁₁S is (x, z, y, rec).
- Main Prop. 1: "w_g, p_g depend only on the environment" drops the "(s_g, a_g)" argument.
- Condition 1 carries primes (C1′, C2′) that refer to unprimed conditions from earlier work, which are not in the paper.

## Other modelling remarks (minor)

- An empty battery with y = 1 that sells must buy energy at c_b rather than sell its own generation. This is odd given (A5).
- Only unilateral deviations are considered (A1); coalitional deviations are ignored.
- Welfare is the long-run average, while battery incentives are discounted. χ comes entirely from this mismatch, and the choice is not motivated.
- Placeholders remain: author block, funding statement, repository URL, and "Manuscript draft".

---

## Major issues

1. **The hidden-state friction is an artefact of the memoryless class.** Under (A4) and public y, x is known to an operator with memory after the first sale. Justify the class institutionally or change the dynamics (Q7). *Scientific / modelling.*
2. **Practical significance is negligible.** Γ and the split effects are about 10⁻⁵. The split theory adds about 0.05 percentage points over Method 1. The advantage reverses on real PV data (Q3, Q4, Q7). *Scientific.*
3. **The relaxed-versus-realizable gap is structural.** Prop. 8(a) optima are never realizable, every 𝓑 = ∅ design is repaired, and no bound survives repair. The reference solve_F is unverified, and an exact U_𝓕 at fixed t is computable (Q6). *Fixable with work.*
4. **Theorem 1's first-order content is a binding-IC / externality identity.** Novelty is limited to the χ² remainder (Q2). Theorem 2 is unused by the algorithm (Q5). *Text and contribution reframing.*
5. **Market-design question is underspecified.** Prices, k, participation and enforceability are exogenous. There is no value-of-enforcement result and no comparison with price-, auction- or report-based allocation (Q9). *Fixable only by substantial new content.*
6. **Algorithm 1 and the abstract claim premise verification** that is not performed: Prop. 8's slope condition and Condition S are never checked. The Γ transfer is listed as proved but has unbounded terms. *Fixable.*
7. **Venue compliance:** T-EMPR forbids supplements, and the paper relies on one. *Fixable in format only.*

## Minor issues

- Proof gaps 1–8 above (support of information sets; Prop. 7(b) binding-temptation argument; 𝓑̄ ∩ 𝒯 ≠ ∅; θ > 0; double meaning of a_hi; T* not intersected with [t_lo, t_hi]; existence of t_b; Prop. 4 stated for p_g rather than p^lim).
- Notation clashes (list above), especially p_g, ε, t* and τ.
- Typed numbers that bypass numbers.tex. Fig. 4 from the superseded pipeline.
- Deep Sets baseline not comparable; remove or retrain.
- γ and period length unexplained. Constructed mechanisms not tested at unequal sizes or other γ.
- The two-group restriction is unnecessary for Thm. 1, Prop. 7 and Cor. 1; generalize.
- Code/text drift: double margin; grid Γ; grid fallback for t_b; references in code comments to "Corollary 6", "Proposition 11" and "Lemma 3" that do not match the manuscript numbering.
- Intro misdescribes the direction of y-conditioning (l.102–103).
- Placeholders (authors, funding, URL, markboth).

## Recommendation

- **IEEE T-EMPR: Reject** (out of scope under the "analysis/optimization technique … incidental" clause; relies on a prohibited supplement). A desk reject is likely.
- **IEEE TCNS: Reject in current form** (weak fit: no network structure; limited and quantitatively negligible analytical contribution; modelling issue 1). A resubmission could be considered at major-revision level if:
  - recast as G-group population control with a closed-form value-of-enforcement result;
  - including a justified information structure;
  - with an exact realizable-set analysis or asymptotics.
