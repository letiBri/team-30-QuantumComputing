# Step 6 · From the quadrant to one move for Dell

**Project Work · Innovation Management · A.Y. 2026/27 · Team 30 · Quantum computing for Dell**

This file is the managerial half of Step 6. The data half is `notebooks/STEP6_dell_portfolio_fit.ipynb` (Dell's portfolio, the gap with the candidates, the patent evidence for VRIO); here we put those numbers together with what we found on Dell, the candidates and the market, and we turn them into one recommendation. It follows the three parts of the Step 6 lecture: **choose, explain, recommend**.

Facts on companies (valuations, deals, partnerships) were checked on 8 December 2026; sources at the end. Patent numbers come from PATSTAT (PROD), cohorts up to 2022.

---

## 0. The answer in one sentence

**Dell should ally with D-Wave, a robust Leader of the quadrant that brings the quantum hardware Dell lacks, through a co-development agreement for a Dell-integrated on-premises hybrid system, backed by a minority equity stake with a right of first negotiation, and not (yet) through an acquisition.**

---

## 1. Why should Dell care about quantum computing?

The lecture gives three possible reasons for a client to care about a sector. For Dell two of them hold at the same time.

**Complementary assets.** A quantum processor (QPU) never works alone: it needs classical servers to prepare the circuits, read the results, decode the errors in real time and schedule the jobs. This is what Dell sells. Dell's own message is that the near future is *hybrid quantum-classical computing*, with QPUs next to CPUs and GPUs in the data centre, and it states openly that it does not develop quantum processors. The more QPUs reach the data centre, the more servers, storage and networking are sold around them: the sector makes Dell's assets more valuable.

**A threat to the core business.** If QPUs are sold as closed systems, the classical half is chosen by whoever owns the QPU. And this is already happening around Dell's competitors and suppliers:

| Deal | When | What it means for Dell |
|---|---|---|
| Quanta Computer, one of Dell's own server manufacturers, invests \\$35M in Rigetti; the two commit more than \\$100M each to superconducting quantum computing | 2025 | a server maker is getting inside a QPU roadmap |
| Nvidia invests in PsiQuantum (Series E, \\$7B valuation) | 2025 | the GPU vendor is a shareholder of a QPU maker |
| AMD plans an equity stake in PsiQuantum and co-designs the CPUs, GPUs and FPGAs of its machines | Nov 2026 | the CPU vendor locks in the classical side of a utility-scale quantum computer |
| The US Department of Commerce plans minority stakes in nine quantum firms, including \\$100M in PsiQuantum | 2026 | public money is choosing national champions |

The classical half of the future quantum data centre is being assigned now, through equity and co-design. Dell has partnerships (IonQ since 2022, demonstrations with Equal1, QuEra, IQM and Nvidia), but **no equity tie and no co-design agreement with any QPU maker**. This is the strategic gap our recommendation has to close.

---

## 2. Dell AS-IS → TO-BE

### 2.1 What the patents say (notebook, sections 2-3)

- Dell (with EMC) is a large patentee: **23,054 families** with priority 2000-2022, three quarters in G06F (storage, servers, systems management), 22% in H04L (networking), 6% in H05K (enclosures and cooling).
- Quantum is **0.14%** of it: **33 families**, 30 of them with priority 2022, so a programme that has just started.
- All 33 are **software for hybrid quantum-classical computing**: orchestration of quantum jobs, circuit cutting, QPU slicing and queueing, simulation on classical hardware, transpilation. **None** is about qubit devices, cryogenics or photonics.

### 2.2 The AS-IS → TO-BE map

As in the lecture, each row is one of Dell's technologies; *appropriability* is how much of the value Dell keeps, *competitive position* goes from basic (everybody has it) to differentiating.

| Dell technology | Appropriability (AS-IS) | Position (AS-IS) | TO-BE | What must change |
|---|---|---|---|---|
| Servers, storage, networking for HPC and AI (PowerEdge, AI Factory) | medium: hardware is copied quickly, brand and installed base protect it | differentiating (AI servers are the growth engine) | the **default classical side of QPUs** in enterprise and sovereign data centres | a validated, co-designed integration with at least one QPU maker |
| Orchestration of hybrid jobs (Quantum Intelligent Orchestrator, 33 families) | high: patented and recent | basic → differentiating, but only if there are QPUs to orchestrate | the layer that schedules **Dell-integrated** QPUs, of any modality | privileged access to a QPU roadmap to build on |
| Quantum simulation on classical hardware | low: many offer it (Nvidia cuQuantum, cloud providers) | basic | keep as entry product | nothing: a market, not a competence |
| QPU hardware (qubits, cryogenics, control) | none | absent | **access** to it, without becoming a QPU maker | **the gap**: ally or buy |

The target is the company that moves the last row and, through it, the first two.

---

## 3. Choose: one company

### 3.1 From 21 firms to 5 candidates (Step 5)

The quadrant is very stable across six versions (present score with and without volume × three future scores). Ten Leaders, one Challenger (Rigetti), one Visionary (Origin Quantum). For Dell we added a feasibility filter:

- **partners, not targets**: IBM, Google, Microsoft, Intel, Northrop Grumman, Toshiba, Wells Fargo, Bull. They are groups many times bigger than their quantum business, and some are Dell's competitors (IBM in servers and storage, Bull/Eviden in HPC) or suppliers (Intel, Microsoft);
- **out of reach**: the eight Chinese firms. Since January 2025 US rules restrict and in some cases prohibit US investment in Chinese quantum-technology firms, and most of them work on quantum key distribution, far from Dell's needs;
- **candidates**: IonQ, D-Wave, 1QBit, PsiQuantum (Leaders) and Rigetti (Challenger).

The lecture links acquisitions to Visionaries (small, promising, affordable). Here the only Visionary is Chinese: every reachable firm is already strong today, and priced accordingly. This shapes the form of the deal (section 5).

### 3.2 From 5 candidates to 1 (notebook, sections 4-6)

| Candidate | Overlap with Dell | Hardware Dell lacks | Quadrant (robustness) | Rare stronghold in CPC | Market value |
|---|---|---|---|---|---|
| 1QBit | 0.61 | 3% | Leader (6/6) | none | private, small |
| PsiQuantum | 0.44 | 68% | Leader (6/6) | non-linear and integrated photonics | private, \\$7-10.5B |
| IonQ | 0.59 | 30% | Leader (6/6) | particle and ion trapping | about \\$16B |
| Rigetti | 0.64 | 63% | **Challenger** (0/6 Leader) | none | about \\$2.5B |
| **D-Wave** | **0.46** | **64%** | **Leader (6/6)** | **Josephson-junction devices, quantum nanotech** | about \\$7-10B |

- **1QBit** is a software company like Dell: buying it would duplicate the orchestration Dell already patents.
- **PsiQuantum** is the most complementary, but the least close to Dell, and its classical side is already taken (Nvidia and AMD are shareholders, AMD co-designs its control hardware).
- **IonQ** is Dell's partner since 2022 and a Leader, but in patents it adds less hardware than the others, and at about \\$16B, while buying companies itself (Oxford Ionics, ID Quantique, SkyWater and others), it is too big to buy.
- **Rigetti** has the best overlap and the lowest price, but its vision is below the median in all six maps, it has no rare stronghold (superconducting circuits are the crowded mainstream), and Quanta, which builds servers for Dell, is already its shareholder and co-developer: an IP-leakage risk Dell would have to manage from day one.
- **D-Wave** passes every filter.

### 3.3 The choice: D-Wave

D-Wave is a robust Leader (present 81, future 123), its hardware is rare and costly to imitate, it fills the layer Dell lacks (64% of its families are in qubit devices) with enough shared software (64%) for Dell's engineers to absorb it, and no server maker or chip vendor has yet tied itself to it. It also fits Dell's customers today: D-Wave already sells **on-premises systems** to HPC centres (Jülich, Davidson Technologies), its Advantage2 machine draws about 12.5 kW, and more than 100 organisations use its technology, so a joint Dell offer has buyers now and not only in ten years.

---

## 4. Explain: does D-Wave have a sustained advantage, and does it fit Dell?

### 4.1 VRIO

| | Question | Evidence | Answer |
|---|---|---|---|
| **V** | Does it create value? | Leader in all six maps; present score 6th of 21 (influence, success, globalization); future score 5th; commercial systems in use since 2011, revenue growing | **yes** |
| **R** | Do few competitors have it? | the only one of the 21 firms filing in Josephson-junction devices H10N 60/124 (100%); 71% of G06N 3/0495 and 65% of Y10S 977/933; by its own account the only company building both annealing and gate-model machines | **yes** |
| **I** | Is it costly to imitate? | 25 years of experience (first family in 2000, the others 2011-2015), the broadest scope of the candidates (41 CPC subclasses), its own superconducting fabrication know-how | **yes** |
| **O** | Is the firm organised to exploit it? | cloud service (Leap) and on-premises sales, a growing commercial organisation, a chief science officer coming from Quantum Circuits; but losses are high and the integration of Quantum Circuits is under way | **partly** |

Three clear yes and one partial: **a sustained advantage, with an organisation still being built**. This is exactly the kind of target where a partner with a large sales and service organisation, like Dell, adds value.

### 4.2 Scope, size, experience, ambidexterity

| Characteristic | D-Wave | Why it matters for Dell |
|---|---|---|
| **Scope** | 41 CPC subclasses, three stack layers (devices, software, some control) | it can deliver a whole system, not only a chip |
| **Size** | about 12 families a year in 2019-2022, 179 inventors | small enough to work with closely, but its market value makes a full purchase expensive |
| **Experience** | first family in 2000 | the longest track record of the sector: lower technology risk than younger firms |
| **Ambidexterity** | strong present and future, 20% of new combinations in its newest filings | it exploits annealing today and explores gate-model computing: Dell gets a product now and an option on the future |

### 4.3 Core, non-core specialised, or non-core generic for Dell?

Following the lecture, the stance decides the move. QPU hardware is **not core** for Dell: Dell's advantage is, and will remain, classical infrastructure and the orchestration around it, and Dell itself says it does not want to build quantum processors. But it is **not generic** either: it cannot be bought off the shelf, the integration between QPU, servers, cooling and orchestration must be designed together, and whoever does it first sets the interfaces. So for Dell D-Wave's competence is **non-core and specialised → share it: ally, co-develop**, with an option to make it core later if the market proves that QPUs become a standard component of the data centre.

---

## 5. Recommend: the form of the deal

### 5.1 The options

| Form | Fit with Dell and D-Wave | Verdict |
|---|---|---|
| **Acquisition** | full control, fastest route; but the competence is not core, D-Wave is a Leader valued at about \\$7-10B for revenues of tens of millions, and in a contested and volatile market the winner's curse is very likely. Integration would also break D-Wave's openness to other server makers | **no, not now** |
| **Corporate venturing** (minority stake) | a window on the technology and an option to buy later, at limited cost; gives Dell a seat at the table where AMD, Nvidia and Quanta already sit with other QPU makers | **yes, as support** |
| **Joint venture** | a new company only makes sense for very large, long projects; the market for on-premises QPUs is still small | **no** |
| **Alliance / co-development** | complementary assets (D-Wave's QPUs, Dell's servers, cooling, orchestration, sales and service), speed, no transfer of ownership; the lecture's fit for non-core specialised competences | **yes, the core of the deal** |

### 5.2 Our recommendation and its timing

**Dell should sign a co-development and go-to-market alliance with D-Wave, backed by a minority equity stake with a right of first negotiation.** In three phases:

1. **Now (0-12 months): co-develop and sell.** A Dell-validated on-premises hybrid system: D-Wave Advantage2 next to PowerEdge servers, Dell storage and networking, and Dell's Quantum Intelligent Orchestrator routing jobs between annealing, simulation and GPUs. Dell sells and services it through its HPC, government and enterprise channels; D-Wave keeps its QPU IP. A minority stake (a few percent), with a board observer and a right of first negotiation on any change of control.
2. **Next (1-3 years): extend to gate-model.** Joint work on the integration of D-Wave's gate-model systems (from Quantum Circuits) in the same racks and with the same orchestrator. Milestones written in the contract: gate-model availability, joint deployments, revenue shared.
3. **Later (3+ years): decide.** If QPUs become a standard component of the data centre and D-Wave's gate-model roadmap holds, Dell can use its right of first negotiation to increase the stake or acquire, with a walk-away price fixed in advance. If not, Dell has lost little and keeps a commercial partnership.

The alliance stays **non-exclusive on Dell's side**: Dell's orchestrator is valuable precisely because it can schedule any QPU, so Dell keeps working with IonQ and the others. The difference is that with D-Wave Dell has co-design, equity and a seat at the table.

### 5.3 Risks and how to manage them

| Risk | What could happen | How to manage it |
|---|---|---|
| **Technology** | annealing stays a niche, gate-model arrives late | phases with milestones; non-exclusive orchestrator; the stake is an option, not a bet of the whole company |
| **Price (winner's curse)** | paying too much in a hyped market (D-Wave is valued at hundreds of times its revenue) | no acquisition now; a small stake; a walk-away price set before any later bid |
| **IP and governance** | leakage of D-Wave's or Dell's know-how, disputes on jointly developed IP | rules on background, foreground and later knowledge written in the contract; a joint steering committee |
| **Freedom to operate** | joint products infringing third-party patents (IBM, Google and others patent heavily in superconducting hardware and orchestration) | a freedom-to-operate search on the joint system before launch |
| **People** | key D-Wave scientists leave after the deal | no integration, so D-Wave's culture and incentives stay; joint teams on the integration only |
| **Regulation** | foreign-investment review (D-Wave has Canadian roots and US listing); export controls on quantum technology | legal review of the stake; sales through Dell's existing export-compliance processes |

---

## 6. What patent data cannot see

- **Secrecy and speed.** Quantum software and system integration are partly protected by secrecy, and much of the 2023-2026 activity is not yet in PATSTAT (our cohorts stop at 2022). The quadrant describes the inventions of 2019-2022, not the products on sale today.
- **The backtest.** In Step 4 no future score anticipated the firms' future influence with statistical confidence; the rule-based recipe was the best point estimate. The future axis is a transparent, structured judgement, not a forecast, and the recommendation does not rest on it alone.
- **Valuations.** The candidates are valued at hundreds of times their revenue. Patents say what a firm knows, not what it is worth: the price needs a proper valuation, outside the scope of this work.
- **People.** In a field this young the competence lives in a few hundred physicists and engineers. Inventor counts are a proxy; keeping the key inventors is the first condition of any deal.

---

## Sources

- Dell, *Quantum Computing Solutions* (dell.com/quantum-computing) and *Dell Technologies at CES 2026* blog: hybrid quantum-classical strategy, "Dell does not develop quantum processors", Equal1, QuEra, IQM, Nvidia demos.
- IonQ blog and Dell solution brief: IonQ-Dell hybrid platform (2022).
- Dell Technologies, fiscal 2026 results (26 February 2026): revenue \\$113.5B.
- Rigetti press releases (27 February and 30 April 2025): collaboration and \\$35M investment by Quanta Computer; Rigetti FY2025 results; market capitalisation from Trefis (November 2026).
- D-Wave press releases: acquisition of Quantum Circuits (January 2026), on-premises systems and Jülich (February 2025), Advantage2 general availability (May 2025), Davidson Technologies (November 2025); market value from Fortune (February 2026) and Trefis (July 2026).
- PsiQuantum: Bloomberg (September 2025, \\$7B, Nvidia); SmartCompany and Sacra ($10.5B); The Quantum Insider and Quantum Computing Report (November 2026, AMD stake); Communications Today (US Commerce stakes).
- IonQ: Finviz/Nasdaq (acquisitions, market capitalisation around \\$16B), Yahoo Finance (SkyWater).
- US Treasury Outbound Investment Rule (28 October 2024, in force 2 January 2025): DLA Piper, Orrick, AIP summaries.
- Course material: *Step 6: Matching the client's needs* (Ascione, 7 December 2026); Cantamessa, lectures on technology strategy.
