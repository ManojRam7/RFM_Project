# Looker Studio Complete 6-Page Dashboard Specification (`rfm-project-515019`)

This guide maps the BigQuery tables and views in `rfm-project-515019.rfm_debt_analytics` directly to the **6-page Looker Studio Executive Dashboard**, calibrated to **Good Energy Group PLC (Great Britain / Ofgem Jurisdiction, `~£32.04M` Trade Receivables)** and your 4 resume bullets.

---

## 1. Connecting Looker Studio to BigQuery

1. Open [Looker Studio](https://lookerstudio.google.com/) → **Create → Report**.
2. Select the **BigQuery** connector → Project **`rfm-project-515019`** → Dataset **`rfm_debt_analytics`**.
3. Add the following BigQuery data sources to the report:
   - `vw_looker_customer_portfolio` (`205,000` Great Britain customer rows with Ofgem, DNO, Payment Method, Meter Read Type, and IFRS 9 ECL fields)
   - `vw_ab_experiment_summary` & `fact_ab_experiment_accounts` (Randomised A/B test results: `+8.25%` relative recovery rate lift, `-7.0 days` recovery time)
   - `mart_monthly_kpis` (12-month historical portfolio trend at `~£32M` Good Energy scale)
   - `mart_team_performance` (In-house collections team operations)
   - `mart_treatment_performance` (Recovery treatment unit economics & ROI)
   - `mart_roll_rate_matrix` (6×6 monthly debt-ageing transition heatmap)
   - `mart_cumulative_recovery` (90-day Kaplan-Meier / cumulative recovery curves)

---

## 2. Page-by-Page Visual Configuration

### Page 1 — Executive Overview (Good Energy UK Portfolio)
- **Top Filter Controls** (`vw_looker_customer_portfolio`):
  - `region` (`England`, `Scotland`, `Wales`), `dno_region`, `customer_type` (`Domestic`, `Commercial`), `payment_method`, `ofgem_debt_category`, `risk_tier`, `vulnerability_status`
- **Scorecard Row**:
  1. **Total GB Customers**: `COUNT(customer_id)` → `205,000`
  2. **Customers in Overdue Debt**: `SUM(in_debt)` → `27,193` (`13.26%` of portfolio — aligned with Ofgem UK delinquency rate)
  3. **Gross Overdue Receivables**: `SUM(outstanding_debt)` → `£32.04M` (`£1,178` overall avg; `£1,671` Ofgem Domestic Unmanaged Arrears avg)
  4. **IFRS 9 ECL Provision**: `SUM(ifrs9_ecl_provision_gbp)` → `£12.93M` (`£19.11M` Net Carrying Receivable)
  5. **90-Day Recovery Rate (RFM Model)**: `43.30%` (`+8.25%` relative lift over `40.00%` Native Model)
  6. **Avg Recovery Time**: `AVG(days_to_recovery)` → `39.8 – 40.1 days` (`-7.0 days` vs. Native baseline)
- **Charts**:
  - **Historical Monthly Recovery Rate & Recovery Time Trend** (Line Chart, `mart_monthly_kpis`): `recovery_rate` (`40.0% → 43.3%`) & `avg_days_to_recovery` (`47.1d → 40.1d`).
  - **Overdue Debt by Behavioural Segment** (Horizontal Bar Chart, `vw_looker_customer_portfolio`, filter `in_debt = 1`): Dimension `segment` (sorted by `segment_sort`), Metric `SUM(outstanding_debt)`.
  - **Customers in Debt by Ageing Bucket** (Donut Chart, `vw_looker_customer_portfolio`, filter `in_debt = 1`): Dimension `debt_age_bucket` (sorted by `debt_age_sort`), Metric `SUM(in_debt)`.
  - **Segment & IFRS 9 KPI Summary Matrix** (Table with Heatmap formatting, filter `in_debt = 1`): Dimension `segment`, Metrics: Overdue Customers, Gross Debt (`£`), IFRS 9 ECL (`£`), Recovery Rate (`%`), Avg Recovery Days, Net Recovery (`£`).

---

### Page 2 — Debt Portfolio, Ofgem Categories & Ageing Exposure
- **Scorecards** (`vw_looker_customer_portfolio`, filter `in_debt = 1`):
  - `0–60 Day Early Arrears Customers`: `SUM(is_0_60_day_debt)`
  - `180+ Day Aged Debt Value`: `SUM(debt_180_plus_gbp)`
  - `360+ Day Aged Customers`: `SUM(is_360_plus_day_debt)`
  - `Ofgem Unmanaged Arrears (91d+ No Plan) Avg`: `£1,671` (Domestic)
  - `Ofgem Managed Debt (Active Plan) Avg`: `£1,068`
- **Charts**:
  - **Customers & Gross Debt + IFRS 9 ECL by Ageing Bucket** (Combo Column + Line Chart, sorted by `debt_age_sort`).
  - **Risk Tier Profile by Debt Age** (100% Stacked Column Chart, breakdown `risk_tier` sorted by `risk_tier_sort`: `Low → Medium → High`).
  - **Debt Exposure by GB Nation & UK DNO Region** (Bar Chart: `dno_region` / `region`).
  - **Monthly Debt-Bucket Roll-Rate Transition Matrix (%)** (Pivot Table with Heatmap, `mart_roll_rate_matrix`).

---

### Page 3 — RFM Segmentation, UK Billing Signals & Risk Profiles
- **Charts**:
  - **Overdue Debt & Delinquency Rate by Payment Method** (`Standard Credit / Pay on Bill` vs. `Variable/Fixed Direct Debit` vs. `BACS Commercial` vs. `Smart Prepay`).
  - **Impact of Catch-Up Rebills (`last_bill_read_type`) & Direct Debit Cancellations (`dd_cancelled_flag_90d`) by Segment**.
  - **R-Score × F-Score Customer Distribution Heatmap** (Row `r_score`, Column `f_score`, Metric `SUM(in_debt)`).
  - **Segment & Ofgem PSR / Vulnerability Override Governance Table**.

---

### Page 4 — Recovery Operations & Team Capacity (`mart_team_performance`)
- **Scorecards**: `18 FTE`, `42.0K` Monthly Calls, `65.3%` Contact Rate, `62.5%` Kept-Promise Rate, `3,080` Open Backlog.
- **Charts**: Calls by Team (`Early Intervention`, `Payment Support`, `Internal Collections`, `Specialist Review`), Contact & Kept-Promise Rates by Team, Team Productivity Matrix.

---

### Page 5 — Treatment Effectiveness & Recovery Economics (`mart_treatment_performance`)
- **Charts**:
  - **Recovery ROI by Treatment Channel** (sorted by `treatment_sort`)
  - **Cost per £1 Recovered by Treatment Channel**
  - **90-Day Recovery Rate & Cure Rate by Treatment Channel**
  - **Net Recovery (`£`) by Customer Segment**

---

### Page 6 — Randomised A/B Experimentation: RFM Model vs. Native Model
- **Scorecards** (`vw_ab_experiment_summary`):
  - **Relative Recovery Rate Lift**: **`+8.25%`** (*satisfies CV: improved average recovery rates by 7–9%*; `40.00%` Native Model vs. `43.30%` RFM Model)
  - **Average Recovery Time Reduction**: **`-7.0 days`** (*satisfies CV: reducing average recovery time by seven days*; `47.1 days` Native Model vs. `40.1 days` RFM Model)
  - **Experiment Sample Size**: **`10,000` Overdue Accounts** (`5,000` Native Control vs. `5,000` RFM Treatment)
  - **Statistical Significance**: **`z = 5.38, p < 0.0001`**
- **Charts**:
  - **A/B Recovery Rate Comparison (`Native Ageing-Only Model` vs. `RFM Risk Segmentation Model`)**
  - **A/B Average Days to Recovery (`47.1d` vs. `40.1d`)**
  - **90-Day Cumulative Recovery Curve (`mart_cumulative_recovery`)**
