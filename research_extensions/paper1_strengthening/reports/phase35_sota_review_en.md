# Related-work / state-of-the-art review for Paper 1
## Enforcement-constrained (approximately obedient) mediated SELL/HOLD recommendations for DERs under an exactly-k export cap

Compiled 2026-11-06. Purpose: find overlaps, not argue for novelty. Every entry in the bibliography (Section 5) was located online during this review, and its title, authors, venue and year were checked against a publisher, index or arXiv record. Where only part of a record was confirmed (for example the DOI), the entry says so. **UNVERIFIED** means I did not find a record that confirms the item.

Levels of reading:
- **Full text read:** Parrado-Duque et al. (2025), the mandatory paper; the PDF was extracted and read end to end. Koumpis et al. (2026), arXiv; the abstract, contribution list and Theorems 1–3 were read.
- **Abstract or index record read:** everything else. My descriptions of the canonical works also draw on standard knowledge of them; where a claim goes beyond the abstract, I say so.

---

## 0. Mandatory paper: Parrado-Duque et al. (2025), read in full

**Citation.** A. Parrado-Duque, N. Henao, S. Kelouwani, K. Agbossou, J. C. Oviedo-Cepeda, "Penalty mechanism in transactive energy: A mechanism design approach for day-ahead markets," *Energy Strategy Reviews* 59 (2025) 101712. DOI: 10.1016/j.esr.2025.101712. Open access, CC BY 4.0. Received 9 July 2024, accepted 8 April 2025. Affiliations: Université du Québec à Trois-Rivières and Hydro-Québec IREQ.

**Model.**
- A DSO runs a day-ahead demand-response (DR) program with residential agents (RAs). Each RA is a home with electric baseboard heating and a stochastic fixed load.
- Each RA solves a convex stochastic program. It chooses its true consumption *e* and a **report ê**, given a price π (flat, or dynamic with π* = λ·Σê, so reports move the price) and a penalty weight α.
- The thermal-comfort term uses a state-space dwelling model.
- The interaction is **one-shot**: one negotiation round, then settlement.
- Private information is the agent's consumption plan and preferences, and the agent reports a single quantity.
- There is no storage state of charge, no Markov state, no repeated incentive analysis, no recommendation or mediator, and no cardinality or export cap.

**Incentive notion.**
- IC is defined as C(e) < C(e′) (truthful cost below misreport cost) and operationalised as **"the minimiser of the RA's own cost has ê = e."**
- The test is the first-order condition ∂C/∂ê = 0 ⇒ ê = e. The paper calls this "strategy-proof" or "IC".
- **The notion is exact; there is no ε-IC or tolerance.**

**What the penalty does.** The paper compares five self-enforcing payment rules taken from the literature (its Table 2):
- C1 = πe: no penalty.
- C2 = πe + α(e − ê): linear penalty.
- C3 = −π(e − α(ê − e)): linear penalty.
- C4 = πê + α(e − ê)²: billed on the report, with a quadratic penalty.
- C5 = πe + α(e − ê)²: billed on actual consumption, with a quadratic penalty. This is the paper's proposal.

The findings for each rule:
- C2 and C3 induce extreme misreporting.
- C4 gives ê = e + π/(2α), so it is truthful only as α → ∞. This is the one place where penalty size controls the residual misreport. It is an *asymptotic* statement, not a design bound.
- C5 is truthful for *every* α > 0.
- The non-differentiable penalty C6 = πe + α|e − ê| is also argued, graphically, to be truthful.

So the penalty serves as a *truth-inducing scoring term* that makes the report payoff-irrelevant except through the penalty. Its size does not bound a deviation gain.

**What is guaranteed.**
- The claims are analytical first-order-condition statements, plus simulation checks of the following:
  - IC: truthful reporting is optimal under C5;
  - ex-ante individual rationality (IR): the dynamic-price program beats the flat price;
  - ex-ante efficiency, measured by Price of Anarchy and Price of Deception;
  - budget balance (BB) at settlement: weak BB under the flat price; BB violated under the dynamic price for α = 5 and α = 10.
- There are no theorems beyond the first-order-condition table.

**Evaluation method.**
- Two houses and real three-month winter consumption data, with uncertainty modelled by Prophet-fitted densities.
- Monte Carlo with W = 100 scenarios.
- α ∈ {5, 10, 100} ¢/kWh², a flat price of 7.3 ¢/kWh and a literature dynamic price.
- Metrics are IR, PoA, PoD and BB.
- No data sharing ("The authors do not have permission to share data").

**Overlap with Paper 1.**
1. Both use a penalty or enforcement instrument to make DER behaviour incentive-compatible in a DSO or aggregator market, and both frame this as mechanism design for transactive energy. Paper 1 should cite it as the closest *energy-policy* framing of "penalty ⇒ IC".
2. Both treat the penalty as the operator's policy lever, with the stated aim of preventing strategic behaviour.
3. Both are welfare-motivated and give practical recommendations to operators.

**Differences, in detail.**

| Dimension | Parrado-Duque et al. 2025 | Paper 1 |
|---|---|---|
| Strategic action | Misreport a quantity ê (adverse selection on reports) | Disobey a binary SELL/HOLD recommendation (obedience / moral hazard on actions); the private x is never reported |
| Mechanism class | Payment rule (price + deviation penalty), no allocation | Mediated, randomised allocation of exactly k SELL slots, plus a penalty bound p̄ |
| Dynamics | One-shot day-ahead plus settlement | Infinite-horizon, discounted; Markov price; private battery state; one-shot-deviation obedience against the compliant continuation value |
| IC notion | Exact (minimiser has ê = e) | Approximate: max deviation gain p* ≤ p̄, with p̄ read as the enforceable penalty |
| Role of penalty size | C5 is truthful for every α > 0, so the size only affects IR and BB; under C4 the residual misreport shrinks as α → ∞ | Penalty size p̄ is the binding constraint that shapes the optimal mechanism; welfare as a function of p̄ is the object of study |
| Coupling constraint | None (no cap) | Exactly-k export cap, handled by Border-type feasibility and dependent rounding |
| Heterogeneity | Two houses, illustrative | Two groups (d_g, p_g); balanced allocation of slack across groups |
| Guarantees | First-order-condition IC table plus simulation of IR, PoA, PoD and BB | Closed-form conditioning rule; balanced-enforcement rule reaching ≥ 99.8% of the numerical optimum |
| Evaluation | 2 houses, 100 Monte Carlo scenarios | Parametric numerical study |

**Bottom line.** This paper does *not* already cover Paper 1's main ideas: approximate obedience with a tolerance p̄ set by the penalty, mediated recommendations under a cardinality cap, private dynamic battery state, and slack allocation across groups. It is nonetheless the natural anchor for the energy-policy claim that "IC must be checked when penalties are used". Paper 1 should not claim to be the first to link penalties and IC in transactive energy: Parrado-Duque et al. (2025), Ghorani et al. (2019, cited therein) and Koumpis et al. (2026) already do so.

---

## 1. Comparison table

Columns: assumptions (static or dynamic, private state, information); incentive concept; what is guaranteed; evaluation; design method; market significance. The legend lists the abbreviations.

| # | Work | Assumptions | Incentive concept | Guarantee | Evaluation | Design method | Market significance |
|---|---|---|---|---|---|---|---|
| A1 | Bergemann & Välimäki 2010, dynamic pivot | Dynamic, private Markov types, quasilinear, transfers | Periodic ex-post IC, participation | Efficiency with IC and IR after every history | Theory | VCG-like dynamic transfers | Canonical dynamic MD |
| A2 | Athey & Segal 2013 | Dynamic, private types, transfers | BIC, budget balance; self-enforcing for patient agents | Efficient, BB, BIC; self-enforcing (repeated-game punishments) with an ergodic finite Markov chain | Theory | Team-transfer construction | Self-enforcement without external penalties, a close conceptual relative |
| A3 | Pavan, Segal & Toikka 2014 | Dynamic, private evolving types, transfers | PBE-implementable BIC | Envelope formula, dynamic virtual surplus, revenue equivalence | Theory | First-order approach | Revenue-optimal dynamic MD |
| A4 | Ely 2017, "Beeps" | Dynamic, principal observes a Markov process, one agent | Dynamic obedience (persuasion) | Optimal dynamic disclosure | Theory | Recursive / belief-based | Dynamic information design |
| A5 | Renault, Solan & Vieille 2017 | Markov state, advisor with commitment, myopic DM | Obedience | Greedy disclosure optimal in many, not all, cases | Theory | Belief MDP | Dynamic persuasion with a Markov chain, the same state structure as Paper 1's z |
| A6 | Makris & Renou 2023 | Multistage games with incomplete information | Sequential BCE (obedience at every history) | Revelation principle for multistage information design | Theory | Recommendation-based | Foundation for "recommendations w.l.o.g." in dynamic settings |
| A7 | Sezer 2026, arXiv, "Markov Information Processes" | Controlled persistent Markov state, far-sighted agents | Markov BCE: obedience with a continuation-value term | Recommendations w.l.o.g.; recursive solution; notes that rent can be deterred by **slack in obedience** | Theory, LQG, numerics | Recursive over promised utilities | Very close to Paper 1's "dynamic obedience with continuation value" |
| A8 | Sun & Nayyar 2026, arXiv | Finite-horizon jointly controlled MDP, 2 agents | Sequentially rational obedience | Optimal recommendation via backward-induction LPs | Algorithmic | Family of LPs | Dynamic recommendation LPs |
| B1 | Aumann 1974; Myerson 1982; Forges 1986; Myerson 1986 | Static (Aumann) and multistage with communication (Forges, Myerson) | CE, communication equilibrium, IC direct coordination mechanisms | Revelation principle for mediated recommendations | Theory | LP over recommendation distributions | Foundation of Paper 1's obedience LP |
| B2 | Bergemann & Morris 2016, 2019 | Static incomplete-information games | BCE, obedience | Characterisation of all information structures | Theory | LP | Standard obedience language |
| B3 | Kremer, Mansour & Perry 2014; Mansour, Slivkins & Syrgkanis 2020 | Sequential agents; planner recommends; Bayesian | BIC recommendations | Optimal disclosure; IC bandit with near-optimal regret | Theory | Recommendation policy, black-box reduction | IC recommender systems |
| B4 | Anunrojwong, Iyer & Manshadi 2023 | Congested service, two need types, capacity | Obedience in persuasion | Pareto-optimal signalling; sometimes reaches first-best admission | Theory | LP / structural | **Capacity-constrained recommendations across two types**, a close structural analogue |
| B5 | Das, Kamenica & Mirka 2017; Tavafoghi & Teneketzis 2017; Wu, Amin & Ozdaglar 2021 | Routing / congestion games with an uncertain state | Obedience / BNE | Information design reduces congestion; value of information by population size | Theory | Signal design | Mediators in congestion |
| B6 | Zhang, Farina, Sandholm et al. 2024 (EC), steering | Repeated games, no-regret learners | (B)CE implemented with **payments** | Mediator can steer to any BCE; budget conditions | Theory + experiments | Payment schedule | Mediator plus payments to sustain obedience, conceptually close |
| B7 | Monderer & Tennenholtz 2004, k-implementation | Static normal-form | Dominance via promised payments | Minimal payment k needed to implement a desired outcome | Theory, complexity | Payment design | "Cost of enforcement" as a design quantity |
| C1 | Ben-Porath, Dekel & Lipman 2014; Mylovanov & Zapechelnyuk 2017; Li 2020 | Static allocation without money, verification, **limited penalties** | BIC under bounded punishment | Optimal mechanisms: favoured-agent, shortlisting, thresholds | Theory | Reduced-form / interim | **Closest economic theory to "IC constraint whose violation a bounded penalty must cover"** |
| C2 | Achim & Knoepfle 2024, relational enforcement | Dynamic, costly inspections, fines | Obedience / compliance under relational enforcement | Deterministic inspection cycles; fines during self-reported non-compliance | Theory | Recursive | Enforcement with fines in a dynamic principal–agent setting |
| C3 | Koumpis, Kar, Tassiulas & Zampetakis 2026, arXiv | Two-stage DA/RT market, prosumers, Bayesian | **ε-BIC**; penalty strength μ controls the residual gain ‖w_i‖²/(2μ) | Theorem 3: misreport gain ≤ ε(\|I\|) + ‖w_i‖²/(2μ) | Synthetic + ENTSO-E data | Leave-one-out contrastive scoring-rule penalty | **Closest energy paper to "approximate IC whose tolerance is set by penalty size"** |
| C4 | Parrado-Duque et al. 2025 (Section 0) | One-shot DA DR, reports | Exact IC (first-order condition) | C5 truthful for every α | 2 houses, Monte Carlo | Compare payment rules | Mandatory comparison |
| C5 | Balcan, Sandholm & Vitercik, arXiv 1902.09413 | Static auctions | γ-/ε-IC (approximate IC) | Sample-based estimate of the maximal misreport gain | Theory + experiments | Learning-theoretic covers | p* as a measured design quantity is standard in approximate-IC work |
| D1 | Muthirayan, Kalathil, Poolla & Varaiya 2020 | Static DR, self-reported baseline | DSIC | Truthful baseline reporting; meets target; near-optimal cost | Theory + simulation | Payment rule | IC DR |
| D2 | Satchidanandan & Dahleh 2022 (TSG); arXiv 2203.10206 | Two-stage, repeated stochastic; EV storage fleet | DSIC (non-bankrupting) | Truthful, welfare-maximising | Theory | Two-stage payments | IC storage markets |
| D3 | Huang, Mu & Chen 2025, arXiv | Stackelberg Markov game; **private storage levels** | Private Markovian equilibrium (not IC/CE) | Existence of pure equilibrium; polynomial-time computation | Simulation, ≤ 50 users | Pricing optimisation | Only work found with an explicitly **private SoC state** in an aggregator game |
| D4 | Alahmed, Cavraro, Bernstein & Tong 2023 (Allerton) | Energy community under DSO operating envelopes (export/import limits) | Incentive alignment (decentralised optimum = welfare optimum), coalition stability | Welfare-maximising community pricing | Numerics | Pricing | Export caps plus incentives |
| D5 | Gebbran et al. 2021; fair DOE preprints 2026 | OPF with export limits / curtailment | None (fairness metrics) | Equitable curtailment | OPF simulations | Distributed OPF | Fair allocation of export headroom, no incentive analysis |
| D6 | Aïd, Kowli & Kulkarni 2025 (Econ. Bull.) | Two-step DR, operator signals | Bayesian persuasion (sender IC) | Truthful when price equals marginal cost; withholding otherwise | Theory | Persuasion | Only information-design DR paper found |
| D7 | Tsaousoglou, Giraldo & Paterakis 2022 (RSER) | Survey of local electricity markets | Various | — | Review | — | Context |
| E1 | Myerson 1982; Conitzer & Sandholm 2002; Zhang & Conitzer 2021; Papadimitriou & Roughgarden 2008 | Static / dynamic | IC or obedience constraints as linear constraints | LP formulations; tractability of randomised mechanisms; hardness for long horizons | Theory, algorithms | LP | "Obedience-constrained LP" is standard |
| F1 | Border 1991; Che, Kim & Mierendorff 2013; Alaei et al. 2019; Cai, Daskalakis & Weinberg 2012; Dughmi, Kempe & Qiang 2019 | Static, interim rules | — | Interim feasibility (polymatroid / network flow, with ceiling and floor); implementation by randomising over ordered or greedy mechanisms or dice | Theory, algorithms | LP, separation, rounding | Paper 1's realizability LP for an exactly-k cap is a special case of these |
| F2 | Srinivasan 2001; Gandhi et al. 2006; Budish, Che, Kojima & Milgrom 2013; Madow 1949 | — | — | Sampling fixed-size 0/1 vectors with given marginals (level-sets); bihierarchy decomposition; systematic sampling | Theory | Dependent rounding | Paper 1's "systematic rounding" is a known primitive |

Legend: MD = mechanism design; IC = incentive compatibility; DSIC = dominant-strategy IC; BIC = Bayesian IC; ε-BIC = approximate BIC; IR = individual rationality; BB = budget balance; CE = correlated equilibrium; BCE = Bayes correlated equilibrium; DR = demand response; DA/RT = day-ahead / real-time; DM = decision maker; DSO = distribution system operator; SoC = state of charge; OPF = optimal power flow; DOE = dynamic operating envelope; PBE = perfect Bayesian equilibrium; BNE = Bayes–Nash equilibrium; MDP = Markov decision process; LQG = linear–quadratic–Gaussian.

---

## 2. Explicit overlaps (where prior work already does the same or nearly the same)

1. **Recommendations without loss of generality, and obedience constraints as an LP.** This is fully standard: Aumann 1974, Myerson 1982 and 1986, Forges 1986, and Bergemann & Morris 2016 and 2019. The dynamic version, with obedience against a continuation value, is in Makris & Renou 2023 (multistage), in Sezer 2026 (controlled Markov state, with a continuation-value term in obedience) and in Sun & Nayyar 2026 (backward-induction LPs). Paper 1's one-shot-deviation obedience against the compliant continuation value is a direct instance of this. **Do not present the obedience formulation as new.**
2. **Approximate obedience or IC, with the tolerance tied to a penalty.**
   - ε-CE and ε-EFCE are standard in the computational literature.
   - ε-IC measured as the maximal deviation gain p* is standard: Balcan, Sandholm & Vitercik.
   - In energy specifically, Koumpis et al. 2026 bound the misreport gain by ε(|I|) + ‖w‖²/(2μ), where μ is the penalty strength the market operator chooses. This is very close in spirit to "p* ≤ p̄ with p̄ set by penalty size". The differences are that Koumpis et al. address misreporting rather than disobedience, and use a two-stage rather than a Markov model.
   - Sezer 2026 notes that rents "can only be deterred by adding slack to obedience".
   - Monderer & Tennenholtz 2004 (k-implementation) and Zhang et al. 2024 (steering with payments) treat the payment or penalty needed to sustain a desired (correlated) profile as a design quantity.
   - The limited-penalties literature (Mylovanov & Zapechelnyuk 2017; Li 2020) designs optimal allocation when the maximal punishment is bounded. This is the economic-theory counterpart of "the penalty must cover the deviation gain".
3. **Penalty-based IC in transactive energy.** Parrado-Duque et al. 2025, Ghorani et al. 2019 (cited therein), Muthirayan et al. 2020, Satchidanandan & Dahleh 2022 and Koumpis et al. 2026 all use penalties or payments for IC in DER or DR markets.
4. **Capacity-constrained recommendations across two types.** Anunrojwong, Iyer & Manshadi 2023 recommend a scarce service to two need types under obedience. Structurally this is close to "k SELL slots, two groups, obedience".
5. **Reduced-form feasibility for k-unit constraints and implementation by dependent rounding.**
   - Border 1991, Che, Kim & Mierendorff 2013 (ceiling and floor, hence exactly-k), and Alaei et al. 2019 (polymatroid feasibility plus a randomised rounding routine) already provide the realizability LP.
   - Srinivasan 2001 and Gandhi et al. 2006 (level-set and dependent rounding), Budish et al. 2013 (bihierarchy) and Madow-type systematic sampling already provide the implementation.
   - Paper 1 uses these; it does not contribute to them.
6. **Export caps as allocation constraints.** Operating-envelope and fair-curtailment work (Alahmed et al. 2023; Gebbran et al. 2021; 2026 fair-DOE preprints) treats how to share export headroom, but without obedience or incentive constraints.
7. **Private storage state in aggregator games.** Huang, Mu & Chen 2025 explicitly model a private storage level, but use an equilibrium notion that is neither CE nor IC.

---

## 3. What we did not find (phrased cautiously, with the queries used)

Subject to the limits of web search (no access to IEEE Xplore or Scopus full-text search; abstract-level reading), **we did not find** a paper that combines all of the following:
- (a) mediated private SELL/HOLD recommendations to DERs or batteries;
- (b) obedience under a *private, dynamic battery state* that the recommendation cannot condition on;
- (c) an *exactly-k* (or at-most-k) export cap enforced by a randomised mechanism whose realizability is checked via a Border-type LP;
- (d) relaxation of exact obedience to a deviation-gain bound p̄ interpreted as an external enforcement penalty;
- (e) a rule for allocating the capped slots across heterogeneous groups so that the binding temptations are equalised.

Each component on its own has close precedents (Section 2). Any novelty claim should therefore be framed as the *combination*, or as the application to DER export coordination. It should not be framed as a new concept.

We also did not find:
- a correlated-equilibrium or mediator formulation of DER export or storage coordination in IEEE-style energy journals; the only CE-in-microgrid hit was a correlated-Q-learning paper (Zhou & Erol-Kantarci, arXiv 2103.04154), which is not a mechanism design paper;
- an explicit "balanced enforcement" or "equal temptation across groups" rule under that or a similar name.

**Search queries used (WebSearch, November 2026):**
- "Penalty mechanism in transactive energy" mechanism design day-ahead markets Energy Strategy Reviews 2025
- Koumpis leave-one-out penalty incentive compatibility two-stage energy markets prosumers arXiv
- correlated equilibrium recommendation mechanism demand response energy storage aggregator obedience mediator (extended)
- Bayesian persuasion information design electricity demand response prosumers signaling (extended)
- dynamic operating envelopes export limit fairness allocation distributed energy resources incentive compatible (extended)
- "correlated equilibrium" smart grid energy trading mediator recommendation "demand side management" IEEE
- mechanism design home batteries aggregator private state of charge incentive compatible dispatch (extended)
- aggregator dispatch signal compliance residential batteries strategic deviation penalty "incentive compatible" virtual power plant (extended)
- "approximately incentive compatible" OR "epsilon-incentive compatible" demand response prosumer mechanism electricity
- approximate obedience "epsilon-correlated equilibrium" mediator penalty enforcement recommendation dynamic (extended)
- information design obedience constraint relaxed with fines OR penalties "costly enforcement" recommendation planner (extended)
- dynamic information design agents with private Markov state recommendations obedience "one-shot deviation" mediator stochastic game correlated equilibrium (extended)
- exactly k winners interim allocation feasibility Border capacity "dependent rounding" implementation randomized mechanism energy
- Bayesian persuasion "multiple receivers" capacity constraint "exactly k" OR "at most k" private signals selection
- fair PV export curtailment allocation among prosumers fairness distribution network
- ride-hailing information design drivers recommendation obedience "incentive compatible" repositioning dispatch signaling
- plus title or DOI lookups for each canonical reference in Section 5.

**Recommended before submission:** run the same queries in IEEE Xplore, Scopus and Google Scholar. Also check forward citations of Parrado-Duque 2025, Koumpis 2026, Anunrojwong et al. 2023 and Sezer 2026, and search the terms "obedience" + "battery", "correlated equilibrium" + "export limit", and "information design" + "virtual power plant".

---

## 4. Frank assessment: is "balanced enforcement" known under another name?

**Short answer.** Very probably yes, as a consequence of standard KKT reasoning, even if not under this name in this application. A referee in economics or operations research is likely to read it as "complementary slackness with both incentive constraints binding", or as "equalise the shadow value of the shared resource across groups". Paper 1 should present it as an *interpretable characterisation* (and a near-optimal heuristic), not as a new principle.

**Closest analogues:**
1. **Complementary slackness / "all IC constraints bind at the optimum".** In the problem of maximising welfare subject to per-group obedience g_L ≤ p̄ and g_H ≤ p̄ and a shared cap k_L + k_H = k, suppose welfare rises with each group's y-conditioning, and conditioning raises that group's temptation. Then at the optimum each group's obedience constraint binds unless the cap makes it slack. "No group keeps unused enforcement slack" is exactly the statement that both multipliers are positive. The analogy is the textbook result that local downward IC constraints bind in optimal screening (Myerson 1981 style), and Myerson's (1982) LP treatment of coordination mechanisms.
2. **Equalising Lagrange multipliers / shadow prices of a shared resource (equimarginal principle).** Allocating a common budget (here the k slots) across sub-problems so that marginal value per unit is equal is the equimarginal principle, also called dual decomposition. Water-filling is its best-known closed-form instance. The rule "equalise maximal temptations" differs slightly: it equalises the *constraint level*, not the marginal value. It coincides with the equimarginal condition when the welfare gain per unit of p̄ is equal across groups, or when the optimum sits at the corner where both constraints just bind. **The ≥ 99.8% (not 100%) figure suggests that the true optimum equalises marginal values, and that equal temptation is a close proxy.** Paper 1 should say so explicitly.
3. **Minimax or bottleneck ("equalizer") allocation.** Equalising the worst-case deviation gain across groups is the min–max allocation of a common resource. It parallels equalizer rules in games and Rawlsian / max–min fair allocation, as in the fair operating-envelope and curtailment literature, where envelopes are equalised across customers.
4. **Limited-penalty mechanism design.** In Mylovanov & Zapechelnyuk 2017 and Li 2020, the optimal mechanism makes the bounded-penalty IC constraint bind for the relevant types (threshold and shortlisting structures). This is the same "use up the enforcement budget" logic.
5. **Payment-minimal implementation (k-implementation; steering budgets).** Minimising the total enforcement payment needed to sustain a target profile naturally spreads it so that no agent receives more than its temptation.
6. **Ramsey-type and inverse-elasticity rules.** These are the classical "equalise the marginal distortion per unit of the scarce instrument" rules. They are a looser analogue.

**Recommendation.** Rename or reframe the result as, for example, "equal-temptation allocation (both obedience constraints bind)". Prove or state the KKT conditions that justify it. Report the gap to the equimarginal optimum (the 0.2%). Cite KKT / equimarginal and limited-penalty mechanism design as antecedents. Present it as an interpretable operating rule for regulators, which is a legitimate contribution for IEEE TEMPR, rather than as a new principle.

---

## 5. Bibliography

### Mandatory and energy
1. A. Parrado-Duque, N. Henao, S. Kelouwani, K. Agbossou, J. C. Oviedo-Cepeda, "Penalty mechanism in transactive energy: A mechanism design approach for day-ahead markets," *Energy Strategy Reviews* 59 (2025) 101712. https://doi.org/10.1016/j.esr.2025.101712. Verified; full text read via https://depot-e.uqtr.ca/12209/.
2. N. Koumpis, K. Kar, L. Tassiulas, M. Zampetakis, "Restoring Incentive Compatibility in Two-Stage Energy Markets with Prosumers," arXiv:2606.25910, June 2026. https://arxiv.org/abs/2606.25910. Verified; preprint, not peer-reviewed.
3. R. Ghorani, M. Fotuhi-Firuzabad, M. Moeini-Aghtaie, "Main challenges of implementing penalty mechanisms in transactive electricity markets," *IEEE Trans. Power Syst.* 34(5) (2019) 3954–3956. https://doi.org/10.1109/TPWRS.2019.2908587. Verified only via the reference list of item 1; not looked up independently.
4. D. Muthirayan, D. Kalathil, K. Poolla, P. Varaiya, "Mechanism Design for Demand Response Programs," *IEEE Trans. Smart Grid* 11(1) (2020). https://doi.org/10.1109/TSG.2019.2917396; arXiv:1712.07742. Verified.
5. B. Satchidanandan, M. A. Dahleh, "An Efficient and Incentive-Compatible Mechanism for Energy Storage Markets," *IEEE Trans. Smart Grid* 13(3) (2022). arXiv:2012.11540. Venue verified via dblp/MIT; DOI not confirmed.
6. B. Satchidanandan, M. A. Dahleh, "Incentive Compatibility in Two-Stage Repeated Stochastic Games," arXiv:2203.10206. https://arxiv.org/abs/2203.10206. Verified as a preprint.
7. S. Huang, Y. Mu, G. Chen, "Private Markovian Equilibrium in Stackelberg Markov Games for Smart Grid Demand Response," arXiv:2509.12225, 2025. https://arxiv.org/abs/2509.12225. Verified; preprint.
8. A. S. Alahmed, G. Cavraro, A. Bernstein, L. Tong, "Operating-Envelopes-Aware Decentralized Welfare Maximization for Energy Communities," Allerton 2023. https://doi.org/10.1109/Allerton58177.2023.10313459. Verified.
9. D. Gebbran, S. Mhanna, Y. Ma, A. C. Chapman, G. Verbič, "Fair coordination of distributed energy resources with Volt-Var control and PV curtailment," *Applied Energy* 286 (2021). https://doi.org/10.1016/j.apenergy.2021.116546. Verified.
10. "Fair Dynamic Operating Envelopes using Distributed Multi-Period Optimal Power Flow and Jain Index for Active Distribution Networks," arXiv:2608.23444, 2026. https://arxiv.org/abs/2608.23444. Title and ID verified; authors not recorded.
11. R. Aïd, A. Kowli, A. A. Kulkarni, "Signalling for electricity demand response: When is truth telling optimal?," *Economics Bulletin* 45(4) (2025) 1850–1859; arXiv:2302.12770. Verified via RePEc.
12. G. Tsaousoglou, J. S. Giraldo, N. G. Paterakis, "Market Mechanisms for Local Electricity Markets: A review of models, solution concepts and algorithmic techniques," *Renew. Sustain. Energy Rev.* 156 (2022). https://doi.org/10.1016/j.rser.2021.111890. Verified.

### Dynamic mechanism and information design
13. D. Bergemann, J. Välimäki, "The Dynamic Pivot Mechanism," *Econometrica* 78(2) (2010) 771–789. https://doi.org/10.3982/ECTA7260. Verified.
14. S. Athey, I. Segal, "An Efficient Dynamic Mechanism," *Econometrica* 81(6) (2013) 2463–2485. https://doi.org/10.3982/ECTA6995. Verified.
15. A. Pavan, I. Segal, J. Toikka, "Dynamic Mechanism Design: A Myersonian Approach," *Econometrica* 82(2) (2014) 601–653. https://doi.org/10.3982/ECTA10269. Verified.
16. J. C. Ely, "Beeps," *American Economic Review* 107(1) (2017) 31–53. https://doi.org/10.1257/aer.20150218. Verified.
17. J. Renault, E. Solan, N. Vieille, "Optimal dynamic information provision," *Games and Economic Behavior* 104 (2017) 329–349. https://doi.org/10.1016/j.geb.2017.04.010. Verified via EconPapers.
18. M. Makris, L. Renou, "Information design in multistage games," *Theoretical Economics* 18(4) (2023) 1475–1509. https://doi.org/10.3982/TE4769. Verified.
19. F. Sezer, "Markov Information Processes," arXiv:2607.04308, July 2026. https://arxiv.org/abs/2607.04308. Verified; preprint.
20. R. Sun, A. Nayyar, "Action Recommendations for Sequentially Rational Strategic Agents," arXiv:2605.09785, May 2026. https://arxiv.org/abs/2605.09785. Verified; preprint.
21. T. Zhang, Q. Zhu, "Informational Design of Dynamic Multi-Agent System," arXiv:2105.03052, 2021. Verified; preprint.
22. E. Kamenica, M. Gentzkow, "Bayesian Persuasion," *American Economic Review* 101(6) (2011) 2590–2615. https://doi.org/10.1257/aer.101.6.2590. Verified.

### Mediated recommendation, correlated and communication equilibrium
23. R. J. Aumann, "Subjectivity and correlation in randomized strategies," *J. Math. Econ.* 1(1) (1974) 67–96. https://doi.org/10.1016/0304-4068(74)90037-8. Verified.
24. R. B. Myerson, "Optimal coordination mechanisms in generalized principal–agent problems," *J. Math. Econ.* 10(1) (1982) 67–81. https://doi.org/10.1016/0304-4068(82)90006-4. Verified.
25. F. Forges, "An Approach to Communication Equilibria," *Econometrica* 54(6) (1986) 1375–1385. https://www.jstor.org/stable/1914304. Verified; DOI presumed 10.2307/1914304, not checked.
26. R. B. Myerson, "Multistage Games with Communication," *Econometrica* 54(2) (1986) 323–358. https://www.jstor.org/stable/1913154. Verified.
27. D. Bergemann, S. Morris, "Bayes correlated equilibrium and the comparison of information structures in games," *Theoretical Economics* 11(2) (2016) 487–522. https://doi.org/10.3982/TE1808. Verified.
28. D. Bergemann, S. Morris, "Information Design: A Unified Perspective," *J. Econ. Lit.* 57(1) (2019) 44–95. https://doi.org/10.1257/jel.20181489. Verified.
29. I. Kremer, Y. Mansour, M. Perry, "Implementing the 'Wisdom of the Crowd'," *J. Political Economy* 122(5) (2014) 988–1012. https://doi.org/10.1086/676597. Verified.
30. Y. Mansour, A. Slivkins, V. Syrgkanis, "Bayesian Incentive-Compatible Bandit Exploration," *Operations Research* 68(4) (2020) 1132–1161. https://doi.org/10.1287/opre.2019.1949. Verified.
31. J. Anunrojwong, K. Iyer, V. Manshadi, "Information Design for Congested Social Services: Optimal Need-Based Persuasion," *Management Science* 69(7) (2023) 3778–3796. https://doi.org/10.1287/mnsc.2022.4548. Verified.
32. S. Das, E. Kamenica, R. Mirka, "Reducing congestion through information design," Allerton 2017, 1279–1284. https://doi.org/10.1109/ALLERTON.2017.8262884. Verified via Crossref.
33. H. Tavafoghi, D. Teneketzis, "Informational incentives for congestion games," Allerton 2017. Bibliographic listing only; DOI and pages not confirmed.
34. M. Wu, S. Amin, A. Ozdaglar, "Value of Information in Bayesian Routing Games," *Operations Research* 69(1) (2021) 148–163. https://doi.org/10.1287/opre.2020.1999. Verified.
35. B. H. Zhang, G. Farina, et al. (incl. T. Sandholm), "Steering No-Regret Learners to a Desired Equilibrium," ACM EC 2024; arXiv:2306.05221. Verified; full author list not recorded.
36. D. Monderer, M. Tennenholtz, "K-Implementation," *J. Artif. Intell. Res.* 21 (2004) 37–62. https://doi.org/10.1613/jair.1231. Verified.
37. C. H. Papadimitriou, T. Roughgarden, "Computing correlated equilibria in multi-player games," *J. ACM* 55(3) (2008) art. 14. https://doi.org/10.1145/1379759.1379762. Verified.

### Penalties, enforcement, approximate IC
38. E. Ben-Porath, E. Dekel, B. L. Lipman, "Optimal Allocation with Costly Verification," *American Economic Review* 104(12) (2014) 3779–3813. Verified; DOI presumed 10.1257/aer.104.12.3779, not checked.
39. T. Mylovanov, A. Zapechelnyuk, "Optimal Allocation with Ex Post Verification and Limited Penalties," *American Economic Review* 107(9) (2017) 2666–2694. https://doi.org/10.1257/aer.20140494. Verified.
40. Y. Li, "Mechanism design with costly verification and limited punishments," *J. Econ. Theory* 186 (2020) 105000. https://doi.org/10.1016/j.jet.2020.105000. Verified.
41. P. Achim, J. Knoepfle, "Relational enforcement," *Theoretical Economics* 19(2) (2024) 823–863. https://doi.org/10.3982/TE5183. Verified.
42. M.-F. Balcan, T. Sandholm, E. Vitercik, "Estimating Approximate Incentive Compatibility," arXiv:1902.09413 (v4, 2023). Verified as arXiv; conference or journal venue not confirmed.

### Incentive-constrained optimisation
43. V. Conitzer, T. Sandholm, "Complexity of Mechanism Design," UAI 2002, 103–110; arXiv:cs/0205075. Verified.
44. H. Zhang, V. Conitzer, "Automated Dynamic Mechanism Design," NeurIPS 2021; arXiv:2105.06008. Verified.

### Reduced forms and dependent rounding
45. K. C. Border, "Implementation of Reduced Form Auctions: A Geometric Approach," *Econometrica* 59(4) (1991) 1175–1187. https://doi.org/10.2307/2938181. Verified.
46. Y.-K. Che, J. Kim, K. Mierendorff, "Generalized Reduced-Form Auctions: A Network-Flow Approach," *Econometrica* 81(6) (2013) 2487–2520. https://doi.org/10.3982/ECTA11405. Verified.
47. S. Alaei, H. Fu, N. Haghpanah, J. Hartline, A. Malekian, "Efficient Computation of Optimal Auctions via Reduced Forms," *Math. Oper. Res.* 44(3) (2019) 1058–1086. https://doi.org/10.1287/moor.2018.0958; arXiv:1203.5099. Verified.
48. Y. Cai, C. Daskalakis, S. M. Weinberg, "Optimal Multi-Dimensional Mechanism Design: Reducing Revenue to Welfare Maximization," FOCS 2012, 130–139; arXiv:1207.5518. Verified; DOI not confirmed. The companion paper on constructive reduced forms is arXiv:1112.4572.
49. S. Dughmi, D. Kempe, R. Qiang, "Alea Iacta Est: Auctions, Persuasion, Interim Rules, and Dice," ITCS 2019; arXiv:1811.11417. Verified.
50. A. Srinivasan, "Distributions on level-sets with applications to approximation algorithms," FOCS 2001, 588–597. https://doi.org/10.1109/SFCS.2001.959935. Verified.
51. R. Gandhi, S. Khuller, S. Parthasarathy, A. Srinivasan, "Dependent rounding and its applications to approximation algorithms," *J. ACM* 53(3) (2006) 324–360. Verified; DOI presumed 10.1145/1147954.1147956, not checked.
52. E. Budish, Y.-K. Che, F. Kojima, P. Milgrom, "Designing Random Allocation Mechanisms: Theory and Applications," *American Economic Review* 103(2) (2013) 585–623. https://doi.org/10.1257/aer.103.2.585. Verified. The "bihierarchy" term comes from my knowledge of the paper and was not seen in the abstract.
53. W. G. Madow, "On the Theory of Systematic Sampling, II," *Ann. Math. Stat.* 20(3) (1949) 333–354. https://doi.org/10.1214/aoms/1177729988. Verified.

### UNVERIFIED or not identified
- "Gopalan" dependent rounding, as named in the brief: **UNVERIFIED / not identified**. I found no Gopalan paper on dependent rounding relevant here; the canonical references are Srinivasan 2001 and Gandhi et al. 2006.
- Ride-hailing information design (Manxi Wu and coauthors): only a talk abstract was found. **UNVERIFIED** as a specific paper; not cited.
- Ely & Szydlowski, "Moving the goalposts" (JPE 2020): not looked up in this session. **UNVERIFIED**; not cited in the table.
