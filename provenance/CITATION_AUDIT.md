# Paper 1 — citation audit

Every reference added to §II was verified against Crossref (or, where no DOI exists, the primary
archive) on 2026-08-13. Nothing was cited on the strength of a keyword match. Two initial
candidates were dropped because their DOIs did not resolve.

The purpose of §II is **positioning, not survey**: 12 references, each supporting a specific
claim the manuscript already makes.

## Strand 1 — incentive-aware coordination of DERs and demand response

*Manuscript's claim: "our contribution is evaluation methodology rather than a new scheme, and
the arms we compare are existing or natural constructions."*

| citation | exact claim it supports | verified source | DOI | verdict |
|---|---|---|---|---|
| Muthirayan, Kalathil, Poolla, Varaiya | that mechanism design for demand response is an established problem with existing schemes | *IEEE Trans. Smart Grid*, vol. 11, no. 1, pp. 61–73, 2020 | `10.1109/TSG.2019.2917396` | **KEEP** |
| Tsaousoglou, Steriotis, Efthymiopoulos, Makris, Varvarigos | that truthfulness and practicality are pursued jointly in DR mechanism design | *IEEE Trans. Smart Grid*, vol. 11, no. 4, pp. 3119–3130, 2020 | `10.1109/TSG.2020.2965221` | **KEEP** |
| Alahmed, Cavraro, Bernstein, Tong | that decentralized market mechanisms for DER communities are current work | *IEEE Trans. Control Netw. Syst.*, vol. 12, no. 1, pp. 313–324, 2025 | `10.1109/TCNS.2024.3466651` | **KEEP** |
| Morstyn, Farrell, Darby, McCulloch | that aggregating DERs requires incentivizing owners who decide for themselves | *Nature Energy*, vol. 3, no. 2, pp. 94–101, 2018 | `10.1038/s41560-017-0075-y` | **KEEP** |
| Parag, Sovacool | that the prosumer setting is one where the operator recommends rather than compels | *Nature Energy*, vol. 1, no. 4, 2016 | `10.1038/nenergy.2016.32` | **KEEP** |

## Strand 2 — correlated equilibrium and mediated coordination under limited enforcement

*Manuscript's claim: this strand "locates the execution certificate relative to standard
implementation notions."*

| citation | exact claim it supports | verified source | DOI | verdict |
|---|---|---|---|---|
| Aumann | that a mediator issuing private recommendations is the correlated-equilibrium construction | *J. Math. Econ.*, vol. 1, no. 1, pp. 67–96, 1974 | `10.1016/0304-4068(74)90037-8` | **KEEP** |
| Forges | that mediated communication is the general form of that construction | *Econometrica*, vol. 54, no. 6, p. 1375, 1986 | `10.2307/1914304` | **KEEP** |
| Myerson | that standard implementation makes obedience a constraint rather than a priced quantity | *Math. Oper. Res.*, vol. 6, no. 1, pp. 58–73, 1981 | `10.1287/moor.6.1.58` | **KEEP** |
| Satchidanandan, Dahleh | that incentive compatibility sustained by penalties in repeated stochastic games is the nearest existing treatment | *IEEE Trans. Control Netw. Syst.*, vol. 11, no. 1, pp. 295–306, 2024 | `10.1109/TCNS.2023.3280861` | **KEEP** |

## Strand 3 — learning-based mechanism design and permutation-equivariant architectures

*Manuscript's claim: this strand "motivates Deep Sets as the natural size-agnostic
parameterization."*

| citation | exact claim it supports | verified source | DOI | verdict |
|---|---|---|---|---|
| Dütting, Feng, Narasimhan, Parkes, Ravindranath | that learning mechanisms end-to-end from an objective is an established programme | *J. ACM*, vol. 71, no. 1, pp. 1–53, 2024 | `10.1145/3630749` | **KEEP** |
| Zaheer, Kottur, Ravanbakhsh, Póczos, Salakhutdinov, Smola | that permutation-equivariant set architectures are the size-agnostic parameterization used here | *Adv. Neural Inf. Process. Syst. 30*, pp. 3391–3401, 2017 | none in Crossref; verified via arXiv `1703.06114` | **KEEP** |
| Hutchinson, Turan, Alizadeh | that learning under a safety/feasibility constraint in distributed resource allocation is active work | *IEEE Trans. Control Netw. Syst.*, vol. 11, no. 4, pp. 2010–2021, 2024 | `10.1109/TCNS.2024.3372143` | **KEEP** |

## Dropped

| candidate | reason |
|---|---|
| Forges 1986 at `10.2307/1911584` | DOI does not resolve (HTTP 404). The correct DOI is `10.2307/1914304`, verified and used. |
| `10.1109/TSG.2017.2661733` | DOI does not resolve (HTTP 404). No replacement was sought: strand 1 is already supported. |

## Method

`https://api.crossref.org/works/<doi>` for each DOI; title, author list, container, year, volume,
issue and pages read from the response and matched against the intended reference. Deep Sets has
no Crossref record (NeurIPS 2017 proceedings), so it was verified against the arXiv API entry for
`1703.06114`, which returns the same title and the six-author list.
