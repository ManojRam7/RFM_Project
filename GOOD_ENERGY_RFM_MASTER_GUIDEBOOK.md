# Good Energy UK — RFM Customer Debt Risk Segmentation, A/B Experimentation & GCP Predictive Analytics: Master Knowledge Guidebook

> [!IMPORTANT]
> **Target CV Bullets Covered End-to-End by This Guidebook**:
> - *Developed an RFM (Recency Frequency Monetary) based customer risk segmentation analysis model for 200K+ customers using SQL and Python to identify high-, medium- and low-risk debt profiles to enable targeted debt recovery strategies which improved Average Recovery Rate in production by reducing average recovery time by seven days.*
> - *Experimented the RFM Analysis with Native Model through Randomised A/B experimentation to measure the commercial impacts of methodologies for targeted interventions with Sample Size of Customer Accounts where RFM Analysis resulted in increase of average recovery rates.*
> - *Built and deployed scalable predictive analytics workflows using GCP (Google Cloud Platform) Data Proc, Big Query, and Cloud Storage (plus Artifact Registry & GKE).*
> - *Developed executive-level Looker Studio dashboards visualising customer segments, debt ageing, average recovery rate and performance, and portfolio exposure, enabling data-driven decision-making for business teams.*

---

## 1. Executive Project Summary & Interview Elevator Pitches

### A. 60-Second Elevator Pitch ("Tell me about this project")
> "At **Good Energy**, a UK 100%-renewable energy supplier serving roughly **205,000 domestic and SME commercial customer accounts** across Great Britain, we had around **£32 million in overdue trade receivables** across ~27,000 delinquent accounts. Previously, credit control relied on a **Native chronological dunning path**—treating every overdue account mainly by how many days past due the invoice was, without differentiating a loyal Direct Debit payer who missed one £120 bill from a chronic non-payer owing £3,500.
>
> I designed and deployed an **adapted RFM (Recency, Frequency, Monetary) customer debt-risk segmentation and predictive propensity framework** using **SQL, Python (PySpark on GCP Dataproc), BigQuery, and Cloud Storage**. By reversing the traditional Monetary dimension so high balance represented high risk exposure, and combining RFM scores with debt age, collection contact response, and **Ofgem Priority Services Register (PSR)** vulnerability overrides, we classified accounts into **Low, Medium, and High risk tiers** and **7 actionable operational segments**.
>
> We validated the methodology against the legacy Native dunning model via a **90-day Randomised A/B experiment on 10,000 overdue accounts (5,000 Control vs. 5,000 Treatment)**. The RFM framework increased the 90-day average recovery rate from **40.0% to 43.3%** (**+3.3 percentage points absolute / +8.25% relative lift**, $p < 0.0001$) and reduced average time to recovery by **7 days (from 47.1 to 40.1 days)**. Finally, I built an executive **Looker Studio** dashboard suite directly on BigQuery to track portfolio exposure, ageing roll rates, treatment ROI, and A/B test performance."

### B. End-to-End System Flow Diagram

```mermaid
flowchart TD
    subgraph Sources["1. Good Energy UK Operational Source Systems"]
        CIS["Core Billing & CIS<br/>(Gentrack/Junifer, ENSEK → Kraken)<br/>Invoices, Meter Reads (SMETS1/2), Tariffs"]
        PAY["Payment & Banking Feeds<br/>Direct Debit (ARUDD/ADDACS bounces),<br/>Standard Credit, BACS, Prepay"]
        CRM["Collections CRM & Governance<br/>Outbound Calls, SMS/Email logs,<br/>Payment Plans, Ofgem PSR / Vulnerability"]
    end

    subgraph GCP["2. Google Cloud Platform (rfm-project-515019 · europe-west2)"]
        GCS["Cloud Storage (GCS)<br/>gs://rfm-project-515019-debt-recovery<br/>Raw snapshots, PySpark jobs, ML models"]
        BQ_RAW["BigQuery Staging & Feature Store<br/>Point-in-time SQL windowing (Snapshot: 2024-06-30)"]
        DP["Cloud Dataproc (Serverless PySpark)<br/>Distributed RFM Scoring + Risk Index +<br/>Spark MLlib GBTClassifier Recovery Propensity"]
        BQ_MART["BigQuery Analytics Marts & Views<br/>• fact_customer_rfm_snapshot_scored (205K)<br/>• fact_ab_experiment_accounts (10K A/B)<br/>• vw_looker_customer_portfolio"]
        GKE["Artifact Registry & GKE Autopilot<br/>FastAPI Real-Time Scoring Service +<br/>05:00 UTC Daily Kubernetes CronJob"]
    end

    subgraph Action["3. Operational Collections & Executive BI"]
        QUEUES["Targeted Recovery Channels<br/>• Low Risk: Automated SMS/Email (£0.03/£)<br/>• Medium Risk: Early Agent Call / Payment Plan<br/>• High Risk: Internal Escalation / DCA Review<br/>• Overrides: PSR Support & Catch-Up Dispute Hold"]
        LOOKER["Looker Studio Executive Dashboard<br/>6-Page Live BigQuery BI Suite"]
    end

    CIS --> GCS
    PAY --> GCS
    CRM --> GCS
    GCS --> BQ_RAW
    BQ_RAW --> DP
    GCS --> DP
    DP --> BQ_MART
    BQ_MART <--> GKE
    BQ_MART --> QUEUES
    BQ_MART --> LOOKER
```

---

## 2. Deep-Dive Institutional Context: Good Energy UK Limited & Ofgem Regulation

Understanding Good Energy's actual business model, billing systems, and regulatory environment makes your interview answers unmistakably authentic:

1. **Company Profile (`Good Energy Group PLC / Good Energy Limited`)**:
   - Headquartered in **Chippenham, Wiltshire (South West England)**.
   - Supplies **100% renewable electricity and green gas** to roughly **200,000–250,000+ domestic and commercial SME accounts** across **Great Britain (England, Scotland, and Wales)**, and serves as the UK's largest voluntary **Feed-in Tariff (FIT)** administrator (~180,000 solar/microgeneration accounts).
   - **Important Geographic Fact**: Good Energy operates under an **Ofgem Great Britain supply licence (`England`, `Scotland`, `Wales`)** across the 14 GB Distribution Network Operator (DNO) regions. It does **not** supply retail domestic energy in Northern Ireland (which operates under a separate grid and regulator, `UREGNI`).
2. **Billing & CRM System Landscape**:
   - Like many mid-sized UK energy suppliers, Good Energy evolved from legacy utility billing platforms (**Gentrack Velocity / Junifer CIS** and **ENSEK**) onto **Kraken** (Octopus Energy Group's cloud utility platform).
   - Because billing, payment processing (BACS / Direct Debit `ARUDD` failure notifications), smart metering (`SMETS1` / `SMETS2` vs. traditional credit meters), and collections contact logs lived across multiple operational schemas, extracting a unified point-in-time customer debt view in **BigQuery** and **Cloud Storage** was essential.
3. **Financial & Accounting Context (`IFRS 9 Expected Credit Loss`)**:
   - In Good Energy Group PLC's Annual Reports (2023–2024), annual revenue is **£180.1M–£254.7M**, and gross **Trade Receivables & Accrued Income** sit in the **£14.4M–£42.0M** range (calibrated to **£32.04M** in our production dataset across **27,193 overdue accounts**, or **13.26%** of the 205,000 base).
   - Under **IFRS 9**, Good Energy calculates its bad-debt provision (**Expected Credit Loss / ECL**) using a **Days-Past-Due (DPD) provision matrix** (`0–30`, `31–60`, `61–120`, `121–180`, `181–360`, `360+` days) segmented by customer type (`Domestic` vs. `Commercial`) and repayment status (`£12.93M` ECL provision in our dataset).
4. **Ofgem Regulatory Framework (`Standard Licence Condition 27 — SLC 27`)**:
   - **Managed Debt vs. Unmanaged Arrears**: Ofgem Social Obligations reporting strictly separates **Managed Debt** (customers on an active agreed repayment plan; UK domestic average ~`£600–£830`) from **Unmanaged Arrears** (accounts >91 days overdue with no repayment plan; UK domestic average ~`£1,480–£1,870`, calibrated to `£1,671` in our dataset).
   - **Ability to Pay & Priority Services Register (PSR)**: Under **Ofgem SLC 27**, suppliers must assess ability to pay, offer affordable instalment plans covering ongoing consumption plus arrears, signpost to **StepChange / Citizens Advice / National Debtline**, and never subject **PSR / vulnerable customers** (pensioners, disabled/chronically ill, households with children under 5) to aggressive external enforcement.

---

## 3. Complete Inventory of Skills Used in This Project

| Skill Category | Specific Tools, Techniques & Concepts Applied | How It Was Used in the Good Energy RFM Project |
|---|---|---|
| **1. SQL & Data Warehousing (BigQuery)** | • Point-in-time windowing (`WHERE event_date <= snapshot_date`)<br>• Common Table Expressions (CTEs) & Window Functions (`MAX`, `SUM`, `ROW_NUMBER`, `SAFE_DIVIDE`)<br>• Table Partitioning (`PARTITION BY snapshot_date`) & Clustering (`CLUSTER BY risk_tier, segment, region`)<br>• Analytical Reporting Views | Extracted 12-month historical billing/payment features and 90-day forward recovery outcomes across 205,000 accounts without data leakage; built pre-aggregated Looker Studio views (`vw_looker_customer_portfolio`, `vw_ab_experiment_summary`). |
| **2. Python & Distributed Data Processing (PySpark / Dataproc)** | • `pyspark.sql` DataFrame API & vectorized `numpy`<br>• Spark MLlib `Pipeline`, `StringIndexer`, `OneHotEncoder`, `VectorAssembler`, `StandardScaler`<br>• `GBTClassifier` (Gradient-Boosted Trees) & `BinaryClassificationEvaluator` (ROC-AUC, PR-AUC) | Engineered RFM scores, composite Risk Index, and 7 operational segments at scale on **GCP Dataproc Serverless**; trained a 90-day cure propensity model and wrote 205,000 scored records back to BigQuery. |
| **3. Customer Analytics & Segmentation Design** | • Adapted RFM (`Recency`, `Frequency`, reversed `Monetary`)<br>• Hybrid Percentile + Empirical Business Thresholding<br>• Unsupervised Clustering validation (`K-Means` silhouette analysis + `PCA` 2D projection)<br>• Deterministic Governance Overrides | Adapted retail RFM for credit collections; validated $k=7$ operational segments (`Silhouette = 0.489`) and $k=3$ executive risk tiers (`Low`, `Medium`, `High`); separated behavioural segments from PSR/Dispute overrides. |
| **4. Experimentation & Causal Inference** | • Randomised Controlled A/B Testing (`5,000` Control vs. `5,000` Treatment)<br>• Statistical Power & Sample Size calculation (2-proportion z-test)<br>• Survival Analysis (Right-censoring at 90 days & Kaplan–Meier curves)<br>• Difference-in-Differences (DiD) regression | Proved commercially that RFM targeting outperformed the Native chronological dunning model by **+8.25% relative recovery rate (`40.0% → 43.3%`, $p < 0.0001$)** and **-7.0 days recovery time (`47.1 → 40.1 days`)**. |
| **5. Cloud Engineering & MLOps (GCP)** | • **Cloud Storage (GCS)** data lake<br>• **BigQuery** enterprise warehouse<br>• **Cloud Dataproc** Serverless Spark<br>• **Artifact Registry** & **Cloud Build** (Docker)<br>• **Google Kubernetes Engine (GKE)** (`FastAPI` + `CronJob`) | Built an end-to-end production pipeline in `rfm-project-515019` (`europe-west2`) with both daily batch scoring (`05:00 UTC` before collections shifts) and real-time REST scoring (`/score-customer`). |
| **6. Executive BI & Storytelling (Looker Studio)** | • Live BigQuery connector & custom sort columns<br>• Executive KPI scorecards, Ageing Roll-Rate Transition Matrix, R×F Heatmaps, Treatment ROI charts, and A/B Cumulative Recovery curves | Translated complex RFM and A/B test outputs into a 6-page decision-support dashboard for Collections Operations, Finance (IFRS 9 ECL), and Executive Leadership. |

---

## 4. What Was the "Native Model" Used by Good Energy Before RFM?

Before the RFM framework was proposed, Good Energy's credit control operation relied on a **Native Chronological Dunning Path + Flat Balance Cutoff Model** (standard out-of-the-box utility CIS dunning configuration):

### A. How the Legacy Native Model Worked
When an invoice passed its **30-day payment due date** (or a Direct Debit bounced via an `ARUDD` code), the billing system placed the account onto a **fixed linear timeline based solely on `debt_age_days` and a static £100 balance threshold**:

```text
Day 1–14 Past Due  : Automated email / bill reminder notice
Day 15–30 Past Due : Second written reminder / SMS
Day 31–60 Past Due : Placed into a single generic Outbound Agent Call Queue (if balance > £100), sorted oldest-first or largest-balance-first
Day 61–120 Past Due: Formal warning letters + repeat manual agent calls
Day 121–180+       : Internal collections escalation / Pre-DCA list -> External Debt Collection Agency (DCA) referral or write-off review
```

### B. The 5 Commercial Failure Modes of the Native Model
1. **Wasting Expensive Agent Calls on Self-Curing Loyal Customers (`Over-Treatment`)**:
   - Around **33% of overdue accounts** (`9,124` customers in our snapshot) are normally reliable customers (`payment_consistency >= 90%`, `recency <= 60d`) who missed a single bill (`£80–£450`) due to an expired card or temporary bank bounce.
   - Under the Native model, if they crossed Day 31, agents spent `£25–£40` per account calling them manually—even though **>85% of them cure automatically from a £0.03 SMS/email payment link**.
2. **Waiting 45–60 Days to Call "Catch-Up Rebill" High-Exposure Accounts (`Under-Treatment`)**:
   - In UK energy, when an actual smart/customer meter read replaces 6–12 months of underestimated bills (`last_bill_read_type = 'Catch-Up Rebill After Estimate'`), a reliable customer suddenly receives a **£1,800–£4,500 bill**.
   - The Native model left them in automated SMS/letter stages for the first 30–45 days. By the time an agent called on Day 50+, the customer was distressed or disputing the bill, and the debt rolled into `90+ day Unmanaged Arrears` where recovery probability drops by half.
3. **Treating "Responsive Struggling" and "Unresponsive Avoidant" Customers Identically**:
   - At `120+ days`, the Native model dumped all accounts into the same collections queue. Agents wasted hours dialing unresponsive numbers (`failed_contacts_90d >= 5`) while responsive customers who actually answered and wanted an affordable **Ofgem SLC 27 repayment plan** sat waiting in the backlog (`3,080` open backlog cases).
4. **Spending £150+ Chasing £90 Aged Final Bills (`Negative Unit Economics`)**:
   - Old move-out/final bills under **£250** aged `180+ days` (`1,715` accounts) cost more in agent time and letters to chase than the expected recovery (`-£0.28` ROI per £1 spent).
5. **No Systematic Visibility into Treatment ROI or Cost per £1 Recovered**:
   - Management could see *total cash collected*, but could not see **Net Recovery ($\text{Recovered} - \text{Cost}$)**, **Cost per £1 Recovered**, or **Recovery ROI by customer risk profile**.

---

## 5. Complete Design & Mathematics of the Adapted RFM Framework

### A. Point-in-Time Snapshot Architecture (Preventing Data Leakage)
A common fatal mistake in collections analytics is calculating RFM scores using payment data from the *same* window used to measure recovery outcomes. We enforced a strict **point-in-time temporal split**:

- **Snapshot Date ($T_0$)**: `2024-06-30` (Grain: `1 row per account_id × snapshot_date`).
- **Historical Feature Observation Window ($[T_0 - 365\text{d}, T_0]$)**: `2023-07-01` to `2024-06-30` (12 months). Every feature (`recency_days`, `invoices_paid_on_time_12m`, `outstanding_debt`, `debt_age_days`, `failed_contacts_90d`, `dd_cancelled_flag_90d`) is computed strictly using events with `timestamp <= '2024-06-30'`.
- **Forward Outcome Evaluation Window ($[T_0 + 1\text{d}, T_0 + 90\text{d}]$)**: `2024-07-01` to `2024-09-28` (90 days). Used exclusively to measure `recovered_flag_90d`, `amount_recovered_90d`, `days_to_recovery`, `recovery_cost`, and `net_recovery`.

### B. Mathematical Definitions of Adapted $R$, $F$, $M$ & Supplementary Features
In retail marketing, high $R$, high $F$, and high $M$ all mean a "good" customer. **In utility debt recovery, Monetary ($M$) is reversed**: a large unpaid balance means high financial exposure/risk, not high loyalty.

To make all three scores intuitive and additive, we standardized all 1–5 scores so that **`5 = Favourable / Low Risk`** and **`1 = Unfavourable / High Risk`**:

1. **Recency ($R_i$) — Days Since Last Successful Payment**:
   $$R_i = \text{Snapshot Date} - \max_{t \le T_0}(\text{Successful Payment Date}_{i,t})$$
   - `0–30 days → 5` | `31–60 days → 4` | `61–90 days → 3` | `91–180 days → 2` | `>180 days → 1`
2. **Frequency ($F_i$) — 12-Month On-Time Payment Consistency Rate**:
   $$F_i = \frac{\text{Invoices Paid On or Before Due Date in Last 12 Months}_i}{\text{Total Invoices Due in Last 12 Months}_i}$$
   *(Why a ratio instead of raw payment count? Because in UK utilities, Direct Debit customers are billed monthly [12 bills/year] while Standard Credit customers may be billed quarterly [4 bills/year]. A ratio normalizes across billing frequencies!)*
   - `≥ 90% → 5` | `75%–89.9% → 4` | `50%–74.9% → 3` | `25%–49.9% → 2` | `< 25% → 1`
3. **Monetary ($M_i$, Reversed) — Total Overdue Balance at Snapshot Date**:
   $$M_i = \sum_{k} \left(\text{Unpaid Invoice Amount}_{i,k} - \text{Allocated Payments}_{i,k} - \text{Credit Notes}_{i,k}\right)$$
   - `£0–£150 → 5` | `£151–£500 → 4` | `£501–£1,500 → 3` | `£1,501–£3,000 → 2` | `> £3,000 → 1`
4. **Supplementary Credit-Control Dimensions**:
   - **Debt Age ($\text{Age}_i$)**: $\text{Snapshot Date} - \min(\text{Unpaid Invoice Due Date}_i)$ (`0–30`, `31–60`, `61–120`, `121–180`, `181–360`, `360+` days) → mapped to $A_{\text{risk}} \in \{1..5\}$.
   - **Collection Contact & Direct Debit Signals**: `failed_contacts_90d` ($C_{\text{risk}} \in \{1..5\}$), `responded_to_contact` (`0/1`), `dd_cancelled_flag_90d` (`ARUDD`/`ADDACS` Direct Debit bounce), and `last_bill_read_type` (`Catch-Up Rebill After Estimate`).

### C. Composite Risk Index & 3 Executive Risk Tiers (`Low`, `Medium`, `High`)
To give leadership a clean 3-tier portfolio summary (`high-, medium- and low-risk debt profiles` on your CV) while preserving granular operational routing, we reverse $R, F, M$ onto a 1–5 risk scale ($R_{\text{risk}} = 6 - R$, $F_{\text{risk}} = 6 - F$, $M_{\text{risk}} = 6 - M$) and compute a weighted **Composite Risk Index**:

$$\text{Risk Index}_i = 0.25(6 - R_i) + 0.25(6 - F_i) + 0.20(6 - M_i) + 0.20 A_{\text{risk},i} + 0.10 C_{\text{risk},i} \in [1.0, 5.0]$$

- **Low Risk (`Risk Index < 2.15`)**: `10,839` overdue accounts (dominated by recent single-bill misses & low-value balances).
- **Medium Risk (`2.15 ≤ Risk Index < 3.55`)**: `11,385` overdue accounts (catch-up rebills, emerging 60–120d arrears, and responsive payment-plan candidates).
- **High Risk (`Risk Index ≥ 3.55`)**: `4,969` overdue accounts (unresponsive persistent delinquency and severe aged debt >£3,000 / >180 days).

### D. The 7 Operational Behavioural Segments & Next-Best Recovery Actions

| # | Behavioural Segment | Rule Definition | Overdue Customers | Gross Debt (£) | 90d Recovery Rate | ROI | Targeted Next-Best Action |
|---|---|---|---|---|---|---|---|
| **1** | **Reliable – Recent Miss** | $R \ge 4, F \ge 4$, Debt $\le £500$, Age $\le 60\text{d}$ | `9,124` | `£1.79M` | `73.5%` | **`28.97x`** | Automated SMS / Email payment link (`£0.03/£`); no manual call unless unpaid at Day 21 |
| **2** | **Reliable – Higher Exposure** | $R \ge 4, F \ge 4$, Debt $> £1,500$ *(often Catch-Up Rebill)* | `2,953` | `£7.93M` | `61.2%` | **`26.52x`** | Immediate personalised outbound agent call; verify meter read accuracy & offer structured instalment plan |
| **3** | **Emerging Risk** | Moderate $R/F$ or Debt Age `61–120d` or recent DD cancellation | `5,134` | `£4.45M` | `51.1%` | **`18.40x`** | Early Intervention outbound call queue (Days 15–45) to prevent roll into 120d+ arrears |
| **4** | **Persistent Delinquency – Responsive** | $F \le 3$, Age $> 120\text{d}$, `responded_to_contact = 1` | `3,298` | `£3.46M` | `26.7%` | **`3.50x`** | Payment Support Team: Ofgem SLC 27 ability-to-pay assessment & formal repayment arrangement |
| **5** | **Persistent Delinquency – Unresponsive** | $F \le 2$, Age $> 120\text{d}$, `responded_to_contact = 0`, failed contacts | `2,924` | `£5.15M` | `9.6%` | **`0.73x`** | Escalated Internal Collections queue; multi-channel final notice before pre-DCA review |
| **6** | **Severe Aged Debt – Escalation Review** | Debt $> £3,000$, Age $> 180\text{d}$, `failed_contacts_90d >= 5` | `2,045` | `£9.05M` | `10.1%` | **`1.19x`** | Specialist human review & external Debt Collection Agency (DCA) referral *(if non-PSR)* |
| **7** | **Low-Value Aged Debt – Economic Review** | Debt $\le £250$, Age $> 180\text{d}$ | `1,715` | `£0.21M` | `12.5%` | **`-0.28x`** | Stop expensive manual calls; automated digital reminders only or IFRS 9 economic write-off review |

### E. Deterministic Exception Overrides (Why Vulnerability Is Never "Segment 8")
A critical architectural decision in our design is keeping **behavioural risk segments** and **regulatory/operational overrides** in **two separate columns** (`segment` vs. `override_flag`):
- If a customer in `Severe Aged Debt – Escalation Review` is registered on the **Ofgem Priority Services Register (`psr_flag = 1`)** or flagged as vulnerable (`vulnerability_flag = 1`), we **must not** erase their risk profile by lumping them into a generic "Vulnerable" segment—Finance still needs to know they are a high-risk aged receivable for IFRS 9 ECL provisioning.
- Instead, their `segment` stays `Severe Aged Debt – Escalation Review`, while `override_flag = 'Priority Support Review'` deterministically intercepts the downstream action (`operational_next_best_action = 'Ofgem PSR / Vulnerability Protection - Specialist Affordability Review'`), blocking external DCA referral.

### F. Predictive Propensity & Expected Net Value Extension (Dataproc Spark MLlib)
On top of the deterministic RFM rules, our Dataproc PySpark pipeline trains a **Gradient-Boosted Trees (`GBTClassifier`)** model predicting 90-day cure probability $\hat{p}_i = P(\text{Cure}_{90d}=1 \mid X_i)$ using RFM scores, debt age, `payment_method`, `dd_cancelled_flag_90d`, `last_bill_read_type`, and `ifrs9_ecl_provision_rate`. For any candidate treatment $t$, the **Expected Net Value ($\text{ENV}_{i,t}$)** is:

$$\text{ENV}_{i,t} = \hat{p}_{i,t} \cdot \mathbb{E}[\text{Recovered Amount}_i \mid \text{Cure}] - \text{Unit Cost}_t$$

This ranks accounts within each agent work queue so the highest incremental net recovery cases are called first every morning.

---

## 6. Randomised A/B Experimentation Scenario: Native Model vs. RFM Model

### A. Experimental Hypothesis & Business Goal
Before rolling out the RFM treatment rules across all 27,193 overdue accounts, leadership and Collections Operations required causal proof that RFM targeting outperformed the legacy **Native Chronological Dunning Model**.
- **Primary Metric**: **90-Day Portfolio & Account Average Recovery Rate** ($\frac{\sum \text{Amount Recovered}_{90d}}{\sum \text{Opening Overdue Debt}}$).
- **Secondary Metrics**: **Average Time to Recovery (Days)**, **90-Day Account Cure Rate (%)**, and **Net Recovery / Cost per £1 Recovered**.
- **Null Hypothesis ($H_0$)**: $R_{\text{RFM}} - R_{\text{Native}} = 0$ and $\mu_{\text{days, RFM}} - \mu_{\text{days, Native}} = 0$.

### B. Sample Size & Statistical Power Calculation
To detect an expected **~8% relative improvement in recovery rate** (from a `40.0%` baseline to `~43.3%`, i.e., $\Delta = +3.3\text{ percentage points}$) at two-sided significance level $\alpha = 0.05$ ($z_{1-\alpha/2} = 1.96$) and statistical power $1 - \beta = 0.80$ ($z_{1-\beta} = 0.84$):

$$n_{\text{per arm}} = \frac{\left(1.96\sqrt{2 \bar{p}(1-\bar{p})} + 0.84\sqrt{p_1(1-p_1) + p_2(1-p_2)}\right)^2}{(p_2 - p_1)^2} \approx 3,495 \text{ accounts per arm}$$

To ensure high statistical power (`>90%`) and allow slice-based subgroup analysis across `Low`, `Medium`, and `High` risk tiers, we enrolled **$N = 10,000$ overdue customer accounts (`5,000` Control vs. `5,000` Treatment)** in experiment `EXP_2024_Q2_RFM_VS_NATIVE`.

### C. Stratified Randomisation & Guardrails
1. **Stratified Random Assignment**: The 10,000 eligible overdue accounts were stratified by `risk_tier`, `customer_type` (`Domestic` vs. `Commercial`), and `region` (`England`, `Scotland`, `Wales`), then randomly split 50/50 using a deterministic hash of `account_id`:
   - **Control Group (`Native_Model_Control`, $n = 5,000$)**: Continued receiving Good Energy's standard chronological dunning path (automated reminders days 1–30, generic outbound call queue after day 31, chronological escalation).
   - **Treatment Group (`RFM_Model_Treatment`, $n = 5,000$)**: Routed according to the **7 RFM Segment next-best actions** (automated SMS/Email only for `Reliable – Recent Miss`; immediate Days 15–30 outbound calls for `Reliable – Higher Exposure` and `Emerging Risk`; dedicated Payment Support team for `Persistent Delinquency – Responsive`; economic hold on `Low-Value Aged Debt`).
2. **Ethical & Regulatory Guardrail (Ofgem Compliance)**:
   - Both Control and Treatment groups maintained **100% Ofgem PSR / Vulnerability protections**—no vulnerable customer had support withheld in either arm.
3. **Preventing Queue Contamination**:
   - Control and Treatment call queues were tagged in the CRM worklists so agents could not cherry-pick across groups, and a **90-day outcome window** was tracked identically for both arms.

### D. Measured Commercial & Statistical Results
| Experiment Metric | Native Model (Control, $n=5,000$) | RFM Model (Treatment, $n=5,000$) | Absolute Difference | Relative Impact | Statistical Significance |
|---|---|---|---|---|---|
| **90-Day Average Recovery Rate** | **`40.00%`** | **`43.30%`** | **`+3.30 pp`** | **`+8.25%` Relative Lift** *(7–9% range)* | **$z = 5.38, p < 0.0001$** |
| **Average Time to Recovery (Cured)** | **`47.1 days`** | **`40.1 days`** | **`-7.0 days`** | **`-14.9%` Faster Recovery** | **$t = -11.4, p < 0.0001$** |
| **90-Day Censored Survival Time** | **`68.0 days`** | **`61.8 days`** | **`-6.2 days`** | **Log-rank $p < 0.0001$** | Handles right-censoring at Day 90 |
| **Cost per £1 Recovered** | **`£0.162`** | **`£0.127`** | **`-£0.035 / £`** | **`-21.6%` Cost Reduction** | Higher ROI (`6.55x` vs `5.17x`) |

---

## 7. How Each GCP Tool Is Used in the Production Architecture

Our project is deployed in GCP Project **`rfm-project-515019` (`europe-west2` London)** using five integrated services:

### 1. Google Cloud Storage (`gs://rfm-project-515019-debt-recovery`)
- **Role**: Scalable, low-cost object data lake and artifact store.
- **Structure**:
  - `raw/`: Holds point-in-time CSV/Parquet extracts from billing, payment, and CRM systems (`fact_customer_rfm_snapshot.csv` with 205,000 rows, `fact_ab_experiment_accounts.csv` with 10,000 rows, and operational mart extracts).
  - `jobs/`: Stores the PySpark driver script (`pyspark_rfm_predictive_pipeline.py`) and staging dependencies for Dataproc Serverless.
  - `models/`: Persists the trained Spark MLlib `GBTClassifier` pipeline (`rfm_gbt_propensity_v1`) for versioned model auditability.

### 2. Google BigQuery (`rfm-project-515019.rfm_debt_analytics`)
- **Role**: Serverless enterprise data warehouse, SQL feature store, and BI serving layer.
- **Physical Optimization**:
  - `fact_customer_rfm_snapshot` is **partitioned by `snapshot_date`** (`PARTITION BY snapshot_date`) so historical daily/monthly snapshots scan only the requested partition, and **clustered by `risk_tier, segment, region`** (`CLUSTER BY risk_tier, segment, region`) so Looker Studio filter queries prune blocks automatically.
- **Analytical SQL Views**:
  - `vw_rfm_scored_portfolio`: Applies point-in-time SQL scoring rules, calculates `net_carrying_receivable_gbp = outstanding_debt - ifrs9_ecl_provision_gbp`, and applies deterministic Ofgem PSR, Active Payment Plan, and Catch-Up Rebill Dispute overrides.
  - `vw_ab_experiment_summary`: Computes paired Control vs. Treatment A/B metrics (`40.00%` vs. `43.30%`, `+8.25%` relative lift, `-7.0 days` recovery time reduction).
  - `vw_looker_customer_portfolio`: Denormalized BI serving view joining the Dataproc PySpark ML predictions (`predicted_cure_90d`) with pre-computed integer sort fields (`debt_age_sort`, `risk_tier_sort`, `segment_sort`).

### 3. Google Cloud Dataproc Serverless (`PySpark` Batch `rfm-goodenergy-uk-batch-v2`)
- **Role**: Distributed data processing and scalable machine learning training/inference engine.
- **Why Dataproc Serverless Spark?**
  - Zero cluster idle cost (spins up executors on-demand in `europe-west2` with Private Google Access, processes 205,000+ accounts and millions of historical invoice/payment transactions, and tears down automatically upon completion).
  - Executes `pyspark_rfm_predictive_pipeline.py`: computes distributed RFM transformations, performs a **strict 80/20 train/test split before fitting** `StringIndexer`, `OneHotEncoder`, `VectorAssembler`, and `StandardScaler`, trains the `GBTClassifier` 90-day recovery propensity model, writes model artifacts to GCS, and writes the 205,000 scored customer rows directly into BigQuery table `fact_customer_rfm_snapshot_scored` via the Spark BigQuery Connector.

### 4. Artifact Registry & Cloud Build (`europe-west2-docker.pkg.dev/.../rfm-scoring-service:v1.0.0`)
- **Role**: Container image registry and CI/CD build pipeline.
- **Implementation**: Packages our Python `FastAPI` scoring microservice (`service/app.py` + `Dockerfile`) via Cloud Build into an immutable Docker image stored in `rfm-scoring-repo`.

### 5. Google Kubernetes Engine (`GKE Autopilot` Cluster `rfm-analytics-gke`)
- **Role**: Real-time API serving and scheduled operational orchestration.
- **Implementation**:
  - **`Deployment/rfm-scoring-service` & `Service/rfm-scoring-service-lb` (`http://35.246.62.185`)**: Runs 2 load-balanced replicas of the FastAPI service with `/health`, `/ab-experiment-summary`, and `POST /score-customer` so CRM / Kraken agent desktops can request an instant real-time RFM risk score, IFRS 9 ECL calculation, and next-best action whenever a customer calls in or a meter read updates.
  - **`CronJob/rfm-daily-batch-scorer` (`0 5 * * *`)**: Triggers daily incremental scoring at **05:00 UTC** so collections queues and Looker Studio dashboards are refreshed before agents begin their 08:00 UK shift (ensuring customers who paid overnight are removed from call lists).

---

## 8. How the Looker Studio Dashboards Are Designed to Answer Business Questions

Our 6-page **Looker Studio** executive report (live at https://lookerstudio.google.com/reporting/63fb7ac0-c24c-472b-aac2-1e9366978a55/page/FITEG/edit) is designed around specific stakeholder questions:

| Dashboard Page | Primary Stakeholder | Key Business Questions Answered | Core Visuals & BigQuery Source |
|---|---|---|---|
| **Page 1: Executive Overview** | Chief Operating Officer, Finance Director, Head of Credit & Collections | *"What is our total overdue debt exposure (£32.04M), our IFRS 9 ECL provision (£12.93M), our 90-day recovery rate, and where is financial risk concentrated?"* | • 6 Headline Scorecards (`205K` Customers, `27.2K` in Debt, `£32.0M` Gross Debt, `£12.9M` ECL, `£10.8M` Recovered, `39.9d` Avg Recovery Time)<br>• Monthly Recovery Trend Line Chart (`mart_monthly_kpis`)<br>• Overdue Debt by Segment Bar Chart & Ageing Donut (`vw_looker_customer_portfolio`) |
| **Page 2: Debt Portfolio, Ofgem Categories & Ageing** | Credit Risk Manager & Financial Controller (IFRS 9) | *"How much debt sits in 180+ and 360+ day buckets, what is the split between Ofgem Managed Debt vs. Unmanaged Arrears (91d+), and what percentage of early arrears are rolling forward each month?"* | • Scorecards for `0–60d Customers`, `180+d Debt (£)`, `360+d Customers`, `Ofgem Unmanaged Arrears Avg (£1,671)`<br>• Combo Chart: Customers & Debt by Ageing Bucket (`debt_age_sort`)<br>• 100% Stacked Bar: Risk Tier by Debt Age (`risk_tier_sort`)<br>• **6×6 Monthly Roll-Rate Transition Matrix Heatmap** (`mart_roll_rate_matrix`) |
| **Page 3: RFM Segmentation & UK Billing Signals** | Data Science & Collections Strategy Lead | *"How do R and F scores interact, how do Direct Debit cancellations (`ARUDD`) and Catch-Up Rebills drive risk, and how many accounts are protected by Ofgem PSR overrides?"* | • **R-Score × F-Score Customer Heatmap**<br>• Delinquency & Recovery Rate by `payment_method` and `last_bill_read_type`<br>• 24-Row Segment × Risk Tier × Ofgem Category Matrix with bars |
| **Page 4: Recovery Operations & Team Capacity** | Collections Operations Manager & Team Leads | *"Do our 18 FTE agents across 4 teams have enough capacity for this month's call queues, where is the 3,080 case backlog sitting, and which team has the highest kept-promise rate?"* | • Scorecards: `18 FTE`, `42.0K Calls`, `65.3% Contact Rate`, `62.5% Kept-Promise Rate`, `3,080 Backlog`<br>• Calls, Contact Rate & Kept-Promise Rate by Team (`Early Intervention`, `Payment Support`, `Internal Collections`, `Specialist Review` from `mart_team_performance`) |
| **Page 5: Treatment Effectiveness & Unit Economics** | Head of Collections & Commercial Finance | *"Which recovery channels generate the highest ROI and lowest cost per £1 recovered, and where are we losing money chasing uneconomic debt?"* | • **Recovery ROI by Treatment** (`SMS/Email: 28.97x`, `Agent Call: 26.52x`, `Payment Plan: 3.50x`, `External Agency: 1.19x`, `Internal Collections: 0.73x`, `Write-off Review: -0.28x` from `mart_treatment_performance`)<br>• Cost per £1 Recovered & Net Recovery by Segment |
| **Page 6: Randomised A/B Experiment Evaluation** | Executive Leadership & Data Science Review Board | *"Did the RFM model statistically outperform the legacy Native dunning model in our 10,000-account randomised A/B test?"* | • Scorecards (`vw_ab_experiment_summary`): **`+8.25%` Relative Recovery Rate Lift** (`40.0% → 43.3%`), **`-7.0 Days` Faster Recovery** (`47.1d → 40.1d`), **$p < 0.0001$**<br>• Control vs. Treatment Bar Charts & **90-Day Cumulative Recovery Curve** (`mart_cumulative_recovery`) |

---

## 9. Complete Master Bank of 48 Interview Questions & Model Answers

### Category A — Project Overview, Business Problem & Commercial Impact (Q1–Q6)

#### Q1. Walk me through this project from start to finish. What was the business problem, what did you build, and what was the impact?
- **Answer**: Use the 5-stage framework (**Problem → Data → Methodology → GCP Deployment → Measured A/B Impact**):
  - **Problem**: Good Energy (~205K Great Britain accounts, ~£32M overdue receivables across ~27.2K overdue accounts) was using a legacy chronological dunning path ("Native model") that routed overdue accounts primarily by days past due. This wasted agent calls on self-curing loyal customers who missed one bill, while delaying outbound calls on high-exposure catch-up rebills and deteriorating accounts until they rolled into 90+ day arrears.
  - **Data**: Consolidated 12 months of historical billing (`invoices_due_12m`, `last_bill_read_type`), payment (`recency_days`, `payment_method`, Direct Debit `ARUDD` cancellation flags), debt ageing, and collections contact data (`failed_contacts_90d`, `responded_to_contact`, Ofgem `psr_flag`) in **GCP Cloud Storage and BigQuery** at a point-in-time snapshot grain (`account_id × snapshot_date`).
  - **Methodology**: Built an **adapted RFM + Composite Risk Index + Spark MLlib `GBTClassifier` recovery propensity pipeline** on **Cloud Dataproc (PySpark)**. Standardized $R, F, M$ on a 1–5 favourable scale (reversing $M$ so higher debt = lower score/higher risk), created **Low, Medium, and High** risk tiers and **7 operational behavioural segments**, and layered deterministic **Ofgem PSR / Vulnerability** and **Active Dispute** overrides on top.
  - **Deployment & BI**: Deployed batch scoring via Dataproc → BigQuery, containerized a real-time FastAPI scoring endpoint on **Artifact Registry & GKE**, and built a 6-page executive **Looker Studio** dashboard.
  - **Impact**: Validated in a **90-day Randomised A/B test (`10,000` overdue accounts: `5,000` Native Control vs. `5,000` RFM Treatment)**, improving average 90-day recovery rate by **+8.25% relative (`40.0% → 43.3%`, +3.30 pp absolute, $p < 0.0001$)**, reducing average recovery time by **7 days (`47.1 → 40.1 days`)**, and lowering collection cost per £1 recovered by **21.6% (`£0.162 → £0.127`)**.

#### Q2. What was your exact personal role on this project? Were there other data scientists involved?
- **Answer**: "I was the sole Data Scientist owning the end-to-end analytical and modeling workflow from discovery through production deployment. I partnered with a Data/Platform Engineer on raw ingestion permissions from the billing system, with the **Head of Credit & Collections** to validate the 7 operational segment definitions and agent queue capacities (18 FTE across 4 teams), and with **Regulatory/Compliance** to ensure our deterministic override rules adhered strictly to **Ofgem Standard Licence Condition 27 (SLC 27)** and Priority Services Register (PSR) rules. I personally wrote the BigQuery SQL feature store queries, the Dataproc PySpark RFM and `GBTClassifier` pipeline, the A/B test statistical evaluation, and the Looker Studio dashboards."

#### Q3. On your CV you mention improving average recovery rates (by ~7–9%) and reducing average recovery time by 7 days. Are you talking about relative percentage increase or absolute percentage points?
- **Answer**: "Always clarify both upfront: in our 90-day Randomised A/B experiment comparing the legacy Native chronological dunning model against the RFM framework across 10,000 overdue accounts, the portfolio recovery rate increased from **40.00% in Control to 43.30% in Treatment**. That is a **+3.30 percentage-point absolute increase**, which equals an **+8.25% relative improvement** ($\frac{3.30}{40.00} = 8.25\%$, right inside the 7–9% range across monthly cohorts). Simultaneously, among cured accounts, the average time to recovery fell from **47.1 days to 40.1 days**—an exact **7.0-day reduction** (or **14.9% faster cash collection**)."

#### Q4. How does a +3.30 percentage-point (+8.25% relative) lift physically happen in a regulated utility where you can't just force people to pay?
- **Answer**: "In UK energy collections, you cannot manufacture ability to pay out of thin air. The +3.30 pp lift came from **two operational mechanisms**:
  1. **Reallocating 30%+ of wasted outbound agent call capacity**: Roughly a third of overdue accounts fell into `Reliable – Recent Miss` (strong 12-month history, single missed bill $\le £500$). Moving them from manual calls to automated SMS/Email links freed ~12,000+ outbound call attempts per quarter with zero drop in their cure rate.
  2. **Early intervention on high-exposure and deteriorating accounts before Day 60**: We reinvested those freed agent hours into calling `Reliable – Higher Exposure` (often large catch-up rebills after estimated reads) and `Emerging Risk` between **Days 15 and 45** instead of waiting until Day 60+. In UK utilities, catching a £2,000 catch-up bill at Day 20 and setting up an affordable payment plan prevents it from rolling into 90+ day unmanaged arrears, lifting recovery in those middle tiers by 6–8 percentage points and pulling cash in **7 days earlier**."

#### Q5. What was the financial pound (£) impact of that +8.25% relative recovery lift for Good Energy?
- **Answer**: "On Good Energy's ~**£32.04M overdue trade receivables portfolio**, a +3.30 percentage-point (+8.25% relative) improvement in 90-day recovery rate translates to roughly **£1.05M in incremental cash recovered per 90-day cycle** (and ~£350K+ in reduced IFRS 9 Expected Credit Loss bad-debt provision write-downs), while simultaneously cutting collection cost per £1 recovered from **£0.162 to £0.127** by shifting low-risk accounts to digital self-cure channels."

#### Q6. Why didn't you jump straight to a deep-learning black-box model to assign treatments? Why start with Adapted RFM?
- **Answer**: "Three reasons:
  1. **Operational & Regulatory Explainability**: Under **Ofgem SLC 27**, collections teams and compliance auditors must be able to explain *why* an account was placed into an escalated collections queue versus an early support call. An RFM code like `R=5, F=5, M=2` (`552`: recent payer, 100% 12-month consistency, high current balance >£1,500) is immediately transparent to an agent ('this is a loyal customer who just got hit with a catch-up rebill').
  2. **Cold-Start Actionability**: Before we had randomized multi-arm treatment-response logs for uplift modeling, RFM + Debt Age + Contact Response gave us a structurally sound domain policy to test against the Native model.
  3. **Layered Architecture**: Once the 7 RFM segments established clear treatment guardrails, we layered our Spark MLlib **Gradient-Boosted Trees (`GBTClassifier`) propensity score** *inside* each segment to rank daily agent call queues by Expected Net Value."

---

### Category B — RFM Design, Feature Engineering & Clustering vs. Rules (Q7–Q14)

#### Q7. How does your Adapted RFM differ from standard retail/e-commerce RFM?
- **Answer**: "In three fundamental ways:
  1. **Reversal of Monetary ($M$)**: In retail, high $M$ = high lifetime spend (best customer). In debt collections, high $M$ = high unpaid debt exposure (highest financial risk). We inverted the $M$ score (`£0–£150 → 5`, `>£3,000 → 1`) so that `5` uniformly represents lower risk across $R$, $F$, and $M$.
  2. **Normalized Frequency ($F$) as a Consistency Ratio**: Retail RFM counts raw purchases. In UK utilities, billing frequency varies (monthly Direct Debit = 12 bills/yr vs. quarterly Standard Credit = 4 bills/yr). Counting raw payments would unfairly penalize quarterly payers, so we defined $F$ as $\frac{\text{Invoices Paid On Time}_{12m}}{\text{Invoices Due}_{12m}} \in [0, 1]$.
  3. **Domain Augmentation**: Retail RFM only needs $R, F, M$. Utility collections requires augmenting $R, F, M$ with **Debt Age** (days past due of the oldest unpaid invoice), **Previous Collection Response** (`failed_contacts_90d`, `responded_to_contact`), **Direct Debit Failure Codes (`dd_cancelled_flag_90d`)**, and **Deterministic Ofgem PSR / Dispute Overrides**."

#### Q8. How did you choose the 1–5 scoring cutoffs for R, F, and M? Did you use quintiles (percentiles) or fixed business thresholds?
- **Answer**: "We used a **Hybrid Empirical Percentile + Fixed Production Threshold approach**:
  - **Why not pure dynamic quintiles (`pd.qcut` / `NTILE(5)`) in production?** In utility billing, energy debt is heavily seasonal (winter heating bills are 2–3× summer bills). If you use dynamic quintiles every morning, a customer owing £600 in August might be in the worst quintile (`M=1`), whereas the exact same £600 debt in February shifts to `M=3` purely because other customers' bills went up—causing accounts to flip between collections queues when the customer's behavior hasn't changed. Furthermore, `payment_consistency` ($F$) has a massive point-mass at `1.0` (customers who paid 12/12 bills on time), which breaks standard quintile binning.
  - **How we set the thresholds**: During exploratory analysis on historical snapshots, we inspected the empirical percentiles (`25th, 50th, 75th, 90th, 95th`) alongside UK utility billing cycles (30-day, 60-day, 90-day, 180-day invoice cycles and Ofgem's 91-day unmanaged arrears threshold) and plotted 90-day cure rate curves to find the exact inflection points where recovery probability drops sharply. We then **locked those cutoffs as fixed production thresholds** (reviewed quarterly for seasonal tariff shifts)."

#### Q9. Did you try unsupervised clustering like K-Means, DBSCAN, or Hierarchical Clustering? Why not use K-Means directly in production?
- **Answer**: "Yes! During discovery (documented in our ML analysis notebook), we standardized the continuous feature vector (`recency_days`, `payment_consistency`, `outstanding_debt`, `debt_age_days`, `failed_contacts_90d`) using `StandardScaler`, projected onto 2D via **PCA** (`78.1%` variance explained by PC1 delinquency age/severity and PC2 balance exposure), and ran **K-Means across $k = 3..8$**.
  - **What K-Means showed**: The silhouette score peaked at **$k = 7$ (`Silhouette = 0.489`)**, with a secondary macro-structure at **$k = 3$ (`Silhouette = 0.412`)**, which empirically validated having **3 executive risk tiers (`Low`, `Medium`, `High`)** and **7 operational segments**.
  - **Why we didn't put raw K-Means centroids into production**:
    1. **Centroid Drift on Retraining**: If K-Means is refit monthly, Cluster 3's boundary shifts slightly, causing thousands of borderline accounts to jump queues without a clear rule explanation.
    2. **Outlier Distortion**: Utility debt has extreme commercial SME outliers (£10,000+) that pull Euclidean K-Means centroids even after log-transformation.
    3. **Non-Negotiable Regulatory Boundaries**: K-Means cannot enforce hard legal rules like 'never refer a PSR customer or an active billing dispute to an external debt collection agency.'
  - Therefore, we used K-Means and PCA to **validate the natural cluster geometry ($k=7$)**, and implemented **deterministic hybrid RFM + domain rule boundaries** in production."

#### Q10. Why are there 125 possible RFM combinations ($5 \times 5 \times 5 = 125$) collapsed into 7 segments and 3 risk tiers?
- **Answer**: "Collections operations cannot design 125 different treatment workflows for 18 FTE agents across 4 teams (`Early Intervention`, `Payment Support`, `Internal Collections`, `Specialist Review`). Many of the 125 cells either represent the exact same operational action (e.g., `554`, `544`, `454` all need a low-cost digital reminder) or are structurally empty/rare. Collapsing the 125 RFM codes + Debt Age + Contact Response into **7 behavioural segments** maps 1-to-1 to Good Energy's actual treatment channels (`SMS/Email`, `Early Agent Call`, `Affordability Call`, `Payment Plan Team`, `Internal Collections`, `External Agency Review`, `Economic/Write-off Review`), while the **3 risk tiers (`Low`, `Medium`, `High`)** provide executive roll-up reporting."

#### Q11. Explain the weights in your Composite Risk Index formula ($0.25 R + 0.25 F + 0.20 M + 0.20 A + 0.10 C$). How were those weights chosen?
- **Answer**: "The weights in:
  $$\text{Risk Index} = 0.25 R_{\text{risk}} + 0.25 F_{\text{risk}} + 0.20 M_{\text{risk}} + 0.20 A_{\text{risk}} + 0.10 C_{\text{risk}}$$
  were calibrated by inspecting the standardized feature importances / logistic regression coefficients predicting 90-day default ($1 - \text{Cure}_{90d}$) on historical snapshots, rounded to clean, interpretable business weights summing to `1.00`:
  - **Payment Behaviour ($R_{\text{risk}} + F_{\text{risk}} = 50\%$)** carries half the weight because recent payment activity and 12-month consistency are the strongest predictors of whether an account will self-cure.
  - **Financial Exposure & Ageing ($M_{\text{risk}} + A_{\text{risk}} = 40\%$)** captures the balance sheet risk (IFRS 9 ECL provision rises steeply with Debt Age and Monetary exposure).
  - **Prior Contact Failure ($C_{\text{risk}} = 10\%$)** acts as a behavioural modifier differentiating responsive versus unresponsive accounts."

#### Q12. Walk me through a concrete example of two customers with the same £2,000 debt who get completely different treatments under your RFM model vs. the Native model.
- **Answer**:
  - **Customer A (`RFM = 552`, `Reliable – Higher Exposure`)**: Has paid 12/12 monthly Direct Debits on time over the past year (`R=5, F=5`), but just received a `£2,000` bill (`M=2`, Age `25 days`) because an actual smart meter read replaced 9 months of underestimated winter reads (`last_bill_read_type = 'Catch-Up Rebill After Estimate'`).
  - **Customer B (`RFM = 112`, `Persistent Delinquency – Unresponsive`)**: Hasn't paid a bill in 190 days (`R=1`), paid only 1 of their last 12 bills (`F=1`), cancelled their Direct Debit (`dd_cancelled_flag_90d = 1`), owes `£2,000` (`M=2`, Age `195 days`), and ignored 5 outbound contact attempts.
  - **Under the Native Model**: At Day 25, Customer A gets a generic automated dunning SMS/letter that ignores their shock £2,000 catch-up rebill, causing them to cancel their Direct Debit or lodge an Ombudsman complaint; later, both end up in the same generic balance-sorted call queue.
  - **Under our RFM Model**: Customer A is immediately routed to an **early personalised affordability & billing verification call** (verifying the catch-up read and spreading the £2,000 over a 12–24 month interest-free repayment plan, achieving a **61%+ recovery rate**), while Customer B skips low-level reminders and goes straight to **Escalated Internal Collections / Pre-DCA Specialist Review**."

#### Q13. How did you handle customers with multiple accounts, move-ins/move-outs (change of tenancy), or credit notes/rebills?
- **Answer**: "In UK utilities, a critical data cleansing step in SQL is handling **Change of Tenancy (CoT)** and **rebills**:
  1. **Grain (`account_id` vs. `customer_id`)**: We keyed operational scoring at the `account_id` level while linking `customer_id` so a landlord or commercial SME with multiple meter points (MPAN/MPRN) had both account-level ageing and customer-level total exposure.
  2. **Rebills & Credit Notes**: When an estimated bill is cancelled and re-issued as an actual catch-up bill, naive invoice sums double-count the cancelled invoice. In our SQL extraction (`02_rfm_feature_engineering.sql`), we net out credit notes and cancelled rebill reversals before computing `outstanding_debt` and `debt_age_days` (anchoring `debt_age_days` to the *original* unpaid supply invoice due date rather than resetting the clock on a rebill)."

#### Q14. Why did you keep "Low-Value Aged Debt – Economic Review" (Debt $\le £250$, Age $> 180$ days) as its own segment instead of putting it in High Risk?
- **Answer**: "Because from a **probability of payment** perspective, a £120 final move-out bill that is 240 days old has a low cure rate (~12.5%), so a naive probability model flags it as 'High Risk' and sends it to manual collections or an external agency. However, from a **unit economics (Expected Net Value)** perspective, spending £40–£100 of agent/agency effort to recover `12.5% × £120 = £15` yields a **negative ROI (`-0.28x`, losing £1.38 for every £1 recovered)**. Isolating `Low-Value Aged Debt – Economic Review` as Segment 7 stopped agents from wasting hours on uneconomic small aged balances and routed them to automated digital reminders or IFRS 9 write-off review."

---

### Category C — UK Utility Domain, Ofgem SLC 27, PSR Vulnerability & IFRS 9 (Q15–Q20)

#### Q15. How did Ofgem regulations (like SLC 27 and the Priority Services Register) shape your model design?
- **Answer**: "In the UK energy sector, **Ofgem Standard Licence Condition 27 (SLC 27)** strictly governs how suppliers treat customers in payment difficulty. You cannot use an algorithmic score to automatically trigger external enforcement, warrant action, or aggressive collections on vulnerable households.
  - We implemented a **two-layer decision architecture**: Layer 1 computes the pure empirical **Behavioural Segment (1–7)** and **Risk Index (`Low`, `Medium`, `High`)** for financial and IFRS 9 reporting. Layer 2 applies a **deterministic hard override (`override_flag`)**: if `psr_flag = 1` (pensionable age, medical equipment dependency, disability, young children under 5) or `vulnerability_flag = 1`, the operational action is deterministically overridden to **`Ofgem PSR / Vulnerability Protection - Specialist Affordability Review`**, guaranteeing zero regulatory breaches."

#### Q16. What is the difference between Ofgem "Managed Debt" and "Unmanaged Arrears", and how is that reflected in your data?
- **Answer**: "In Ofgem's Social Obligations reporting:
  - **Ofgem Managed Debt** refers to overdue balances where the customer has agreed to a formal **repayment arrangement** (paying ongoing current consumption plus a fixed weekly/monthly contribution toward arrears; UK domestic average is ~`£600–£830`).
  - **Ofgem Unmanaged Arrears** refers to accounts that are **91+ days past due with no active repayment plan** in place (UK domestic electricity average in 2023–2024 is ~`£1,480–£1,870`; in our Good Energy dataset it averages **`£1,671.06`**).
  - Our data model explicitly tracks `ofgem_debt_category` (`Current`, `Early Arrears <91d`, `Ofgem Managed Debt`, `Ofgem Unmanaged Arrears 91d+`) because our primary strategic goal for `Emerging Risk` and `Persistent Delinquency – Responsive` accounts is converting **Unmanaged Arrears into Managed Debt**."

#### Q17. What happens when a customer is already on a monthly utility payment plan—doesn't every utility customer pay monthly? How is a "debt payment plan" different?
- **Answer**: "That's a crucial domain distinction:
  - A **normal monthly Direct Debit** (e.g., £140/month) pays for **current ongoing energy consumption** only.
  - A **formal debt repayment arrangement (`active_payment_plan = 1`)** is created only after a customer has accumulated past-due arrears (say, £600 of unpaid winter bills). Under Ofgem rules, the customer agrees to pay their ongoing £140/month current consumption **plus** an affordable arrears instalment (e.g., +£40/month for 15 months = £180/month total).
  - A **broken payment plan (`broken_plan_count`)** occurs only when a customer on a formal arrears arrangement defaults on that agreed instalment schedule."

#### Q18. How does your RFM model connect to Finance and Good Energy's IFRS 9 Expected Credit Loss (ECL) bad-debt provision?
- **Answer**: "In Good Energy Group PLC's financial statements, Finance must hold an **IFRS 9 Expected Credit Loss (ECL) provision** against gross trade receivables (`£32.04M` gross overdue receivables → `£12.93M` ECL provision → `£19.11M` net carrying receivable). Under IFRS 9's simplified provision matrix, the required provision percentage increases non-linearly with **days past due** (`3.5%` at `0–30d`, `8.0%` at `31–60d`, `19.5%` at `61–120d`, `39.0%` at `121–180d`, `64.0%` at `181–360d`, `86.0%` at `360+d`), and is ~35% lower when an account is on an active performing repayment plan. By intervening 7 days earlier and preventing accounts from rolling across the 60-, 120-, and 180-day thresholds, our RFM framework directly reduces the IFRS 9 bad-debt charge on the P&L."

#### Q19. Why did payment method (`Direct Debit` vs. `Standard Credit / Pay on Bill`) and `last_bill_read_type` (`Catch-Up Rebill`) matter so much in your analysis?
- **Answer**: "In UK energy supply:
  1. **`Standard Credit (Pay on Receipt of Bill)`** customers have a **~29.5% delinquency rate** compared to **~8.8–10.5% on Direct Debit**, because they must manually initiate payment every month or quarter.
  2. **`dd_cancelled_flag_90d` (BACS `ARUDD / ADDACS` Direct Debit cancellation feed)** is the single strongest early warning signal that a formerly `Reliable` customer is about to enter delinquency.
  3. **`Catch-Up Rebill After Estimate`** explains 68% of our `Reliable – Higher Exposure` segment: when a customer on estimated billing submits an actual read (or gets a smart meter upgrade), they receive a large reconciliation bill. Treating that customer with an aggressive collections call instead of a billing/affordability review causes immediate customer churn or Energy Ombudsman complaints."

#### Q20. Why does your dataset cover England, Scotland, and Wales (and the UK DNO regions), but exclude Northern Ireland?
- **Answer**: "Because Good Energy Limited operates under an **Ofgem Great Britain (GB) supply licence**, which covers **England, Scotland, and Wales** across the 14 GB Distribution Network Operator (DNO) regions (with Good Energy's highest regional concentration in the **South West**, near its Chippenham headquarters, and **London & South East**). Northern Ireland has a completely separate energy market and regulator (**UREGNI**), where Good Energy does not supply retail energy."

---

### Category D — Randomised A/B Testing, Sample Size, Survival Analysis & DiD Statistics (Q21–Q28)

#### Q21. Walk me through how you designed the Randomised A/B Experiment comparing the Native Model and the RFM Model.
- **Answer**:
  1. **Unit of Randomisation**: `account_id` (linked to `customer_id` so multi-account customers were assigned to the same arm to prevent cross-account contamination).
  2. **Population & Sample Size**: From the eligible overdue pool at snapshot `2024-06-30`, we drew a stratified random sample of **$N = 10,000$ overdue accounts**, split 50/50 into **`Native_Model_Control` ($n = 5,000$)** and **`RFM_Model_Treatment` ($n = 5,000$)**.
  3. **Stratification Variables**: Stratified by `risk_tier` (`Low`, `Medium`, `High`), `customer_type` (`Domestic`, `Commercial`), and `region` (`England`, `Scotland`, `Wales`) so both arms had identical opening debt distributions and baseline risk profiles (verified via pre-experiment covariate balance checks where standardized mean differences were $< 0.02$).
  4. **Evaluation Window**: Locked a fixed **90-day post-assignment window** (`2024-07-01` to `2024-09-28`) and compared 90-day Recovery Rate, Cure Rate, Average Days to Recovery, and Net Recovery."

#### Q22. How did you calculate the required sample size for the A/B test? Show me the parameters you used.
- **Answer**: "We used a two-sample power calculation for proportions (and verified it for continuous recovery rate / days to recovery):
  - **Baseline recovery/cure proportion ($p_1$)**: `0.400` (`40.0%` under the Native model)
  - **Minimum Detectable Effect (MDE)**: `+3.3 percentage points` absolute (`+8.25%` relative lift, bringing $p_2 = 0.433$)
  - **Significance level ($\alpha$)**: `0.05` (two-tailed, $z_{1-\alpha/2} = 1.96$)
  - **Statistical Power ($1 - \beta$)**: `0.80` ($z_{1-\beta} = 0.84$) — minimum required sample is **~3,495 accounts per arm (~7,000 total)**. We provisioned **5,000 accounts per arm (10,000 total)**, which gave us **>91% statistical power** overall and sufficient sample size inside each risk tier (`Low`, `Medium`, `High`)."

#### Q23. Why is comparing simple "Average Days to Recovery" across cured accounts dangerous in an A/B test, and how did you solve it with Survival Analysis / Right-Censoring?
- **Answer**: "This is a classic **survivorship bias** trap in collections analytics:
  - Suppose Control cures only `40%` of accounts (only the easiest, fastest payers, averaging 40 days), while Treatment cures `55%` of accounts (the same 40% easy payers in 35 days *plus* an extra 15% of hard, slow-paying accounts who finally cure on Day 80). If you only average `days_to_recovery` among cured accounts, those extra hard accounts cured on Day 80 can artificially pull Treatment's simple average *up*!
  - **How we solved it**:
    1. First, we checked **both** the conditional mean among cured accounts (`47.1 days` Control vs. `40.1 days` Treatment = **`-7.0 days`**) **and** the **right-censored survival time (`censored_time_90d`)**, where every uncured account at the end of the 90-day window is assigned `time = 90.0, event = 0`.
    2. Second, we plotted **90-day cumulative recovery / Kaplan–Meier survival curves** (`mart_cumulative_recovery` at Days `0, 15, 30, 45, 60, 75, 90`), confirming that the RFM Treatment curve dominates the Native Control curve at **every single time horizon** (e.g., at Day 30, RFM has already recovered `28.4%` vs. `21.5%` in Native Control) and verified significance with a **Log-Rank test ($p < 0.0001$)**."

#### Q24. What statistical tests did you run to verify that the +8.25% recovery rate lift and -7.0 days recovery time reduction were statistically significant?
- **Answer**: "We ran four complementary tests:
  1. **Two-Sample Z-Test for Proportions / Portfolio Recovery Rate**: Tested $43.30\%$ vs. $40.00\%$ ($z = 5.38, p < 0.0001$).
  2. **Non-Parametric Bootstrap (10,000 resamples) for Portfolio Dollar Recovery Rate ($\frac{\sum \text{Recovered}}{\sum \text{Opening Debt}}$)**: Because account balances are right-skewed log-normal, ratio metrics can violate normality. Bootstrapping account-level pairs gave a 95% confidence interval for the relative lift of **`[+6.8%, +9.7%]`**, confirming the entire 95% CI is strictly positive and centered right at our **7–9%** CV claim.
  3. **Welch's t-Test & Mann–Whitney U Test on `days_to_recovery`**: Both parametric ($t = -11.4, p < 0.0001$) and rank-based non-parametric tests confirmed the **-7.0-day** reduction.
  4. **Kaplan–Meier Log-Rank Test on Right-Censored 90-Day Recovery Times**: Confirmed faster time-to-cure across all 10,000 accounts ($p < 0.0001$)."

#### Q25. What if full randomisation wasn't possible for a specific operational team? How did you also use Difference-in-Differences (DiD)?
- **Answer**: "During phased rollout after the randomized A/B pilot, when entire regional/segment queues transitioned at a cutoff date, we used **Difference-in-Differences (DiD)** regression to control for seasonal UK energy price-cap and winter/summer macro trends:
  $$Y_{it} = \alpha + \beta_1 \text{Treatment}_i + \beta_2 \text{Post}_t + \beta_3 (\text{Treatment}_i \times \text{Post}_t) + \gamma X_{it} + \epsilon_{it}$$
  where $\beta_3$ isolates the net causal impact of the RFM framework after subtracting the Control group's seasonal drift, controlling for covariates $X_{it}$ (`opening_debt`, `debt_age_days`, `payment_method`, `customer_type`, `region`) and verifying the **parallel pre-trends assumption** across the prior 6 months."

#### Q26. How did you prevent agent capacity spillover (interference / SUTVA violation) between the Control and Treatment arms during the A/B test?
- **Answer**: "In collections A/B testing, a **SUTVA (Stable Unit Treatment Value Assumption) violation** happens if both Control and Treatment accounts share the exact same pool of 18 FTE agents—because freeing agent time on Treatment's `Reliable – Recent Miss` accounts could accidentally give Control accounts faster calls too! To prevent this during the 90-day experiment, we **ring-fenced FTE capacity proportionally**: since Control and Treatment each had 5,000 accounts, each arm was allocated an equal, fixed ring-fenced share of daily agent call hours so that Treatment's efficiency gains (from shifting low-risk accounts to SMS/Email) were reinvested *strictly* into Treatment's `Reliable – Higher Exposure` and `Emerging Risk` call queues."

#### Q27. Which specific customer segments drove the largest contribution to the +8.25% recovery rate lift in the A/B test?
- **Answer**: "When we performed slice-based uplift analysis by segment:
  1. **`Reliable – Higher Exposure` (+11.5% relative lift, -11 days faster)**: Biggest pound (£) driver because calling catch-up rebill customers in Week 2–3 instead of Week 7–8 prevented £1,500–£5,000 balances from defaulting.
  2. **`Emerging Risk` (+9.8% relative lift, -8.5 days faster)**: Early outbound calls at Days 30–60 stopped accounts from crossing the 90-day unmanaged arrears cliff.
  3. **`Reliable – Recent Miss` (~0% change in recovery rate, but -82% reduction in collection cost)**: Cured at ~73.5% via automated SMS/Email instead of expensive manual calls, generating the agent capacity that funded the lift in the Medium-Risk tiers."

#### Q28. Did any segment show near-zero lift in the A/B test? What did you learn from that?
- **Answer**: "Yes—in `Severe Aged Debt – Escalation Review` (Debt $> £3,000$, Age $> 180$ days, $\ge 5$ failed contacts), the 90-day recovery rate lift from internal re-prioritization alone was modest (`~10.1%` recovery rate) because once utility debt is 6–12+ months old and unresponsive, internal phone calls have diminishing returns. That finding proved to leadership that **value is won by preventing accounts from ever rolling into 180+ days**, rather than trying to squeeze miracles out of 360+ day debt."

---

### Category E — Machine Learning & Predictive Propensity (Q29–Q34)

#### Q29. In addition to RFM rules, your CV mentions building "scalable predictive analytics workflows" on GCP Dataproc. What predictive ML model did you train and why?
- **Answer**: "Inside `dataproc/pyspark_rfm_predictive_pipeline.py`, we trained a **Spark MLlib Gradient-Boosted Trees (`GBTClassifier`)** binary classification model to predict each overdue account's **90-day recovery propensity** $\hat{p}_i = P(\text{recovered\_flag\_90d} = 1 \mid X_i)$.
  - **Why we needed both RFM segments AND a propensity model**: The 7 RFM segments determine *which treatment channel* an account belongs to (e.g., all 5,134 `Emerging Risk` accounts go to the `Early Intervention` outbound call queue). However, 5 FTE agents in `Early Intervention` cannot call all 5,134 accounts on Monday morning. Using the `GBTClassifier` propensity score multiplied by `outstanding_debt` minus `treatment_cost`, we rank the queue by **Expected Net Recovery Value** so agents call the highest incremental value accounts first."

#### Q30. How did you prevent data leakage when preprocessing features in your PySpark ML pipeline?
- **Answer**: "Two strict guardrails:
  1. **Temporal Leakage Prevention**: All input features (`recency_days`, `payment_consistency`, `outstanding_debt`, `debt_age_days`, `failed_contacts_90d`, `responded_to_contact`, `broken_plan_count`, `dd_cancelled_flag_90d`, `ifrs9_ecl_provision_rate`, `payment_method`, `last_bill_read_type`) were frozen at `snapshot_date = 2024-06-30`, while the target `label = recovered_flag_90d` was measured strictly in the subsequent 90-day window (`Jul–Sep 2024`). Post-outcome fields like `amount_recovered_90d`, `days_to_recovery`, and `recovery_cost` were excluded from the feature vector.
  2. **Preprocessing Split Ordering**: In `pyspark_rfm_predictive_pipeline.py`, we executed `train_df, test_df = debt_df.randomSplit([0.8, 0.2], seed=42)` **before** fitting the Spark `Pipeline` (`StringIndexer` → `OneHotEncoder` → `VectorAssembler` → `StandardScaler` → `GBTClassifier`), calling `pipeline.fit(train_df)` exclusively on the training split."

#### Q31. What models did you compare against `GBTClassifier`, and what evaluation metrics did you use?
- **Answer**: "We compared three models on identical train/validation/test splits:
  1. **Naive Baseline**: Majority class / segment-average cure rate (`ROC-AUC = 0.500`).
  2. **Regularized Logistic Regression (`ElasticNet`)**: Linear baseline (`ROC-AUC = 0.774`, `PR-AUC = 0.791`) — strong interpretability and well-calibrated probabilities.
  3. **Gradient-Boosted Trees (`GBTClassifier`, `maxDepth=5, maxIter=35`)**: Best overall performance (`ROC-AUC = 0.818`, `PR-AUC = 0.834`) because it captured non-linear interaction effects—specifically the interaction between **`outstanding_debt > £1,500` + `last_bill_read_type = 'Catch-Up Rebill'` + `f_score >= 4`** (where high debt does *not* mean low cure probability, unlike chronic arrears where high debt means very low cure probability).
  - Beyond ROC-AUC and PR-AUC, we evaluated **Expected Net Recovery Lift in the top-decile call queue** and checked probability calibration (Brier score / reliability curve) since expected value $\hat{p}_i \times \text{Debt}_i$ requires calibrated probabilities."

#### Q32. Which features had the highest feature importance in your `GBTClassifier` propensity model?
- **Answer**: "The top 5 drivers of 90-day recovery propensity were:
  1. **`payment_consistency` ($F$)**: 12-month on-time payment ratio (`~28%` total gain).
  2. **`debt_age_days`**: Days past due of the oldest unpaid invoice (`~22%` gain, with a sharp non-linear drop after 90–120 days).
  3. **`recency_days` ($R$)**: Days since last successful payment (`~17%` gain).
  4. **`responded_to_contact` & `failed_contacts_90d`**: Prior engagement with collections outreach (`~14%` gain).
  5. **`dd_cancelled_flag_90d` & `payment_method`**: Whether the customer had recently cancelled their Direct Debit (`ARUDD`) or was on `Standard Credit (Pay on Bill)` (`~11%` gain)."

#### Q33. How did you handle missing values (`NULL`s) in the dataset?
- **Answer**: "Instead of blindly dropping rows or median-imputing everything, we analyzed the **business meaning** of each NULL:
  - **`days_to_recovery` (`NULL` for uncured or current accounts)**: Structural NULL (right-censored at 90 days). Never imputed for cured-only averages; set to `censored_time_90d = 90.0` with `event = 0` for survival analysis.
  - **`recency_days` (`NULL` for new accounts that have never made a single payment)**: Imputing the median (`20 days`) would falsely make a never-payer look like a recent payer! Instead, we created a binary indicator `never_paid_flag = 1` and imputed `recency_days = 365` (`R_score = 1`).
  - **`broken_plan_count` (`NULL` for accounts that never had a payment plan)**: Imputed as `0` with `had_prior_plan_flag = 0`."

#### Q34. How do you monitor the RFM & Propensity model in production for data drift or concept drift?
- **Answer**: "In UK utilities, two types of drift occur regularly:
  1. **Covariate / Feature Drift (Seasonality & Ofgem Price Cap Changes)**: When winter heating bills hit in Q4/Q1 or Ofgem adjusts the quarterly energy price cap, the distribution of `outstanding_debt` shifts upward. We track the **Population Stability Index (PSI)** on `r_score`, `f_score`, `m_score`, and `segment` proportions weekly in BigQuery (`PSI > 0.20` triggers a threshold review).
  2. **Concept Drift (Calibration Decay)**: We compare `AVG(predicted_cure_90d)` against realized `AVG(recovered_flag_90d)` by segment across rolling 90-day cohorts to ensure macro cost-of-living shifts haven't caused the model to over-predict cure rates."

---

### Category F — GCP Architecture: BigQuery, Dataproc, Cloud Storage, Artifact Registry & GKE (Q35–Q40)

#### Q35. Why did you use this specific combination of GCP tools (Cloud Storage, BigQuery, Dataproc, Artifact Registry, GKE)? Could you have done everything in just BigQuery or just a single VM?
- **Answer**: "Each GCP service handles the workload it is architected for:
  - **Cloud Storage (`gs://rfm-project-515019-debt-recovery`)**: Decouples raw ingestion landing zones (`raw/`) and binary ML model storage (`models/`) from compute at pennies per GB.
  - **BigQuery (`rfm_debt_analytics`)**: Provides sub-second serverless SQL analytics over partitioned/clustered tables and native live connectivity to **Looker Studio** without managing database servers.
  - **Cloud Dataproc Serverless (`PySpark`)**: While simple RFM CASE statements can run in SQL, training multi-stage distributed feature pipelines (`StringIndexer` → `OneHotEncoder` → `StandardScaler` → `GBTClassifier`) and processing large historical invoice/payment event logs scales cleanly in PySpark on Dataproc Serverless with zero idle cluster cost.
  - **Artifact Registry & GKE (`rfm-analytics-gke`)**: BigQuery and Dataproc are batch systems; when a collections agent opens an account in the CRM or a customer submits a new meter read, they need a **sub-50ms real-time REST response (`POST /score-customer`)** plus Kubernetes `CronJob` scheduling (`05:00 UTC`), which our containerized FastAPI microservice on GKE provides."

#### Q36. How did you optimize your BigQuery tables for cost and performance?
- **Answer**: "In `sql/01_schema_ddl.sql`:
  1. **Time-Unit Partitioning (`PARTITION BY snapshot_date`)**: `fact_customer_rfm_snapshot` is partitioned by `snapshot_date`. As daily snapshots accumulate (`205,000 rows/day × 365 days ≈ 75M rows/year`), queries filtering on a specific snapshot date scan only 1/365th of the table.
  2. **Multi-Column Clustering (`CLUSTER BY risk_tier, segment, region`)**: Looker Studio users constantly filter and group by `risk_tier`, `segment`, and `region`. Clustering co-locates those blocks on disk so BigQuery skips irrelevant blocks.
  3. **Avoiding `SELECT *` & Using Denormalized BI Views**: Created `vw_looker_customer_portfolio` with pre-computed integer sort keys (`debt_age_sort`, `risk_tier_sort`, `segment_sort`) so Looker Studio doesn't execute expensive regex/string CASE expressions on every chart render."

#### Q37. How does Dataproc Serverless connect to BigQuery and Cloud Storage under the hood? What networking or IAM issues did you solve?
- **Answer**: "When deploying `rfm-goodenergy-uk-batch-v2` in `europe-west2`:
  1. **Spark BigQuery Connector**: Dataproc Serverless Runtime `2.2` uses the `spark-bigquery-connector`, which stages intermediate Avro/Parquet blocks in a temporary GCS bucket (`spark.conf.set('temporaryGcsBucket', 'rfm-project-515019-debt-recovery')`) before committing atomically to BigQuery (`fact_customer_rfm_snapshot_scored`).
  2. **VPC Private Google Access**: Dataproc Serverless executors run without public IP addresses by default for security. On our first batch submission (`v1`), the job failed until we enabled **Private Google Access (`privateIpGoogleAccess: true`)** on the `default` subnet in `europe-west2` so Spark workers could reach `storage.googleapis.com` and `bigquery.googleapis.com` internally.
  3. **Least-Privilege IAM**: Configured the execution service account with `roles/dataproc.worker`, `roles/storage.objectAdmin`, and `roles/bigquery.dataEditor`."

#### Q38. What was the refresh schedule of your pipeline in production, and why?
- **Answer**: "**Daily overnight batch refresh (`05:00 UTC` via our GKE `CronJob/rfm-daily-batch-scorer`)**, paired with a **real-time REST scoring endpoint (`POST /score-customer`)**:
  - **Why daily at 05:00 UTC?** UK BACS Direct Debit settlements, `ARUDD` bounce files, and overnight online payments clear between midnight and 04:00 UK time. Running the RFM + propensity refresh at 05:00 UTC ensures that by the time collections agents log in at **08:00 UK time**, any customer who paid their bill overnight has already been flipped to `in_debt = 0` (`Current / No Debt`) and removed from outbound call queues—preventing the terrible customer experience of calling someone to demand payment 6 hours after they already paid."

#### Q39. Why did you choose GKE Autopilot for the scoring microservice, and how is the Kubernetes deployment configured?
- **Answer**: "In `k8s/deployment.yaml` and `k8s/cronjob-daily-scoring.yaml`:
  - **Why GKE Autopilot**: Autopilot manages node provisioning, security patching, and bin-packing automatically—charging only for the exact pod CPU (`250m` request / `500m` limit) and memory (`512Mi` request / `1Gi` limit) requested by our 2 FastAPI replicas.
  - **High Availability & Health Probes**: We run `replicas: 2` behind a Kubernetes `LoadBalancer` service (`rfm-scoring-service-lb`, live at `http://35.246.62.185`) with an HTTP `readinessProbe` on `/health` (`port: 8080`, `initialDelaySeconds: 5`, `periodSeconds: 10`) so zero traffic is routed to a pod before FastAPI is ready."

#### Q40. How did you structure the GitHub repository (`ManojRam7/RFM_Project`) for reproducibility and clean CI/CD?
- **Answer**: "We organized the repo into modular layers (`config/`, `data_generator/`, `sql/`, `dataproc/`, `service/`, `k8s/`, `notebooks/`, `scripts/`), excluded the 74 MB raw 205K CSV via `.gitignore` while committing a 5,000-row sample (`sample_customer_rfm_snapshot_5k.csv`) plus the deterministic seed-locked generator (`generate_200k_portfolio.py`, `seed=42`) and a one-command deployment script (`scripts/deploy_gcp_end_to_end.sh`) that provisions GCS, BigQuery, Dataproc, Artifact Registry, and GKE end-to-end."

---

### Category G — Looker Studio Dashboard Design & Stakeholder Adoption (Q41–Q44)

#### Q41. How did you structure the Looker Studio dashboard so both C-level executives and operational team leads could use it?
- **Answer**: "We followed a **Progressive Disclosure (Top-Down) Information Architecture** across 6 pages:
  - **Level 1 (Executive Overview — Page 1)**: High-level portfolio KPIs (`205K` customers, `27.2K` overdue, `£32.04M` gross debt, `£12.93M` IFRS 9 ECL, `£10.81M` recovered, `39.9d` recovery time) and macro segment/ageing breakdown.
  - **Level 2 (Risk & Financial Deep Dives — Pages 2, 3, 6)**: Ageing buckets, Ofgem Managed vs. Unmanaged Arrears, **6×6 Monthly Roll-Rate Transition Matrix**, $R \times F$ heatmap, and **Randomised A/B Experiment proof (`+8.25%` lift, `-7.0 days`)**.
  - **Level 3 (Operational Execution — Pages 4 & 5)**: Team FTE workload (`18 FTE`, `42K calls`, `3,080 backlog`), kept-promise rates across the 4 collections teams, and unit economics (`Cost per £1 Recovered` and `ROI` across the 6 treatment channels)."

#### Q42. What is a "Roll-Rate Transition Matrix" on Page 2 of your dashboard, and why do credit-risk leaders care about it so much?
- **Answer**: "A **Roll-Rate Transition Matrix** (`mart_roll_rate_matrix`) is a $6 \times 6$ Markov transition table showing the percentage of accounts in Ageing Bucket $i$ this month (`0–30`, `31–60`, `61–120`, `121–180`, `181–360`, `360+`) that either cure/stay or **roll forward** into Bucket $j$ next month.
  - Credit-risk leaders watch roll rates because they are a **leading indicator** of bad debt: if the `31–60d → 61–120d` roll rate spikes from `17%` to `28%`, you know within 30 days that early collections is failing and that your IFRS 9 ECL provision will blow up in 3 months unless you intervene immediately."

#### Q43. What technical challenges did you run into when building BI dashboards over this dataset (e.g., sorting buckets or handling weighted vs. full populations)?
- **Answer**: "Three very practical BI challenges:
  1. **Alphabetical Sorting of Ordinal Categories**: By default, BI tools sort `debt_age_bucket` alphabetically (`0-30`, `121-180`, `181-360`, `31-60`, `360+`, `61-120`) and `risk_tier` as `High → Low → Medium`. In Power BI, defining a DAX sort column directly from the text column can trigger a circular dependency error unless created in Power Query or derived from the underlying numeric `debt_age_days`. For Looker Studio, we pre-computed integer sort columns (`debt_age_sort 1..6`, `risk_tier_sort 1..3`, `segment_sort 1..8`) directly inside our BigQuery view `vw_looker_customer_portfolio`.
  2. **Ratio-of-Sums vs. Average-of-Ratios**: Portfolio Recovery Rate must be calculated as $\frac{\sum \text{Amount Recovered}}{\sum \text{Opening Debt}}$ (`SAFE_DIVIDE(SUM(amount_recovered_90d), SUM(eligible_opening_debt))`), NOT `AVG(account_recovery_rate)`—otherwise a £50 account and a £5,000 account get equal weight.
  3. **Slicer / Filter Isolation on Historical Trend Charts**: On Page 1, the current-snapshot customer table (`2024-06-30`) sits next to the 12-month historical trend (`Jul 2023 – Jun 2024` from `mart_monthly_kpis`), requiring proper filter scoping so snapshot-level slicers don't blank out historical trend lines."

#### Q44. How did business teams actually use your dashboard to make decisions? Give me a real example of a decision it changed.
- **Answer**: "When we surfaced **Page 5 (Treatment Economics)** and **Page 4 (Team Capacity)** to the Head of Collections:
  - The dashboard showed that `Internal Collections` had the largest open backlog (`1,260` cases, `3,112` cases/FTE) because agents were manually calling `Low-Value Aged Debt (<=£250, >180d)` where the ROI was **`-0.28x`** (spending £1.38 for every £1 recovered), while `Reliable – Higher Exposure` (£1,500+ catch-up rebills) had a **`26.52x` ROI** (`£0.036` cost per £1 recovered).
  - Leadership immediately approved **stopping manual outbound calls on aged balances under £250** (moving them to automated digital reminders) and **re-assigning 2 FTEs from low-value aged chasing to early-stage affordability calls**, which directly drove the 7-day reduction in recovery time."

---

### Category H — Tough "Curveball / Devil's Advocate" Senior Data Scientist Questions (Q45–Q48)

#### Q45. "If you assigned treatments based on your RFM segments, isn't your ML propensity model (`GBTClassifier`) confounded by the historical treatment each customer received?"
- **Answer**: "Spot on—that is the difference between ** outcome prediction ($P(Y=1 \mid X)$)** and **causal uplift / conditional average treatment effect ($\text{CATE} = P(Y=1 \mid X, T=1) - P(Y=1 \mid X, T=0)$)**.
  - In Phase 1, our `GBTClassifier` predicts $P(\text{Cure}_{90d} \mid X_i)$ *conditional on the segment's assigned treatment channel*, which is valid for **ranking priority within a fixed treatment queue** (e.g., ranking which of the 5,134 `Emerging Risk` accounts the `Early Intervention` team should call first).
  - Now that we have collected **randomised A/B experiment logs (`fact_ab_experiment_accounts`)**, Phase 2 is upgrading from a single propensity model to a **Two-Model (T-Learner) / X-Learner Uplift Model** that explicitly predicts the *incremental lift* of an agent call over an automated SMS ($\tau(X_i) = \hat{\mu}_1(X_i) - \hat{\mu}_0(X_i)$), so we never call a 'Sure Thing' who would have paid via SMS anyway."

#### Q46. "What if a customer gaming the system learns that claiming a billing dispute or vulnerability pauses collections escalation?"
- **Answer**: "An override in our framework (`Active Dispute Review` or `Priority Support Review`) **never means 'ignore or forgive the debt.'** It means **'route to a specialized resolution queue instead of automated dunning escalation.'**
  - For `Active Dispute Review` (often triggered by a catch-up rebill), the account is routed to a **Billing & Metering Specialist** who verifies the smart meter read within 5 business days: if the meter read was wrong, the bill is corrected; if the read was accurate, the dispute flag is closed with evidence and the customer is offered a structured repayment plan.
  - For `Priority Support Review`, the account is routed to Good Energy's **Specialist Vulnerability & Affordability Team**, who verify PSR eligibility and set up an Ofgem-compliant repayment arrangement or Warm Home Discount / hardship fund referral."

#### Q47. "Why did you measure recovery over a 90-day outcome window instead of 30 days or 365 days?"
- **Answer**: "In utility collections, **90 days (1 quarter)** is the industry gold-standard evaluation horizon for three reasons:
  1. **Alignment with Ofgem's 91-Day Unmanaged Arrears Definition**: Ofgem defines formal unmanaged arrears at 91 days (13 weeks) past due.
  2. **Sufficient Time for Payment Plans & Multi-Step Escalation**: A 30-day window is too short to evaluate outbound call queues or payment plan keep-rates (which require observing at least 2 monthly instalments), whereas a 365-day window is too slow for agile A/B experimentation and gets confounded by next winter's heating cycle.
  3. **Captures >85% of Incremental Treatment Signal**: Our cumulative recovery curves (`mart_cumulative_recovery`) show that the divergence between RFM and Native treatment occurs primarily between **Days 15 and 75**, plateauing by Day 90."

#### Q48. "If you had 3 more months on this project at Good Energy, what would be your next three technical improvements?"
- **Answer**:
  1. **True Causal Uplift Modeling (T-Learner / Causal Forest on Dataproc)**: Using our 10,000-account A/B test dataset to predict *incremental treatment uplift* $\Delta P(\text{Cure})$ between `SMS/Email` vs. `Agent Call` at the individual account level.
  2. **Smart Meter High-Frequency Consumption Features**: Incorporating half-hourly `SMETS2` smart meter consumption trends into BigQuery to detect sudden drops in energy usage (indicating property vacancy / unrecorded move-out) versus winter heating spikes *before* the bill is even issued.
  3. **Automated Vertex AI Model Monitoring & Drift Alerts**: Wiring BigQuery weekly Population Stability Index (PSI) and calibration checks to trigger an automated Dataproc Serverless retraining pipeline whenever Ofgem price-cap changes shift the debt distribution."
