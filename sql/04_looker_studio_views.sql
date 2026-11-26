-- =============================================================================
-- 04_looker_studio_views.sql
-- Pre-built Reporting Views for the 6-Page Looker Studio Dashboard
-- Includes UK DNO Region, Ofgem Debt Category, Payment Method, Meter/Read Type & IFRS 9 ECL
-- =============================================================================

CREATE OR REPLACE VIEW `rfm-project-515019.rfm_debt_analytics.vw_looker_customer_portfolio` AS
SELECT
  customer_id,
  account_id,
  snapshot_date,
  customer_type,
  region,
  dno_region,
  payment_method,
  dd_cancelled_flag_90d,
  fuel_tariff_type,
  meter_type,
  last_bill_read_type,
  in_debt,
  ofgem_debt_category,
  outstanding_debt,
  ifrs9_ecl_provision_rate,
  ifrs9_ecl_provision_gbp,
  ROUND(outstanding_debt - ifrs9_ecl_provision_gbp, 2) AS net_carrying_receivable_gbp,
  CASE WHEN in_debt = 1 THEN outstanding_debt ELSE 0 END AS eligible_opening_debt,
  debt_age_days,
  debt_age_bucket,
  debt_age_sort,
  CASE WHEN in_debt = 1 AND debt_age_days <= 60 THEN 1 ELSE 0 END AS is_0_60_day_debt,
  CASE WHEN in_debt = 1 AND debt_age_days > 180 THEN outstanding_debt ELSE 0 END AS debt_180_plus_gbp,
  CASE WHEN in_debt = 1 AND debt_age_days > 180 THEN 1 ELSE 0 END AS is_180_plus_day_debt,
  CASE WHEN in_debt = 1 AND debt_age_days > 360 THEN 1 ELSE 0 END AS is_360_plus_day_debt,
  invoices_due_12m,
  invoices_paid_on_time_12m,
  payment_consistency,
  recency_days,
  r_score,
  f_score,
  m_score,
  rfm_code,
  risk_index,
  risk_tier,
  risk_tier_sort,
  failed_contacts_90d,
  responded_to_contact,
  broken_plan_count,
  active_payment_plan,
  psr_flag,
  vulnerability_flag,
  vulnerability_status,
  CASE WHEN psr_flag = 1 OR vulnerability_flag = 1 THEN 1 ELSE 0 END AS priority_support_flag,
  active_dispute,
  segment,
  CASE segment
    WHEN 'Reliable - Recent Miss' THEN 1
    WHEN 'Reliable - Higher Exposure' THEN 2
    WHEN 'Emerging Risk' THEN 3
    WHEN 'Persistent Delinquency - Responsive' THEN 4
    WHEN 'Persistent Delinquency - Unresponsive' THEN 5
    WHEN 'Severe Aged Debt - Escalation Review' THEN 6
    WHEN 'Low-Value Aged Debt - Economic Review' THEN 7
    ELSE 8
  END AS segment_sort,
  override_flag,
  recommended_action,
  treatment_channel,
  recovered_flag_90d,
  amount_recovered_90d,
  days_to_recovery,
  external_agency_flag,
  recovery_cost,
  net_recovery
FROM `rfm-project-515019.rfm_debt_analytics.fact_customer_rfm_snapshot`;
