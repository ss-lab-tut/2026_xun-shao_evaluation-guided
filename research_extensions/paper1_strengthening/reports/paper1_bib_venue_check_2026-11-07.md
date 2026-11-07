# Bibliography and venue findings (accessed 2026-11-07)

Bib checked (read-only): /Users/x-shao/Projects/2026_xun-shao_evaluation-guided/research_extensions/paper1_strengthening/journal_candidate/references.bib

## Task 1: unverified fields

### (a) depaola2016
- DOI 10.1109/TSG.2015.2405338 is registered and resolves (doi.org redirects to https://ieeexplore.ieee.org/document/7055341/). Title and authors match.
- Crossref publisher record (https://api.crossref.org/works/10.1109/TSG.2015.2405338) is an old early-access stub: volume null, issue null, `page: "1-1"`, `published-print: 2015`. OpenAlex is the same (volume/issue null, pages 1-1, year 2015). Crossref therefore does NOT confirm volume, issue or pages.
- Semantic Scholar (https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/TSG.2015.2405338): `"year": 2016, "journal": {"name": "IEEE Transactions on Smart Grid", "pages": "1119-1127", "volume": "7"}`, DBLP key `journals/tsg/PaolaAS16`. No issue given.
- Issue: citing papers' Crossref reference metadata consistently give 7(2):1119-1127 (2016). Examples: Springer 10.1007/s10957-019-01619-3 ("IEEE Trans. Smart Grid 7(2), 1119–1127 (2016)"), 10.1007/s13235-020-00348-x, 10.1007/s00245-019-09592-z, 10.1007/s11424-021-1266-y; Elsevier 10.1016/j.automatica.2019.108647, 10.1016/j.arcontrol.2018.04.008 (issue "2", first-page "1119", volume "7", year "2016").
- Could not reach a publisher page: IEEE Xplore returned no content to WebFetch, dblp has a bot-check wall, researchr refused the connection, flore.unifi.it and core.ac.uk returned 403.
- Verdict: vol. 7, pp. 1119-1127, year 2016 and the DOI are confirmed by Semantic Scholar/DBLP. No. 2 (issue) comes only from consistent citing-paper metadata, so it is NOT confirmed by the publisher. The bib already matches (it has no `number`). Adding `number = {2}` is well supported but has no primary-source confirmation.

### (b) zaheer2017
- Official metadata JSON from proceedings.neurips.cc (https://proceedings.neurips.cc/paper_files/paper/2017/file/f22e4747da1aa27e363d86d40ff442fe-Metadata.json; papers.nips.cc gives the same): `"title": "Deep Sets", "book": "Advances in Neural Information Processing Systems", "page_first": 3391, "page_last": 3401`.
- The official BibTeX (…-Bibtex.bib) has `pages = {}`, `volume = {30}`, `year = {2017}`, editors Guyon et al., `publisher = {Curran Associates, Inc.}`.
- The abstract page shows "Advances in Neural Information Processing Systems 30 (NIPS 2017)" and no pages.
- Verdict: pp. 3391-3401 are confirmed from the official proceedings metadata. dblp was blocked by a bot check, so it was not consulted.

### (c) aid2023
- IDEAS (https://ideas.repec.org/a/ebl/ecbull/eb-25-00271.html): "Rene Aid & Anupama Kowli & Ankur A. Kulkarni, 2025. "Signalling for electricity demand response: When is truth telling optimal?," Economics Bulletin, AccessEcon, vol. 45(4), pages 1850-1859." File URL: http://www.accessecon.com/Pubs/EB/2025/Volume45/EB-25-V45-I4-P161.pdf
- Publisher PDF (accessecon.com, fetched), first page: "Volume 45, Issue 4" … "Citation: Rene Aid and Anupama Kowli and Ankur A. Kulkarni, (2025) ''Signalling for electricity demand response: When is truth telling optimal?'', Economics Bulletin, Volume 45, Issue 4, pages 1850-1859" … "Submitted: May 24, 2025. Published: December 30, 2025."
- DOI: none found. The PDF text has no "doi" string, the IDEAS page has no DOI, Crossref has no record (a bibliographic query returns only SSRN 10.2139/ssrn.4385967 for the 2023 working paper), and a Crossref container-title filter for "Economics Bulletin" returns 0 works.
- Verdict: vol. 45, no. 4, pp. 1850-1859, 2025 are confirmed. The bib already matches. There is no journal DOI. The SSRN DOI 10.2139/ssrn.4385967 belongs to the preprint, not the journal article.

## Task 2: 2026 arXiv preprints
- arXiv API (https://export.arxiv.org/api/query?id_list=2606.25910,2607.04308):
  - koumpis2026 / 2606.25910: v1 only (published = updated = 2026-06-24T14:56:51Z), comment "57 pages, 10 figures", no journal_ref, no arxiv:doi. Authors match the bib.
  - sezer2026 / 2607.04308: v1 only (2026-07-05T13:46:06Z), comment "18 pages, 1 figure", no journal_ref, no DOI. Author Furkan Sezer.
- Crossref and OpenAlex title searches found no published version. OpenAlex lists only the arXiv DOI 10.48550/arxiv.2607.04308. Web searches turned up only arXiv/RePEc copies for Koumpis and nothing for Sezer.
- Verdict: both are still preprints as of 2026-11-07.

## Task 3: Crossref DOI spot-check
- 54 entries have a `doi` field. All 54 are registered at doi.org (handle API returned HTTP 200) and all 54 have a Crossref record.
- Titles: all 54 match. kremer2014 differs only in TeX quotes vs curly quotes.
- Journals: all 54 match (abbreviations are consistent).
- Mismatches:
  1. depaola2016: Crossref year 2015 and page "1-1" (stale early-access deposit) vs bib 2016, 1119--1127. The bib is correct per Task 1(a), so this is a Crossref metadata problem, not a bib error.
  2. forges1986, myerson1986, border1991: Crossref gives only the first page (1375, 323, 1175), which agrees with the bib's start page. This is not a real conflict.
  3. balcan2023: Crossref page "867-867" vs bib "867" (equivalent). Note that the key says 2023 but the year is 2019, which is intentional per the bib comment.
  4. ivanov2023 (DOI 10.65109/asdp7198): title, year and pages 49-57 match, but the Crossref container-title also contains a stray "Proceedings of the Third International Joint Conference on Autonomous Agents and Multiagent Systems - Volume 1". This is a deposit artefact and not a bib error.
- Count: 49 of 54 match on title, year, journal, volume, issue and pages with no flags. The remaining 5 are listed above, and none needs a bib change.

## Task 4: venue rules

### (a) IEEE T-EMPR (IEEE PES)
Pages fetched: https://ieee-pes.org/publications/transactions-on-energy-markets-policy-and-regulation/ (T-EMPR page), https://ieee-pes.org/publications/authors-kit/preparation-and-submission-of-transactions-papers/ (Kit), https://ieee-pes.org/publications/authors-kit/information-for-authors-of-ieee-power-energy-society-transactions-papers/ (Info), https://ieee-pes.org/wp-content/uploads/2025/12/PES-Publications-Policies-12-11-25.pdf (Policies).

- Scope (T-EMPR page): "IEEE Transactions on Energy Markets, Policy and Regulation is a rigorously peer-reviewed journal disseminating relevant knowledge and developments in the organization and structure of rapidly evolving multi-energy supply and demand systems. It publishes articles on energy system frameworks, policies, and regulations, such as multi-tier energy market structures, pricing policies, and auction rules. The Journal promotes the decarbonization of supply, distribution, and demand in multi-energy systems, and drives robust and sustainable investments in resilient and green energy systems considering all stakeholders' needs. Published articles are supported by detailed engineering, economic and policy analyses and assessments of the topics discussed, based on relevant principles, models, techniques and tools."
- Out of scope (T-EMPR page, "Examples of topics out-of-scope"): "Papers whose primary focus is the development of an analysis or optimization technique and address energy markets, policy, and regulation issues only in an incidental manner." and "Papers whose primary focus is the development of a forecasting technique, even if this technique is applied to prices or other market variable." The Kit repeats both.
- In-scope topics include "Design, clearing, pricing and settlement of markets for energy, capacity, flexibility and ancillary services", "Economics of renewables, demand response and storage", "Peer-to-peer and local trading", "Market participation, market power and market monitoring", "Bidding strategies", "Retail tariff design".
- Page limit at submission (T-EMPR page): "Transactions papers are limited to 10 pages at first submission. Papers exceeding 10 pages will be returned without review. Revised papers submitted in response to Revise and Resubmit decisions may exceed 10 pages." Policies PDF: "All transactions and OAJPE papers must adhere to the 10 page limit upon initial submission. Review papers for the transactions can be 12 pages upon first submission 10 pages and 2 for references)".
- Final length and charges (T-EMPR page): "For papers submitted 1 January, 2024 or later the overlength page charges are $250 per each page in excess of the first 12 published pages." Kit: "If an accepted paper's final page count exceeds 12 pages and the paper was submitted January 1, 2024 or later, the authors MUST pay overlength page charges ($250 per additional page)". Info: "Payment of these charges is not negotiable or voluntary." The voluntary charge is "$110 per page, for the first 12 published pages".
- Supplementary material / online appendix (Kit, Upload Manuscript step): "(Note: PES does not allow the submission of supplementary material.)". The only extra item allowed is a graphical abstract: "The Transactions accept graphical abstracts and they must be peer reviewed." The consequence is that a separate PDF of proofs is not allowed, so proofs must sit inside the 10-page manuscript. No PES page found states explicitly how appendices count. That an appendix counts toward the 10 pages is inferred from the single-manuscript rule and is not confirmed in so many words.
- Paper types: Transactions papers (regular), review papers (Policies: 12 pages at first submission, "10 pages and 2 for references") and Power Engineering Letters. The Kit says: "The Power Engineering Letters Section in each of the PES Transactions offers a vehicle that speeds publication of new results" … "Original submissions are limited to 3 formatted pages. Revisions are limited to 3.5 pages." … "All new submissions must be uploaded to the IEEE Power Engineering Letters Author Portal Submission Site". The T-EMPR page itself does not list article types, and the ATYPON portal's article-type list was not fetched.
- Note: one WebSearch summary claimed the PES limit is 8 pages. The fetched official pages say 10 pages, and 8 pages appears only as the pre-2023 overlength threshold.

### (b) IEEE TCNS (IEEE CSS)
Pages fetched: https://ieeecss.org/publication/transactions-control-network-systems (Aim & Scope) and https://ieeecss.org/publication/transactions-control-network-systems/information-authors (Information for Authors).

- Scope: "The IEEE Transactions on Control of Network Systems is committed to the timely publication of high-impact papers at the intersection of control systems and network science. In particular, the journal addresses research on decision and control systems characterized by a distributed or networked architecture, spanning modeling, analysis, estimation, design, and implementation, with an emphasis on analytical foundations. Topics covered by this journal include collaborative control, distributed learning, multi-agent systems, distributed optimization, control of collective behavior, distributed estimation, dynamical systems over graphs, coevolutionary networks, synchronization, large-scale complex systems, and control with communication constraints. Application areas relevant to control of network systems include smart infrastructure, … power systems, sensor networks, social networks, and cyber-physical social systems."
- Submission length: "This file should be in a double-column format, in the IEEE Transactions 10-point font and no more than 12 pages in length including all figures, tables, references and author biographies." and "Authors may submit up to 12 pages in length (in the double-column format) structured as follows: main paper up to 10 pages and an appendix up to 2 pages which can contain proofs and/or examples. The entire manuscript should be up to a maximum of 12 pages and submitted as a single pdf file. Papers that exceed 12 pages in length in the double-column format will not be considered."
- Final: "should not exceed 12 pages including all figures, illustrations, and author(s) bios. Any paper that exceeds 10 pages is subject to overlength charges." The charge amount is not stated on the page.
- Supplementary material: "Supplementary material(s): These are to be one of two cases: The final conference version if the paper is an expansion of a prior conference publication. The complementary part of any two-part paper." It also says "You will be given the option to upload additional files (e.g., supporting material with your manuscript)". Consequence: an online appendix or separate proofs PDF is not one of the two listed cases, so proofs must go in the at-most-2-page appendix inside the 12 pages.
- Paper types: the page describes only regular papers. No technical note or letter category was found on it.
- Template: "As of 2018, TCNS has switched to the Alternate Transactions Articles template … there are is no page length difference between the two templates."

General IEEE Author Center (https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/prepare-supplementary-materials/): "Supplementary files should be labeled as supplementary and uploaded as separate files during article submission." This is generic, and the journal-specific rules above override it.
