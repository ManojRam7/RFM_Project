#!/usr/bin/env python3
"""
FastAPI Microservice for Real-Time & Batch RFM Debt Risk Scoring on GKE
Calibrated for Good Energy Limited (Great Britain / Ofgem Jurisdiction) & IFRS 9 ECL.
Deployed via Google Cloud Artifact Registry -> Google Kubernetes Engine (GKE).
"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title="Good Energy UK RFM Debt Risk, Ofgem Governance & Next-Best-Action Service",
    version="1.1.0",
    description="Real-time RFM segmentation, IFRS 9 ECL provision, Ofgem debt category, and recovery recommendation API on GKE",
)


class CustomerDebtInput(BaseModel):
    customer_id: str = Field(..., example="C000105")
    account_id: str = Field(..., example="A000105")
    customer_type: str = Field("Domestic", example="Domestic")
    region: str = Field("England", example="England")
    dno_region: str = Field("South West (NGED - Good Energy HQ Region)")
    payment_method: str = Field("Variable Direct Debit", example="Variable Direct Debit")
    dd_cancelled_flag_90d: int = Field(0, ge=0, le=1)
    last_bill_read_type: str = Field("Actual Smart Read", example="Catch-Up Rebill After Estimate")
    recency_days: int = Field(..., ge=0, example=24)
    payment_consistency: float = Field(..., ge=0.0, le=1.0, example=0.92)
    outstanding_debt: float = Field(..., ge=0.0, example=320.0)
    debt_age_days: int = Field(..., ge=0, example=38)
    failed_contacts_90d: int = Field(0, ge=0)
    responded_to_contact: int = Field(1, ge=0, le=1)
    psr_flag: int = Field(0, ge=0, le=1)
    vulnerability_flag: int = Field(0, ge=0, le=1)
    active_dispute: int = Field(0, ge=0, le=1)
    active_payment_plan: int = Field(0, ge=0, le=1)


def score_customer_record(payload: CustomerDebtInput) -> dict:
    # 1. RFM 1-5 favourable scores
    r = 5 if payload.recency_days <= 30 else 4 if payload.recency_days <= 60 else 3 if payload.recency_days <= 90 else 2 if payload.recency_days <= 180 else 1
    f = 5 if payload.payment_consistency >= 0.90 else 4 if payload.payment_consistency >= 0.75 else 3 if payload.payment_consistency >= 0.50 else 2 if payload.payment_consistency >= 0.25 else 1
    m = 5 if payload.outstanding_debt <= 150 else 4 if payload.outstanding_debt <= 500 else 3 if payload.outstanding_debt <= 1500 else 2 if payload.outstanding_debt <= 3000 else 1
    rfm_code = f"{r}{f}{m}"

    # 2. Composite Risk Index & Risk Tier
    a_risk = 1 if payload.debt_age_days <= 30 else 2 if payload.debt_age_days <= 60 else 3 if payload.debt_age_days <= 120 else 4 if payload.debt_age_days <= 180 else 5
    c_risk = 1 if payload.failed_contacts_90d == 0 else 2 if payload.failed_contacts_90d <= 2 else 3 if payload.failed_contacts_90d <= 4 else 5
    risk_index = round(0.25 * (6 - r) + 0.25 * (6 - f) + 0.20 * (6 - m) + 0.20 * a_risk + 0.10 * c_risk, 2)
    risk_tier = "Low" if (payload.outstanding_debt <= 0 or risk_index < 2.15) else "Medium" if risk_index < 3.55 else "High"

    # 3. Ofgem Debt Category & IFRS 9 Expected Credit Loss (ECL) Provision Matrix
    if payload.outstanding_debt <= 0:
        ofgem_category = "Current (No Overdue Balance)"
        base_ecl = 0.0
    else:
        if payload.active_payment_plan == 1:
            ofgem_category = "Ofgem Managed Debt (Active Repayment Plan)"
        elif payload.debt_age_days <= 90:
            ofgem_category = "Early Arrears (<91 Days Past Due)"
        else:
            ofgem_category = "Ofgem Unmanaged Arrears (91+ Days No Plan)"

        base_ecl = (
            0.035 if payload.debt_age_days <= 30
            else 0.080 if payload.debt_age_days <= 60
            else 0.195 if payload.debt_age_days <= 120
            else 0.390 if payload.debt_age_days <= 180
            else 0.640 if payload.debt_age_days <= 360
            else 0.860
        )
    ecl_rate = round(base_ecl * 0.65 if payload.active_payment_plan == 1 else base_ecl, 4)
    ecl_gbp = round(payload.outstanding_debt * ecl_rate, 2)

    # 4. Behavioural Segment (7 segments)
    if payload.outstanding_debt <= 0:
        segment = "Current / No Debt"
        action = "No recovery action"
        channel = "None"
    elif payload.debt_age_days > 180 and payload.outstanding_debt <= 250:
        segment = "Low-Value Aged Debt - Economic Review"
        action = "Automated reminder / economic write-off review"
        channel = "Automated / Write-off Review"
    elif payload.outstanding_debt > 3000 and payload.debt_age_days > 180 and payload.failed_contacts_90d >= 5:
        segment = "Severe Aged Debt - Escalation Review"
        action = "Specialist review before external agency"
        channel = "External Agency Review"
    elif r >= 4 and f >= 4 and payload.outstanding_debt <= 500 and payload.debt_age_days <= 60:
        segment = "Reliable - Recent Miss"
        action = "Automated SMS / email reminder"
        channel = "SMS / Email"
    elif r >= 4 and f >= 4 and payload.outstanding_debt > 1500:
        segment = "Reliable - Higher Exposure"
        action = "Personalised affordability & billing call"
        channel = "Agent Call"
    elif f <= 2 and payload.debt_age_days > 120 and payload.responded_to_contact == 0:
        segment = "Persistent Delinquency - Unresponsive"
        action = "Escalated internal collections queue"
        channel = "Internal Collections"
    elif f <= 3 and payload.debt_age_days > 120 and payload.responded_to_contact == 1:
        segment = "Persistent Delinquency - Responsive"
        action = "Structured payment plan & monitoring"
        channel = "Payment Plan Team"
    else:
        segment = "Emerging Risk"
        action = "Early outbound intervention call"
        channel = "Agent Call"

    # 5. Deterministic Ofgem & Billing Exception Overrides
    if payload.active_dispute == 1:
        override = "Active Dispute Review"
        final_action = "Hold Escalation - Route to Billing/Metering Catch-Up Dispute Team"
    elif payload.psr_flag == 1 or payload.vulnerability_flag == 1:
        override = "Priority Support Review"
        final_action = "Ofgem PSR / Vulnerability Protection - Specialist Affordability Review"
    elif payload.active_payment_plan == 1:
        override = "Active Payment Plan"
        final_action = "Ofgem Managed Debt - Active Plan Monitoring (Do Not Escalate)"
    else:
        override = "None"
        final_action = action

    return {
        "customer_id": payload.customer_id,
        "account_id": payload.account_id,
        "r_score": r,
        "f_score": f,
        "m_score": m,
        "rfm_code": rfm_code,
        "risk_index": risk_index,
        "risk_tier": risk_tier,
        "ofgem_debt_category": ofgem_category,
        "ifrs9_ecl_provision_rate": ecl_rate,
        "ifrs9_ecl_provision_gbp": ecl_gbp,
        "segment": segment,
        "override_flag": override,
        "recommended_channel": channel,
        "operational_next_best_action": final_action,
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "rfm-scoring-service", "project": "rfm-project-515019"}


@app.post("/score-customer")
def score_customer(payload: CustomerDebtInput):
    return score_customer_record(payload)


@app.get("/ab-experiment-summary")
def ab_experiment_summary():
    return {
        "experiment_id": "EXP_2024_Q2_RFM_VS_NATIVE",
        "portfolio_total_customers_gb": 205000,
        "portfolio_overdue_customers": 27193,
        "portfolio_overdue_receivables_gbp": 32038946.98,
        "control_model": "Native Ageing-Only Model",
        "treatment_model": "RFM Risk Segmentation Model",
        "sample_size_per_arm": 5000,
        "native_recovery_rate_pct": 40.00,
        "rfm_recovery_rate_pct": 43.30,
        "relative_recovery_rate_lift_pct": 8.25,
        "native_avg_recovery_days": 47.1,
        "rfm_avg_recovery_days": 40.1,
        "recovery_time_reduction_days": -7.0,
    }
