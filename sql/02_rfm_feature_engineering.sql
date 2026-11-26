-- =============================================================================
-- 02_rfm_feature_engineering.sql
-- Point-in-Time RFM Feature Engineering, IFRS 9 ECL & Ofgem Governance Views
-- =============================================================================

CREATE OR REPLACE VIEW `rfm-project-515019.rfm_debt_analytics.vw_rfm_scored_portfolio` AS
WITH scored AS (
  SELECT
    *,
    CASE
      WHEN recency_days <= 30 THEN 5
      WHEN recency_days <= 60 THEN 4
      WHEN recency_days <= 90 THEN 3
      WHEN recency_days <= 180 THEN 2
      ELSE 1
    END AS calc_r_score,
    CASE
      WHEN payment_consistency >= 0.90 THEN 5
      WHEN payment_consistency >= 0.75 THEN 4
      WHEN payment_consistency >= 0.50 THEN 3
      WHEN payment_consistency >= 0.25 THEN 2
      ELSE 1
    END AS calc_f_score,
    CASE
      WHEN outstanding_debt <= 150 THEN 5
      WHEN outstanding_debt <= 500 THEN 4
      WHEN outstanding_debt <= 1500 THEN 3
      WHEN outstanding_debt <= 3000 THEN 2
      ELSE 1
    END AS calc_m_score,
    ROUND(outstanding_debt - ifrs9_ecl_provision_gbp, 2) AS net_carrying_receivable_gbp,
    ROUND(amount_recovered_90d - recovery_cost, 2) AS expected_net_value
  FROM `rfm-project-515019.rfm_debt_analytics.fact_customer_rfm_snapshot`
)
SELECT
  *,
  CASE
    WHEN active_dispute = 1 THEN 'Hold Escalation - Route to Billing/Metering Catch-Up Dispute Team'
    WHEN psr_flag = 1 OR vulnerability_flag = 1 THEN 'Ofgem PSR / Vulnerability Protection - Specialist Affordability Review'
    WHEN active_payment_plan = 1 THEN 'Ofgem Managed Debt - Active Plan Monitoring (Do Not Escalate)'
    ELSE recommended_action
  END AS operational_next_best_action
FROM scored;
