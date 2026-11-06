# Paper 1: venue scope check

Accessed 2026-11-06. All quotes below are verbatim from the official pages: the raw HTML was downloaded and the text extracted.

## 1. IEEE Transactions on Energy Markets, Policy and Regulation (T-EMPR)

Source: IEEE Power & Energy Society journal page,
https://ieee-pes.org/publications/transactions-on-energy-markets-policy-and-regulation/ (accessed 2026-11-06).

**Header text:**
> "This is a fully on-line journal with four issues a year. This Transactions is a space where people who work on energy issues from the economics, engineering, and regulatory perspectives meet to develop better solutions."

**Scope (verbatim):**
> "IEEE Transactions on Energy Markets, Policy and Regulation is a rigorously peer-reviewed journal disseminating relevant knowledge and developments in the organization and structure of rapidly evolving multi-energy supply and demand systems. It publishes articles on energy system frameworks, policies, and regulations, such as multi-tier energy market structures, pricing policies, and auction rules. The Journal promotes the decarbonization of supply, distribution, and demand in multi-energy systems, and drives robust and sustainable investments in resilient and green energy systems considering all stakeholders' needs. Published articles are supported by detailed engineering, economic and policy analyses and assessments of the topics discussed, based on relevant principles, models, techniques and tools."

**Topics within scope (verbatim, the parts relevant to Paper 1):**
- Energy Markets: "Economics and assessment of energy markets"; "Design, clearing, pricing and settlement of markets for energy, capacity, flexibility and ancillary services"; "Economics of renewables, demand response and storage"; "Retail electricity markets"; "Retail tariff design"; "Peer-to-peer and local trading"; "Market participation, market power and market monitoring"; "Congestion management and redispatch".
- Regulation: "Network cost allocation and tariff design"; "Rate design and Incentive regulation"; "Impact assessments of regulations".

**Out of scope (verbatim):**
> "Papers whose primary focus is the development of an analysis or optimization technique and address energy markets, policy, and regulation issues only in an incidental manner."
> "Papers whose primary focus is the development of a forecasting technique, even if this technique is applied to prices or other market variable."

**Manuscript length and charges (verbatim):**
> "Transactions papers are limited to 10 pages at first submission. Papers exceeding 10 pages will be returned without review. Revised papers submitted in response to Revise and Resubmit decisions may exceed 10 pages. For papers submitted 1 January, 2024 or later the overlength page charges are $250 per each page in excess of the first 12 published pages."

Other details on the page: the journal is hybrid ("allowing either Traditional manuscript submission or Open Access (author-pays OA) manuscript submission"), and the page lists APCs of US$2800 for OA. Review is single- or double-anonymous with at least two reviewers. A rejected paper may be resubmitted only after substantial revision and no sooner than 3 months after rejection. Submission goes through the Author Portal at https://ieee.atyponrex.com/journal/tempr-pes. The listed EiC is Daniel Kirschen (University of Washington). The page gives no other manuscript types (letters, reviews).

**What this means for Paper 1.** The out-of-scope clause is the main risk. A paper that reads as "a new optimisation or learning technique, with the DER export cap as an example" can be desk-rejected. The framing should lead with the market and regulatory object: a mediated recommendation and penalty rule for local, export-capped DER participation, with enforcement and tariff or penalty design implications. The theory then supports that design question. Hard limit: 10 pages at first submission.

## 2. Alternative venues

### 2a. IEEE Transactions on Smart Grid (PES)
Source: https://ieee-pes.org/publications/transactions-on-smart-grid/ (accessed 2026-11-06).
> "The IEEE Transactions on Smart Grid is a cross disciplinary journal aimed at disseminating results of research on and development of the smart grid, which encompasses energy networks where prosumers, electric transportation, distributed energy resources, and communications are integral and interactive components [...]. The journal publishes original research on theories and principles of smart grid technologies and systems, used in demand response, Advance Metering Infrastructure, cyber-physical systems, multi-energy systems, transactive energy, data analytics, and EV integration."

Important: the list of out-of-scope examples includes "Economic, pricing, and market framework issues of DR/DSM, ADNs, microgrids, DERs, EVs, and multi-energy systems". In-scope topics include "Distributed Energy Resources (DER) interactions and integration with power grids" and "Peer-to-peer, transactive energy, blockchain power grid applications". The same 10-page first-submission limit applies. A paper framed around a market or incentive mechanism now points to T-EMPR rather than TSG. TSG fits only with a control or operation framing.

### 2b. IEEE Transactions on Control of Network Systems (CSS)
Source: https://www.ieeecss.org/node/176 (accessed 2026-11-06).
> "The IEEE Transactions on Control of Network Systems is committed to the timely publication of high-impact papers at the intersection of control systems and network science. In particular, the journal addresses research on decision and control systems characterized by a distributed or networked architecture, spanning modeling, analysis, estimation, design, and implementation, with an emphasis on analytical foundations. Topics covered by this journal include collaborative control, distributed learning, multi-agent systems, distributed optimization, [...]. Application areas relevant to control of network systems include smart infrastructure, [...] power systems, [...]."

This venue has a stated "emphasis on analytical foundations" and has published closely related work (alahmed2025, satchidanandan2024, hutchinson2024). It suits a theory-first paper with synthetic experiments. The page states no page limit; check the CSS Information for Authors before submitting.

### 2c. Games and Economic Behavior (Elsevier)
Source: Elsevier journal page, https://shop.elsevier.com/journals/games-and-economic-behavior/0899-8256 (accessed 2026-11-06; the sciencedirect.com aims-and-scope page returned 403).
> "Games and Economic Behavior (GEB) is a general-interest journal devoted to the advancement of game theory and its applications. [...] GEB publishes general-interest papers that significantly advance the frontiers of game theory and its applications. This is a high bar [...] Authors are therefore encouraged to make a clear case, in the paper itself, that it meets these publication criteria."

The page also states: "Currently GEB publishes about 15% of the submitted papers" and "About one third of the submitted papers are desk-rejected." This venue fits only if the enforcement-constrained obedience result stands as a general game-theory contribution apart from the DER application. Synthetic energy experiments would count for little there.

(Operations Research / Management Science: no standalone official energy-area scope statement was found. Editorial-board PDFs list "Environment, Energy, and Sustainability" as a crosscutting area of *Operations Research*. Not quoted, because there is no verbatim scope text.)

## 3. Summary

| Venue | Fit for "theory + mechanism design for DER coordination + synthetic experiments" | Main risk |
|---|---|---|
| T-EMPR | Good if framed as market or regulatory design (pricing, penalties, local trading) | Out-of-scope clause for technique-first papers; 10-page limit |
| IEEE TSG | Weak for a market/pricing framing (listed as out of scope) | Redirect or desk rejection |
| IEEE TCNS | Good for a theory-first, analytical-foundations framing | Must emphasise the network or control structure |
| GEB | Only if the result is a general game-theory advance | High bar; DER application adds little |
