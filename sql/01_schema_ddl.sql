-- =============================================================================
-- 01_schema_ddl.sql
-- BigQuery Schema DDL for Good Energy UK (Great Britain) RFM Debt Risk Warehouse
-- Project: rfm-project-515019 | Dataset: rfm_debt_analytics | Region: europe-west2
-- Calibrated to Good Energy Group PLC Annual Report (~£32M Trade Receivables)
-- & Ofgem Social Obligations Reporting (Managed Debt vs. Unmanaged Arrears)
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS `rfm-project-515019.rfm_debt_analytics`
OPTIONS (
  location = 'europe-west2',
  description = 'Good Energy UK (Ofgem GB) RFM Customer Debt Risk Segmentation, IFRS 9 ECL & A/B Experimentation Warehouse'
);

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.fact_customer_rfm_snapshot` (
  customer_id STRING NOT NULL,
  account_id STRING NOT NULL,
  snapshot_date DATE NOT NULL,
  customer_type STRING,
  region STRING,
  dno_region STRING,
  payment_method STRING,
  dd_cancelled_flag_90d INT64,
  fuel_tariff_type STRING,
  meter_type STRING,
  last_bill_read_type STRING,
  in_debt INT64,
  ofgem_debt_category STRING,
  outstanding_debt FLOAT64,
  ifrs9_ecl_provision_rate FLOAT64,
  ifrs9_ecl_provision_gbp FLOAT64,
  debt_age_days INT64,
  debt_age_bucket STRING,
  debt_age_sort INT64,
  invoices_due_12m INT64,
  invoices_paid_on_time_12m INT64,
  payment_consistency FLOAT64,
  recency_days INT64,
  r_score INT64,
  f_score INT64,
  m_score INT64,
  rfm_code STRING,
  risk_index FLOAT64,
  risk_tier STRING,
  risk_tier_sort INT64,
  failed_contacts_90d INT64,
  responded_to_contact INT64,
  broken_plan_count INT64,
  active_payment_plan INT64,
  psr_flag INT64,
  vulnerability_flag INT64,
  vulnerability_status STRING,
  active_dispute INT64,
  segment STRING,
  override_flag STRING,
  recommended_action STRING,
  treatment_channel STRING,
  recovered_flag_90d INT64,
  amount_recovered_90d FLOAT64,
  days_to_recovery FLOAT64,
  external_agency_flag INT64,
  recovery_cost FLOAT64,
  net_recovery FLOAT64
)
PARTITION BY snapshot_date
CLUSTER BY risk_tier, segment, region;

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.fact_ab_experiment_accounts` (
  experiment_id STRING NOT NULL,
  customer_id STRING NOT NULL,
  account_id STRING NOT NULL,
  experiment_group STRING NOT NULL,
  model_methodology STRING,
  region STRING,
  dno_region STRING,
  customer_type STRING,
  payment_method STRING,
  ofgem_debt_category STRING,
  risk_tier STRING,
  segment STRING,
  opening_debt FLOAT64,
  recovered_flag_90d INT64,
  amount_recovered_90d FLOAT64,
  account_recovery_rate FLOAT64,
  days_to_recovery FLOAT64,
  censored_time_90d FLOAT64,
  recovery_cost FLOAT64,
  net_recovery FLOAT64
)
CLUSTER BY experiment_group, risk_tier;

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.mart_monthly_kpis` (
  month DATE NOT NULL,
  opening_debt FLOAT64,
  amount_recovered FLOAT64,
  recovery_rate FLOAT64,
  cure_rate FLOAT64,
  avg_days_to_recovery FLOAT64,
  recovery_cost FLOAT64,
  cost_per_pound FLOAT64,
  net_recovery FLOAT64
);

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.mart_team_performance` (
  team STRING NOT NULL,
  fte INT64,
  calls INT64,
  contact_rate FLOAT64,
  promise_rate FLOAT64,
  kept_promise_rate FLOAT64,
  backlog INT64,
  avg_handle_min FLOAT64,
  successful_contacts INT64,
  promises INT64,
  kept_promises INT64,
  cases_per_fte INT64
);

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.mart_treatment_performance` (
  treatment STRING NOT NULL,
  customers INT64,
  opening_debt FLOAT64,
  amount_recovered FLOAT64,
  recovery_rate FLOAT64,
  cure_rate FLOAT64,
  recovery_cost FLOAT64,
  cost_per_pound FLOAT64,
  net_recovery FLOAT64,
  roi FLOAT64,
  treatment_sort INT64
);

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.mart_roll_rate_matrix` (
  current_bucket STRING NOT NULL,
  current_bucket_sort INT64,
  next_month_bucket STRING NOT NULL,
  next_bucket_sort INT64,
  transition_pct INT64
);

CREATE OR REPLACE TABLE `rfm-project-515019.rfm_debt_analytics.mart_cumulative_recovery` (
  days_since_assignment INT64 NOT NULL,
  model_arm STRING NOT NULL,
  cumulative_recovery_rate FLOAT64
);
