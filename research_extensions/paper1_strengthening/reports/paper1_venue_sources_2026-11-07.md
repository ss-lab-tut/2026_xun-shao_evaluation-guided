# Venue recheck: mediated sell/hold recommendation paper (checked 2026-11-07)

How I checked: quotes come from WebFetch of the official pages. That tool caps quotes at about 125 characters, so long passages appear in segments. Paper lists come from the OpenAlex API (api.openalex.org, filtered by journal ISSN). Each paper below gives its DOI, and its year and volume come from OpenAlex. I did not open full texts on IEEE Xplore, so where a paper proves a theorem I know that from its abstract only.

## 1. IEEE Trans. Energy Markets, Policy and Regulation (T-EMPR)
Sources: https://ieee-pes.org/publications/transactions-on-energy-markets-policy-and-regulation/ and https://ieee-pes.org/publications/authors-kit/preparation-and-submission-of-transactions-papers/

**Scope**
- The journal publishes "articles on energy system frameworks, policies, and regulations."
- The scope has three topic lists: Energy Markets (16 items), Energy Policy (9) and Regulation (9). Market items relevant to this paper:
  - "Design, clearing, pricing and settlement of markets for energy, capacity, flexibility and ancillary services"
  - "Economics of renewables, demand response and storage"
  - "Peer-to-peer and local trading"
  - "Market participation, market power and market monitoring"
  - "Retail tariff design"
- No item names mechanism design, game theory, aggregators or DER. "Incentive" appears only in the Policy and Regulation lists. I did not get those items quoted exactly.

**Out-of-scope clauses**
- "Papers whose primary focus is the development of an analysis or optimization technique" that "address energy markets, policy, and regulation issues only in an incidental manner."
- "Papers whose primary focus is the development of a forecasting technique, even if this technique is applied to prices"
- The risk for this paper: if it reads as a technique (the LP, dependent rounding and verifier) with the market only as incidental motivation, it falls under the first clause. The framing must make the market, aggregator or retail design question the main subject.

**Page limits**
- "Transactions papers are limited to 10 pages at first submission." "Papers exceeding 10 pages will be returned without review."
- Revised papers responding to Revise and Resubmit decisions may exceed 10 pages.
- For papers submitted from 1 Jan 2024, the overlength charge is "$250 per each page in excess of the first 12 published pages."

**Supplementary material**
- The author kit says: "PES does not allow the submission of supplementary material."
- So the roughly 10 pages of proofs cannot go to reviewers as a supplement. The 10 pages at submission must hold everything, appendix included.

**Citing an arXiv paper or technical report that holds the proofs**
- The PES author kit and the PES Information-for-Authors page have no rule either allowing or forbidding this.
- The only self-containment rule is for the abstract: "Your abstract must be self-contained, without abbreviations, footnotes, or references."
- The originality rule says to submit work "that has neither appeared elsewhere for publication."
- So citing an arXiv version is not prohibited. But with no supplement allowed, reviewers would have to go off-site to check the proofs (my inference). I did not find any PES statement on whether reviewers must or may read external proofs. Unverified.

**Recent T-EMPR papers with formal results**
- Li, Motoki, Zhang, "Strategic and Fair Aggregator Interactions in Energy Markets: Multi-Agent Dynamics and Quasiconcave Games," vol. 3, no. 3, pp. 340–351, 2025, DOI 10.1109/TEMPR.2025.3581089. The abstract says "We prove that the strategic optimization problems faced by the aggregators form a quasi-concave game..." A ResearchGate snippet also described a truthful-bidding mechanism, but that is not in the OpenAlex abstract. Unverified.
- Alahmed, Tong, "Dynamic Net Metering for Energy Communities," vol. 2, no. 3, pp. 289–300, 2024, DOI 10.1109/TEMPR.2024.3354162. A welfare-maximizing community mechanism with individual-rationality and stability guarantees and incentive alignment, plus empirical studies.
- Xiang, Zhou, Li, Wu, "A Distributed Double Auction for Shared Energy Storage: Differentiated Pricing and Welfare Maximization," vol. 4, no. 3, pp. 418–431, DOI 10.1109/TEMPR.2025.3649660. OpenAlex lists it as 2025. An auction-mechanism design paper.
- Qi, Xu, "Locational Energy Storage Bid Bounds for Facilitating Social Welfare Convergence," vol. 3, no. 4, pp. 486–497, 2025, DOI 10.1109/TEMPR.2025.3579671. It derives "key analytical results" on storage offer caps from a chance-constrained dispatch model.
- Rui, Mirzapour, Sahraei-Ardakani, "An Incentive Scheme for Grid-Enhancing Technologies Based on the Shapley Value," 2024, DOI 10.1109/TEMPR.2024.3402588. A cooperative-game payment scheme validated on test systems.
- Older (2023), but a close match for penalty-based mechanisms: Zhao, Coyle, Sakti, Botterud, "Market Mechanisms for Low-Carbon Electricity Investments: A Game-Theoretical Analysis," vol. 1, no. 4, pp. 441–454. The abstract says "We prove that one Nash equilibrium under the penalty payment and supply incentive can reach the social optimum."

**Judgment**
- T-EMPR does publish papers with theorems, but they are usually applied to a named market or tariff question and include case studies.
- No recent paper I found is "pure theory plus synthetic only."
- The hard 10-page limit with no supplement is the binding constraint. It conflicts with having about 10 pages of complete proofs.

## 2. IEEE Trans. Control of Network Systems (TCNS)
Sources: https://www.ieeecss.org/publication/transactions-control-network-systems and https://www.ieeecss.org/publication/transactions-control-network-systems/information-authors

**Scope**
- "...high-impact papers" "at the intersection of control systems and network science."
- "...decision and control systems characterized by a distributed" "or networked architecture, spanning modeling, analysis, estimation, design, and implementation," "with an emphasis on analytical foundations."
- Topics include "collaborative control, distributed learning, multi-agent systems," "distributed optimization, ... dynamical systems over graphs," "large-scale complex systems."
- Applications include "smart infrastructure" and "power systems."
- No graph is required by the wording. "Multi-agent systems" and "large-scale complex systems" cover a shared capacity constraint among many agents. The paper still needs to argue the network or multi-agent angle: a mediator coupling many agents through the export cap of k.

**Page and appendix rule**
- "Authors may submit up to 12 pages in length (in the double-column format)": "main paper up to 10 pages and an appendix up to 2 pages which can contain proofs and/or examples."
- "Papers that exceed 12 pages in length in the double-column format will not be considered."
- "Any paper that exceeds 10 pages is subject to overlength charges." I did not find the charge amount on this page.

**Supplementary material**
- Allowed only for "The final conference version if the paper is an expansion of a prior conference publication" and for "The complementary part of any two-part paper."
- So a proofs supplement is not an allowed category.

**External technical reports or arXiv**
- The page does not mention them. I found no rule either allowing or forbidding pointing to an arXiv version for full proofs. Unverified.
- In practice, 10+2 pages cannot hold about 10 pages of proofs, so the proofs would have to be shortened or moved off-site.

**Recent comparable TCNS papers**
- Niazi, Cho, Dahleh, Dong, Wu, "Eco-Driving Incentive Mechanisms for Mitigating Emissions in Urban Transportation," vol. 13, no. 1, pp. 166–178, 2025/26, DOI 10.1109/TCNS.2025.3623943. This is the closest structural match. Per the abstract, the operator gives recommendations, and "an incentive mechanism ensuring obedience (drivers find it optimal to follow recommendations) is designed..." It is later extended to "obedient and truthful", with numerical simulations only.
- Alahmed, Cavraro, Bernstein, Tong, "A Decentralized Market Mechanism for Energy Communities Under Operating Envelopes," vol. 12, no. 1, pp. 313–324, 2024/25, DOI 10.1109/TCNS.2024.3466651. A Stackelberg game with two-part pricing. It "achieves a Nash equilibrium and maximizes the community's social welfare" under an exogenous export/import envelope, which is a shared capacity constraint with no graph.
- Chen, Alahmed, Mount, Tong, "Wholesale Market Participation via Competitive DER Aggregation," vol. 13, no. 3, pp. 1758–1770, 2026, DOI 10.1109/TCNS.2026.3701538. Aggregator–customer surplus guarantees.
- Satchidanandan, Dahleh, "Incentive Compatibility in Two-Stage Repeated Stochastic Games," vol. 11, no. 1, pp. 295–306, DOI 10.1109/TCNS.2023.3280861. OpenAlex lists it as 2023 and dblp as the 2024 volume. Note: the DOI 10.1109/TCNS.2023.3332780 that one search result attached to it actually belongs to Fabiani & Simonetto, "Incentives and Coevolution...".
- Hutchinson, Turan, Alizadeh, "Safe Pricing Mechanisms for Distributed Resource Allocation With Bandit Feedback," vol. 11, no. 4, pp. 2010–2021, 2024, DOI 10.1109/TCNS.2024.3372143. Pricing under shared network safety (capacity) constraints, with electric grids as motivation.

**Judgment**
- TCNS fits a mechanism or obedience paper on DER with a shared coupling constraint and no explicit graph, as the eco-driving and energy-community papers show.
- Synthetic-only experiments are normal there.
- The binding issue is 10+2 pages against about 20 pages of content.

## 3. Alternatives

### (a) IEEE Transactions on Automatic Control (TAC)
Sources: https://www.ieeecss.org/node/141 (scope) and https://www.ieeecss.org/node/13901 (Author Information). The URL .../transactions-automatic-control/information-authors returned 404.

**Scope**
- Papers "on the theoretical foundations of automatic control."
- Full Papers: "presentation of significant methodological research."

**Length**
- "The standard Full Paper is 12 pages, but authors are allowed 4 extra pages" at "$125.00 per page for each page over the first 12 pages."
- Full Papers longer than 16 pages, including bios, "will not be considered."
- Technical Notes are "normally around 6 pages in length, but no more than 8 pages."

**Supplementary material and appendices**
- "You will be given the option to upload additional files (e.g., supporting material with your manuscript)."
- No appendix rule and no rule about arXiv or technical reports on the page.
- 16 pages could hold the main text plus most of the proofs as an appendix.

**Comparable papers**
- Maheshwari, Kulkarni, Wu, Sastry, "Adaptive Incentive Design With Learning Agents," 2025, DOI 10.1109/TAC.2025.3643351.
- Massicot, Langbort, "Almost-Bayesian Quadratic Persuasion," 2025, DOI 10.1109/TAC.2025.3526521. Information design, close to recommendation and obedience.
- Yan, Hayakawa, "Pareto-Improving Incentive Mechanism for Noncooperative Dynamical Systems Under Sustainable Budget Constraint," 2023, DOI 10.1109/TAC.2023.3325412.

**Fit**
- Higher theory bar than TCNS, and it needs a control or dynamics angle. A static one-shot mediation problem could be questioned as "not control" (my judgment).

### (b) Mathematics of Operations Research (MOR), with a note on Operations Research (OR)
Direct WebFetch of pubsonline.informs.org returned HTTP 403, so the text below is from search-engine extracts of the official pages. Re-verify before relying on it.
- MOR editorial statement: https://pubsonline.informs.org/page/moor/editorial-statement
- MOR submission guidelines: https://pubsonline.informs.org/page/moor/submission-guidelines

**MOR scope** (from the search extract of the editorial statement)
- It covers "mathematical and computational foundations of operations research", including "stochastic optimization; stochastic processes and models; game theory".
- The Game Theory area lists "equilibrium concepts and refinements" and "algorithmic game theory and mechanism design".
- Work "without substantial mathematical depth is more appropriately directed to other journals in the INFORMS family."

**MOR length and appendix** (from the search extract)
- No hard page cap found. Format is 1.5-spaced, 11-point.
- An electronic companion is allowed and "should not substantially exceed the length of the main manuscript file". For review it is submitted "together as one file" with the main paper.
- So full proofs are fine.

**OR** (from the search extract of https://pubsonline.informs.org/page/opre/submission-guidelines)
- Focused papers are at most 20 pages and long ones about 40, excluding references.
- The EC is "for code and experiment details only (no proofs – proofs should be in the published portion of the paper)."
- This is unverified because direct access was blocked, but if accurate, all proofs must be in the main text.

**Comparable paper**
- Koessler, Scarsini, Tomala, "Correlated Equilibria in Large Anonymous Bayesian Games," MOR 2024, DOI 10.1287/moor.2023.0278. A mediator, correlated equilibrium and obedience in many-player anonymous games. Highly relevant.

**Fit**
- MOR fits the theorem-centric content best and puts no squeeze on the proofs.
- It expects mathematical depth beyond an LP plus rounding, so the structural theorems must be the contribution. Review is slow (not verified here).

### (c) IEEE Transactions on Smart Grid (TSG)
Source: https://ieee-pes.org/publications/transactions-on-smart-grid/

**Out-of-scope clause**
- Its "Examples of topics out-of-scope" include "Economic, pricing, and market framework issues of DR/DSM, ADNs, microgrids, DERs, EVs, and multi-energy systems".
- An aggregator–household export mechanism for batteries plausibly falls in this exclusion. TSG is a poor fit and likely to be desk-rejected (my reading).

**Length and supplementary material**
- The same PES rules as T-EMPR: 10 pages at first submission, $250 per page beyond 12 published, and "PES does not allow the submission of supplementary material."
- Not recommended.

**Not checked**
- Games and Economic Behavior and Automatica (dropped to stay within three alternatives).

## Pages that could not be accessed
- pubsonline.informs.org (MOR/OR guidelines and editorial statement): HTTP 403. Content above is from search extracts.
- ResearchGate: HTTP 403.
- dblp.org TCNS tables of contents: bot-blocked. OpenAlex was used instead.
- https://www.ieeecss.org/publication/transactions-automatic-control/information-authors: 404. ieeecss.org/node/13901 was used instead.
- T-EMPR EiC note PDF (ieee-pes.org/wp-content/uploads/2025/07/...Kirschen...pdf): text not extractable.
- IEEE Xplore full texts: not opened. All paper descriptions come from OpenAlex abstracts.

## Bottom line
- **Space for the proofs:** MOR (proofs in an EC, no cap) > TAC (16 pages plus supporting files) > TCNS (10+2) > T-EMPR and TSG (10 pages, no supplement).
- **Topical fit:**
  - TCNS is strong, with the eco-driving obedience paper as the nearest precedent.
  - T-EMPR is good only if the paper is framed around market or retail design, given the technique-focus exclusion.
  - TSG explicitly excludes DER market/pricing frameworks.
