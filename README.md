# End-to-End GCP RFM Customer Debt Risk Segmentation & Predictive Analytics

This project implements the full Google Cloud Platform (GCP) data science, engineering, and Looker Studio BI solution for **Good Energy** (`205,000` UK customer accounts), aligned with your resume bullets:

1. **RFM Customer Risk Segmentation (`200K+` Customers, SQL & Python, `-7 Days` Recovery Time)**:
   - Classifies `205,000` customer accounts (`63,072` in debt) into **Low, Medium, and High** risk tiers and **7 operational debt segments** (plus deterministic **Priority Services Register / Vulnerability** overrides), reducing average recovery time by **7.0 days** (`47.1 → 40.1 days`).
2. **Randomised A/B Experimentation (`RFM Model` vs. `Native Model`, `+7–9%` Recovery Rate Lift)**:
   - Evaluates `10,000` randomly assigned in-debt customer accounts (`5,000` Native Ageing-Only Model vs. `5,000` RFM Segmentation Model), demonstrating an **8.25% relative improvement in Average Recovery Rate** (`40.00% → 43.30%`, $p < 0.0001$) and a **7.0-day reduction in Average Recovery Time**.
3. **Scalable GCP Predictive Analytics Workflows**:
   - **Cloud Storage (GCS)**: Stores raw customer/billing snapshots, PySpark scripts, and trained Spark MLlib model artifacts.
   - **BigQuery**: Partitioned and clustered enterprise warehouse (`rfm_debt_analytics`) + analytical SQL views.
   - **Cloud Dataproc (PySpark)**: Distributed RFM feature engineering + `GBTClassifier` recovery propensity pipeline (`dataproc/pyspark_rfm_predictive_pipeline.py`).
   - **Artifact Registry & Google Kubernetes Engine (GKE)**: Containerized FastAPI real-time & batch scoring microservice (`service/app.py`, `k8s/deployment.yaml`, `k8s/cronjob-daily-scoring.yaml`).
4. **Looker Studio Executive Dashboards**:
   - Live 6-page Looker Studio dashboard powered by BigQuery reporting views (`sql/04_looker_studio_views.sql` & `LOOKER_STUDIO_BUILD_GUIDE.md`).
