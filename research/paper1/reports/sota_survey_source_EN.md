# SOTA survey: "Evaluation-Guided Design of Coordination Mechanisms for DERs"

Compiled 2026-11-04 from web search and fetch. Verification codes:
- **D**: DOI shown on a publisher, Crossref or repository record.
- **P**: publisher or proceedings page seen.
- **A**: arXiv page seen.
- **R**: bibliographic index (DBLP, RePEc or a university repository) seen.

Where no DOI was retrieved, the entry says so. No DOI below was typed from memory.

## 0. Venue scope (official IEEE PES pages)

### IEEE Transactions on Smart Grid
Source: https://ieee-pes.org/publications/transactions-on-smart-grid/

- Scope: "The IEEE Transactions on Smart Grid is a cross disciplinary journal aimed at disseminating results of research on and development of the smart grid".
- In-scope bullets (verbatim):
  - "Demand Response (DR) and Demand Side Management (DSM)"
  - "Distributed Energy Resources (DER) interactions and integration with power grids"
  - "Peer-to-peer, transactive energy, blockchain power grid applications"
- **Out-of-scope bullet (verbatim): "Economic, pricing, and market framework issues of DR/DSM, ADNs, microgrids, DERs, EVs, and multi-energy systems".** The page also says: "Scope revision and update in 2020 to reduce overlap with other PES Transaction". The page does not say where such papers should go instead.
- Article types: Research, Application (industry-led or with industry co-authors) and Review. Review papers above the page minimum need EIC pre-approval.
- Page limits: "Transactions papers are limited to 10 pages at first submission." Longer papers are returned without review. A revision after Revise and Resubmit may exceed 10 pages.
- Over-length charge: "$250 per each page in excess of the first 12 published pages" (submissions from 2024 on).
- **Risk:** a paper whose main contribution is mechanism or incentive design for DERs hits this out-of-scope bullet. For TSG it should be framed as DER coordination or operation, with the welfare and enforcement evaluation tied to feeder operation. Otherwise T-EMPR is the better fit.

### IEEE Transactions on Energy Markets, Policy and Regulation (T-EMPR)
Source: https://ieee-pes.org/publications/transactions-on-energy-markets-policy-and-regulation/

- Scope (verbatim fragments): "is a rigorously peer-reviewed journal disseminating relevant knowledge and developments in the organization and structure of rapidly evolving multi-energy supply and demand systems." "It publishes articles on energy system frameworks, policies, and regulations, such as multi-tier energy market structures, pricing policies, and auction rules." "Published articles are supported by detailed engineering, economic and policy analyses and assessments of the topics discussed, based on relevant principles, models, techniques and tools."
- Relevant topics (verbatim):
  - "Design, clearing, pricing and settlement of markets for energy, capacity, flexibility and ancillary services"
  - "Economics of renewables, demand response and storage"
  - "Retail tariff design"
  - "Peer-to-peer and local trading"
  - "Congestion management and redispatch"
  - "Rate design and Incentive regulation"
  - "Network cost allocation and tariff design"
- **Out of scope (verbatim):** "Papers whose primary focus is the development of an analysis or optimization technique [and] address energy markets, policy, and regulation issues only in an incidental manner." Also forecasting-technique papers.
- Page limits: same as TSG. 10 pages at first submission; longer papers are returned without review; $250 per page beyond 12 published pages. The journal is fully online with 4 issues a year. No article types are defined on the page.
- **Implication:** the welfare–enforcement trade-off and the congestion charge are market and incentive-regulation content, which is T-EMPR scope. The DP or LP machinery must not read as the "primary focus".

## 1. Verified works: comparison table

Column key:
- **Designed/evaluated**: what the work designs, optimizes or evaluates.
- **Info / private states**: the information structure and what is private.
- **Dyn. phys. state**: whether there is a dynamic physical state.
- **Compliance**: whether compliance or IC is a constraint (C) or a quantified enforcement amount (Q).
- **Evaluation**: analytic, DP, LP or sampling.
- **Scaling**: computational scaling, if stated.
- **Overlap with paper**: overlap with or difference from our paper.

### 1a. Dynamic mechanism design and stochastic games (category 1)

| # | Work | Verif. | Designed/evaluated | Info / private states | Dyn. phys. state | Compliance | Evaluation | Scaling | Overlap with paper |
|---|---|---|---|---|---|---|---|---|---|
| 1 | D. Bergemann, J. Välimäki, "The Dynamic Pivot Mechanism," *Econometrica* 78(2):771–789, 2010. doi:10.3982/ECTA7260 | D,P | Efficient dynamic VCG-style transfers | Private types evolving over time | No (type process only) | C: periodic ex-post IC | Analytic | — | Transfers make truth-telling optimal after every history. Our p* is a per-deviation price for obedience, not truthful reporting. |
| 2 | A. Pavan, I. Segal, J. Toikka, "Dynamic Mechanism Design: A Myersonian Approach," *Econometrica* 82(2):601–653, 2014. doi:10.3982/ECTA10269 | D,P | Revenue-optimal dynamic mechanisms | Private Markov types; impulse responses | No | C: dynamic IC via envelope formula | Analytic | — | Canonical theory of evolving private states. Our private SoC is endogenous (it depends on actions), which PST's exogenous type process does not cover. |
| 3 | S. Athey, I. Segal, "An Efficient Dynamic Mechanism," *Econometrica* 81(6):2463–2485, 2013. doi:10.3982/ECTA6995 | D,P | Efficient, budget-balanced dynamic mechanism | Private, independent Markov types | No | C. Shows the mechanism can be **self-enforcing** with patient agents and ergodic finite Markov types. | Analytic | — | **Closest theory precedent for "self-enforcing"**: obedience sustained by continuation values. Must be cited, and our "execution certificate" framed against it. |
| 4 | E. Solan, N. Vieille, "Correlated Equilibrium in Stochastic Games," *Games Econ. Behav.* 38(2):362–399, 2002. doi:10.1006/game.2001.0887 | D,R | Existence of (autonomous/stationary) CE in stochastic games | Public state; correlation device | Yes (stochastic-game state) | C: CE obedience | Analytic | — | Our memoryless, public-information mediator is a stationary correlation device in a stochastic game. The concept is not new; the DER instance and the priced obedience are. |
| 5 | R. B. Myerson, "Multistage Games with Communication," *Econometrica* 54(2):323–358, 1986. JSTOR 1913154 (Econometric Society page seen; only a legacy SICI DOI is printed there) | P | Communication equilibria in multistage games | Private info; central mediator | General | C | Analytic | — | Mediator and revelation principle for dynamic games. This is the formal basis of "private recommendations + obedience". |
| 6 | A. De Paola, D. Angeli, G. Strbac, "Distributed Control of Micro-Storage Devices With Mean Field Games," *IEEE Trans. Smart Grid* 7:1119–1127, 2016. doi:10.1109/TSG.2015.2405338 | D,R | Decentralized storage arbitrage strategies and the induced price | Population density; price broadcast | Yes (SoC) | None (Nash/MFG, no mediator) | Coupled PDEs (analytic/numerical) | Infinite-population limit | Same physical setting (many storage units, price depends on aggregate). No mediator or IC certificate. A natural non-mediated baseline. |
| 7 | B. Satchidanandan, M. A. Dahleh, "An Efficient and Incentive-Compatible Mechanism for Energy Storage Markets," *IEEE Trans. Smart Grid* 13(3), 2022. doi:10.1109/TSG.2022.3145689; arXiv:2012.11540 | D (MIT DSpace),A | Market mechanism for an EV-storage fleet | Private random usage patterns | Yes (EV storage) | C: IC with penalties | Analytic | — | DER storage plus incentive compatibility in TSG. **Close prior work.** It enforces truthful reports with penalties, whereas we price obedience. |
| 8 | B. Satchidanandan, M. A. Dahleh, "Incentive Compatibility in Two-Stage Repeated Stochastic Games," *IEEE Trans. Control Netw. Syst.* 11(1):295–306, 2024. arXiv:2203.10206 (DOI not retrieved) | R(DBLP),A | Mechanism making truth-telling a "Dominant Strategy Non-Bankrupting Equilibrium"; DR market application | Private stochastic types; repeated stages | Repeated, not physical | C: penalty-based IC | Analytic | — | **Close.** Penalties for deviation in repeated stochastic DR games. Our novelty is the **minimum** penalty computed exactly per mechanism, plus the design trade-off. |

### 1b. Correlated equilibrium, mediators and information design (category 2)

| # | Work | Verif. | Designed/evaluated | Info / private states | Dyn. phys. state | Compliance | Evaluation | Scaling | Overlap with paper |
|---|---|---|---|---|---|---|---|---|---|
| 9 | C. H. Papadimitriou, T. Roughgarden, "Computing Correlated Equilibria in Multi-Player Games," *J. ACM* 55(3):14, 2008. doi:10.1145/1379759.1379762 | D,R | Poly-time CE computation in succinct games; hardness of optimal CE | Complete info | No | C: CE LP constraints | LP / ellipsoid | Poly for symmetric/compact games; optimal CE NP-hard in general | Permutation symmetry makes CE computation tractable. Our 4-marginal reduction is a symmetry reduction of the same kind; cite to avoid an implied novelty claim. |
| 10 | B. von Stengel, F. Forges, "Extensive-Form Correlated Equilibrium: Definition and Computational Complexity," *Math. Oper. Res.* 33(4):1002–1022, 2008. doi:10.1287/moor.1080.0340 | D,R | EFCE definition; LP characterization | Recommendations revealed at information sets | Game tree | C | LP (poly for 2-player, no chance) | NP-hard with chance moves | Recommendations revealed per stage. Our mediator is a stationary analogue in an infinite-horizon game. |
| 11 | B. H. Zhang, T. Sandholm, "Polynomial-Time Optimal Equilibria with a Mediator in Extensive-Form Games," NeurIPS 2022. arXiv:2206.15395 | A,P | Optimal communication/certification equilibria | Mediator-augmented game | Game tree | C | LP on the mediator-augmented game | Polynomial | Exact optimal mediated equilibria. Our exact DP+LP evaluation sits in this tradition. |
| 12 | B. H. Zhang, G. Farina, I. Anagnostides, F. Cacciamani, S. McAleer, A. Haupt, A. Celli, N. Gatti, V. Conitzer, T. Sandholm, "Computing Optimal Equilibria and Mechanisms via Learning in Zero-Sum Extensive-Form Games," NeurIPS 2023. arXiv:2306.05216 (author list differs between arXiv and NeurIPS pages) | A,P | Optimal CE/mechanisms via a Lagrangian zero-sum game; deep-RL variant | Extensive form | Game tree | **Q-like**: the Lagrangian penalizes deviation incentives | Learning dynamics + exact | Iterate convergence | **Overlap:** obedience is handled by a deviation-penalty (Lagrange) term. This is close to "pricing obedience" in spirit. |
| 13 | A. Celli, A. Marchesi, T. Bianchi, N. Gatti, "Learning to Correlate in Multi-Player General-Sum Sequential Games," NeurIPS 2019. arXiv:1910.06228 | A,P | CFR variants converging to CCE | Sequential, imperfect info | Game tree | C | Sampling (CFR-S) vs exact reconstruction (CFR-Jr) | Optimal CCE not in Poly-APX (≥3 players) | Contrasts sampled and exact computation of correlated play. |
| 14 | P. Muller, R. Elie, M. Rowland, M. Laurière, J. Pérolat, S. Perrin, M. Geist, G. Piliouras, O. Pietquin, K. Tuyls, "Learning Correlated Equilibria in Mean-Field Games," arXiv:2208.10138, 2022 (preprint) | A | Mean-field CE/CCE definitions and learning | Population distribution | Yes (agent states) | C | Learning | Mean-field limit | Large-N, symmetric correlated mediation. A scaling alternative to our exact finite-N approach. |
| 15 | E. Kamenica, M. Gentzkow, "Bayesian Persuasion," *Amer. Econ. Rev.* 101(6):2590–2615, 2011. doi:10.1257/aer.101.6.2590 | D,R | Optimal signal | Sender commits; receiver Bayesian | No | C: obedience | Analytic (concavification) | — | Foundation for recommendation-as-signal. |
| 16 | D. Bergemann, S. Morris, "Bayes Correlated Equilibrium and the Comparison of Information Structures in Games," *Theor. Econ.* 11(2):487–522, 2016. doi:10.3982/TE1808 | D,P | BCE characterization | Incomplete info + mediator | No | C: obedience constraints (LP) | LP | — | Our "obedience against compliant continuation" is a dynamic BCE-type obedience constraint, and our p* measures its slack. Cite as the static benchmark. |
| 17 | J. Renault, E. Solan, N. Vieille, "Optimal Dynamic Information Provision," *Games Econ. Behav.* 104:329–349, 2017. doi:10.1016/j.geb.2017.04.010 | D,R | Dynamic disclosure policy | Markov state; advisor commits | Markov state (exogenous) | C | Analytic (greedy policy) | — | A Markov exogenous state like our price regime z. Single receiver; no physical state. |
| 18 | S. Das, E. Kamenica, R. Mirka, "Reducing Congestion Through Information Design," 55th Allerton Conf., pp. 1279–1284, 2017. doi:10.1109/ALLERTON.2017.8262884 | D (Crossref),P | Information structure in congestion games | Uncertain network state | No | C: obedience | Analytic | — | Congestion-game recommendations. Our sell-price-falls-in-C is a congestion externality. |
| 19 | M. Kearns, M. M. Pai, A. Roth, J. Ullman, "Mechanism Design in Large Games: Incentives and Privacy," ITCS 2014. arXiv:1207.4084 (AER P&P version: doi:10.1257/aer.104.5.431) | A,P,D | **Recommender mechanisms**: compute CE under joint differential privacy | Private types; mediator can only suggest | No | C: approximate IC in large games | Algorithmic | Large-N | **Direct precedent for "mediator that can only recommend"** in large congestion-type games. Its EV-charging follow-up is unverified (see §2). |
| 20 | R. Aïd, A. Kowli, A. A. Kulkarni, "Signalling for Electricity Demand Response: When is Truth Telling Optimal?", arXiv:2302.12770, 2023 (preprint; no journal-ref) | A | Operator signalling to DR consumers | Operator knows supply-demand state | No | C (persuasion) | Analytic | — | Information design applied to DR. **Prior use of mediated recommendations in DR exists.** |
| 21 | T. Dokka, J. Bruno, S. SenGupta, C. M. S. Anwar, "Pricing and Electric Vehicle Charging Equilibria," arXiv:2210.15035, 2022 (preprint) | A | Pricing and mediation in EV-charging games | Users' dissatisfaction costs | Charging | C (CCE / mediation) | Analytic | — | Aggregator as recommender of charging schedules. Finds that mediation cannot beat Nash for symmetric users. **Relevant contrast:** our gain comes from conditioning on the public shock y. |

### 1c. Reduced form, Border and exact-k realizability (category 3)

| # | Work | Verif. | Designed/evaluated | Info / private states | Dyn. phys. state | Compliance | Evaluation | Scaling | Overlap with paper |
|---|---|---|---|---|---|---|---|---|---|
| 22 | K. C. Border, "Implementation of Reduced Form Auctions: A Geometric Approach," *Econometrica* 59(4):1175–1187, 1991. doi:10.2307/2938181 | P,R | Necessary and sufficient conditions for interim allocation rules | Independent private types | No | — | Polyhedral inequalities | Exponentially many inequalities (polymatroid) | **Our realizability LP is a Border-type condition.** Do not claim novelty. |
| 23 | Y.-K. Che, J. Kim, K. Mierendorff, "Generalized Reduced-Form Auctions: A Network-Flow Approach," *Econometrica* 81(6):2487–2520, 2013. doi:10.3982/ECTA11405 | D,P | Interim-rule feasibility with **floor and ceiling capacity constraints** | Private types | No | — | Network flow / LP | Poly via max-flow | **Exactly-k selection = floor = ceiling = k**, which CKM cover. Our LP is a special case; cite as the general result. |
| 24 | P. Gopalan, N. Nisan, T. Roughgarden, "Public Projects, Boolean Functions, and the Borders of Border's Theorem," ACM EC 2015; *ACM Trans. Econ. Comput.* 6(3–4):18, 2018. arXiv:1504.07687 | A,R | Limits of Border-type characterizations (#P-hardness) | Private types | No | — | Complexity | Hardness beyond matroids | Explains why our exact-k (uniform matroid) case is tractable. |
| 25 | R. Gandhi, S. Khuller, S. Parthasarathy, A. Srinivasan, "Dependent Rounding and Its Applications to Approximation Algorithms," *J. ACM* 53(3):324–360, 2006. doi:10.1145/1147954.1147956 | D,R | Randomized rounding preserving marginals and degree sums | — | No | — | Constructive algorithm | Poly | **Any marginal vector summing to k is realizable by an exact-k lottery** (bipartite-star special case). The realization step is classical. |

### 1d. DER, DR and prosumer mechanism/game design (category 4)

| # | Work | Verif. | Designed/evaluated | Info / private states | Dyn. phys. state | Compliance | Evaluation | Scaling | Overlap with paper |
|---|---|---|---|---|---|---|---|---|---|
| 26 | D. Muthirayan, D. Kalathil, K. Poolla, P. Varaiya, "Mechanism Design for Demand Response Programs," *IEEE Trans. Smart Grid* 11(1):61–73, 2020. doi:10.1109/TSG.2019.2917396 | D (eScholarship),A | Self-reported baseline DR mechanism | Private baselines/utilities | No | C: IC, with penalty/reward prices for deviation | Analytic | — | DR with deviation penalties. Static, so no SoC dynamics. |
| 27 | G. Tsaousoglou, K. Steriotis, N. Efthymiopoulos, P. Makris, E. Varvarigos, "Truthful, Practical and Privacy-Aware Demand Response in the Smart Grid via a Distributed and Optimal Mechanism," *IEEE Trans. Smart Grid* 11(4):3119–3130, 2020. arXiv:1902.09251 (DOI not retrieved) | R(DBLP),A | Clinching-auction DR mechanism | Private utilities | No | C: truthfulness | Analytic | Distributed | Truthfulness in DR. Static. |
| 28 | A. S. Alahmed, G. Cavraro, A. Bernstein, L. Tong, "A Decentralized Market Mechanism for Energy Communities Under Operating Envelopes," *IEEE Trans. Control Netw. Syst.* 12(1):313–324, 2025. arXiv:2402.17201 (DOI not retrieved) | R(DBLP),A | Two-part community pricing | Private surplus functions | No (per-period) | C: Nash/IR (individual rationality) | Analytic | Decentralized | Budget-balanced community pricing. Ours adds dynamics and a mediator. |
| 29 | W. Tushar, T. K. Saha, C. Yuen, D. Smith, H. V. Poor, "Peer-to-Peer Trading in Electricity Networks: An Overview," *IEEE Trans. Smart Grid* 11(4):3185–3200, 2020. doi:10.1109/TSG.2020.2969657 | D,A | Survey (game theory, auctions, storage) | — | — | — | — | — | Positioning reference for P2P/game-theoretic DER coordination. |
| 30 | M. I. Azim, G. Lankeshwara, W. Tushar, R. Sharma, M. R. Alam, T. K. Saha, M. Khorasany, R. Razzaghi, "Dynamic Operating Envelope-Enabled P2P Trading to Maximize Financial Returns of Prosumers," *IEEE Trans. Smart Grid* 15(2):1978–1990, 2024. doi:10.1109/TSG.2023.3297366 | D (Crossref) | Cooperative-game P2P under DOEs | Prosumer data | Per-interval | C: coalition stability/IC | Optimization | — | Recent TSG example of game-theoretic DER coordination (shows the scope is tolerated when framed as network-aware trading). |
| 31 | G. Belgioioso, W. Ananduta, S. Grammatico, C. Ocampo-Martinez, "Operationally-Safe Peer-to-Peer Energy Trading in Distribution Grids: A Game-Theoretic Market-Clearing Mechanism," *IEEE Trans. Smart Grid* 13(4):2897–2907, 2022. doi:10.1109/TSG.2022.3158442 | D (TU Delft repo),A | Distributed clearing to a variational GNE | Local private costs | Storage included | None (equilibrium seeking) | Iterative algorithm | IEEE 37-bus | Game-theoretic DER coordination with network constraints; no mediator. |
| 32 | T. Morstyn, M. D. McCulloch, "Multiclass Energy Management for Peer-to-Peer Energy Trading Driven by Prosumer Preferences," *IEEE Trans. Power Syst.*, 2018. doi:10.1109/TPWRS.2018.2834472 (volume not retrieved) | R | Price-directed P2P with battery depreciation | Preferences private | Battery | None | Distributed optimization | Scalable | Battery-depreciation weighting, comparable to our degradation-attribute weighting. |
| 33 | T. Morstyn, N. Farrell, S. J. Darby, M. D. McCulloch, "Using Peer-to-Peer Energy-Trading Platforms to Incentivize Prosumers to Form Federated Power Plants," *Nature Energy* 3:94–101, 2018. doi:10.1038/s41560-017-0075-y | D,P | Perspective: federated power plants | — | — | — | — | — | Existing bib; motivation. |
| 34 | Y. Parag, B. K. Sovacool, "Electricity Market Design for the Prosumer Era," *Nature Energy* 1:16032, 2016. doi:10.1038/nenergy.2016.32 | D,R | Perspective | — | — | — | — | — | Existing bib; motivation. |

### 1e. Learning-based mechanisms and certification (categories 5–6)

| # | Work | Verif. | Designed/evaluated | Info / private states | Dyn. phys. state | Compliance | Evaluation | Scaling | Overlap with paper |
|---|---|---|---|---|---|---|---|---|---|
| 35 | P. Dütting, Z. Feng, H. Narasimhan, D. C. Parkes, S. S. Ravindranath, "Optimal Auctions through Deep Learning: Advances in Differentiable Economics," *J. ACM* 71(1):5, 2024. doi:10.1145/3630749; arXiv:1706.03459 | D,A | RegretNet: learned auctions | Private values | No | **Q: ex-post regret (max gain from deviating) as an augmented-Lagrangian penalty** | Sampling (empirical regret) | Gradient-based | **p* is conceptually a regret measure.** Difference: ours is computed exactly per mechanism in a dynamic game and reported, not penalized during training. |
| 36 | M. J. Curry, P.-Y. Chiang, T. Goldstein, J. P. Dickerson, "Certifying Strategyproof Auction Networks," NeurIPS 2020. arXiv:2006.08742 | A,P | Certified upper bound on misreport gain for a RegretNet variant | Private values | No | **Q: certified max regret** | Exact MIP per valuation profile | Small nets; per-profile | **Closest to the "execution certificate" idea** (exact certification of a learned mechanism's deviation gain). Ours certifies over the full stationary dynamic game. |
| 37 | D. Ivanov, I. Zisman, K. Chernyshev, "Mediated Multi-Agent Reinforcement Learning," AAMAS 2023, pp. 49–57. arXiv:2306.08419 | A,R | Policy-gradient-trained mediator maximizing welfare | Agents may opt in/out | Markov games | C (soft, via constraints) | Sampling (RL) | — | **Learned welfare-maximizing mediator**. Analogue of our Deep Sets mediators, but without an exact IC audit. |
| 38 | B. H. Zhang, G. Farina, I. Anagnostides, F. Cacciamani, S. McAleer, A. Haupt, A. Celli, N. Gatti, V. Conitzer, T. Sandholm, "Steering No-Regret Learners to a Desired Equilibrium," ACM EC 2024. arXiv:2306.05221 | A,P | Payments steering learners to a target equilibrium | Extensive form | Game tree | **Q: payment budget needed** | Analytic bounds | — | **Pricing obedience via payments with budget analysis.** Close to the p* idea. |
| 39 | D. Monderer, M. Tennenholtz, "k-Implementation," *J. Artif. Intell. Res.* 21:37–62, 2004. doi:10.1613/jair.1231 | D,R | **Minimum payment k to make a desired outcome an equilibrium** | Complete info | No | **Q: minimal implementation cost** | Combinatorial; NP-hard in general | NP-hard | **Prior art for "minimum payment/penalty to enforce a recommended profile"** (static). Our p* is a dynamic, per-deviation analogue. Must cite. |
| 40 | V. Conitzer, T. Sandholm, "Complexity of Mechanism Design," UAI 2002, pp. 103–110. arXiv:cs/0205075 | A,R | Automated mechanism design | Private types | No | C | LP (randomized), NP-complete (deterministic) | Poly for randomized | Exact LP-based design and evaluation of mechanisms. Precedent for "exact, not sampled". |
| 41 | F. Charbonnier, T. Morstyn, M. D. McCulloch, "Scalable Multi-Agent Reinforcement Learning for Distributed Control of Residential Energy Flexibility," *Applied Energy* 314:118825, 2022. doi:10.1016/j.apenergy.2022.118825 | D (arXiv journal-ref),A | MARL control of home EVs, heating and batteries | Local observations | Yes | None (cooperative) | Sampling (RL) | Scalable in homes | MARL DER coordination optimizing welfare/cost **without incentive constraints**. This is the gap our enforcement metric addresses. |

### 1f. Existing bibliography items (not re-searched; verify from your own .bib)

| Work | Status |
|---|---|
| R. J. Aumann, "Subjectivity and correlation in randomized strategies," *J. Math. Econ.* 1(1), 1974 | Not re-fetched this session. Check the DOI in your .bib. |
| F. Forges, "An Approach to Communication Equilibria," *Econometrica* 54(6), 1986 | Econometric Society page seen (econometricsociety.org/publications/econometrica/1986/11/01/approach-communication-equilibria). |
| R. B. Myerson, "Optimal Auction Design," *Math. Oper. Res.* 6(1), 1981 | Not re-fetched. |
| M. Zaheer et al., "Deep Sets," NeurIPS 2017 | Not re-fetched. |

## 2. Unverified: do not cite as given

| Item | Problem |
|---|---|
| Hutchinson, Turan, Alizadeh 2024 TCNS (existing bib) | Search found no paper with these three authors in TCNS. NSF PAR hints at a Turan–Hutchinson–Alizadeh TCNS paper (free text from 2026-03), but the title and year are unconfirmed. **Check the .bib entry against IEEE Xplore.** |
| Alahmed et al. 2025 TCNS (existing bib) | Venue and pages confirmed via DBLP (12(1):313–324) as "A Decentralized Market Mechanism for Energy Communities Under Operating Envelopes". The DOI was not retrieved. Make sure the title in your .bib matches. |
| S. Han, U. Topcu, G. J. Pappas, "An approximately truthful mechanism for electric vehicle charging via joint differential privacy" | Authors confirmed by an index record. Venue and year not confirmed. This would be the direct EV application of Kearns et al. (recommender mechanism, CE). |
| Y. Chen, C. Zhao, S. H. Low, A. Wierman, "An Energy Sharing Mechanism Considering Network Constraints and Market Power Limitation" (arXiv:2203.04503) | The Caltech record shows a 2023 IEEE journal article, but the journal name and DOI were not confirmed. |
| Satchidanandan & Dahleh TCNS 2024; Tsaousoglou et al. TSG 2020 | Verified via DBLP, but DOIs not retrieved. Fill them from IEEE Xplore. |

## 3. Five closest works

1. **Satchidanandan & Dahleh, TCNS 2024 [8] and TSG 2022 [7]**: penalty-enforced IC in repeated stochastic DR/storage games, in IEEE venues.
2. **Monderer & Tennenholtz, JAIR 2004 [39]** and **Zhang et al., EC 2024 [38]**: the minimum payment or penalty to enforce a recommended equilibrium (pricing obedience).
3. **Curry et al., NeurIPS 2020 [36]** and **Dütting et al., JACM 2024 [35]**: regret as a quantified deviation gain, plus exact certification of learned mechanisms.
4. **Che, Kim & Mierendorff, Econometrica 2013 [23]** (with Border [22] and Gandhi et al. [25]): exact-k reduced-form realizability.
5. **Kearns, Pai, Roth & Ullman, ITCS 2014 [19]** and **Ivanov et al., AAMAS 2023 [37]**: recommender or mediator mechanisms for large congestion games, and learned welfare-maximizing mediators. Athey & Segal [3] is the self-enforcement precedent.

## 4. Likely reviewer novelty objections

1. **"Pricing obedience is k-implementation / steering."** The minimum payment that makes a target profile an equilibrium is Monderer & Tennenholtz [39]; payment budgets for steering to a CE are Zhang et al. [38]. *Response:* p* is the per-deviation, dynamic (one-shot deviation against compliant continuation) analogue for a stochastic game with endogenous private state. Cite both and state the difference explicitly.
2. **"p* is just ex-post regret, already used as an IC metric."** RegretNet [35] uses it and Curry et al. [36] certify it exactly. *Response:* those are static auctions with sampled or per-profile certificates. Ours is an exact stationary DP over the whole dynamic game, used as a design axis.
3. **"The realizability LP is Border / Che–Kim–Mierendorff."** Exactly-k selection is the floor = ceiling case of CKM [23]. Constructive realization is dependent rounding [25]. *Response:* present it as an application of known results, not a contribution. Mention that the uniform-matroid structure keeps it tractable, in contrast to [24].
4. **"Mediated recommendations for DER/DR/EV already exist."** Recommender mechanisms in large games [19], DR signalling [20], EV-charging mediation [21] and DR penalty mechanisms [26], [7], [8]. *Response:* the new parts are the dynamic private SoC and the welfare–enforcement trade-off from conditioning on the public shock.
5. **"Self-enforcing dynamic mechanisms are known."** Athey & Segal [3] prove self-enforcement with patient agents; Solan & Vieille [4] establish stationary correlated equilibria in stochastic games. *Response:* ours is quantitative (how much enforcement each mechanism needs), not existence.
6. **"The 4-marginal reduction is a standard symmetry reduction."** Symmetric games admit compact CE LPs [9], and the reduced-form logic is [22], [23]. *Response:* position it as enabling exact evaluation rather than as a theoretical novelty.
7. **"Why not mean-field or MARL?"** Mean-field storage control [6], mean-field CE learning [14] and MARL home flexibility [41] scale better. *Response:* N is small (feeder level), exactness is needed for certification, and the sealed-test-set result shows that welfare-only learning violates enforcement.
8. **Scope (TSG).** The TSG out-of-scope bullet covers "Economic, pricing, and market framework issues of DR/DSM, ADNs, microgrids, DERs, EVs". A desk-reject risk if the paper reads as mechanism or market design. *Response:* frame it around feeder-level DER coordination and operational congestion, or target T-EMPR.
