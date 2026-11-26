# End-to-End GCP Execution Runbook (`rfm-project-515019`)

This runbook provides the exact terminal commands and steps to run the entire project on **Google Cloud Platform (`rfm-project-515019`, `europe-west2`)** across **Cloud Storage, BigQuery, Dataproc (PySpark), Artifact Registry, Google Kubernetes Engine (GKE), and Looker Studio**.

---

## Step 0: Authenticate `gcloud` & Enable Required GCP APIs

Open your terminal in Antigravity IDE (or macOS Terminal) and run:

```bash
export PATH="/Users/manojrammopati/Downloads/google-cloud-sdk/bin:/opt/homebrew/bin:$PATH"
cd /Users/manojrammopati/.gemini/antigravity/scratch/gcp-rfm-debt-recovery

# 1. Authenticate your user account for gcloud CLI commands
gcloud auth login

# 2. Set default project, region, and ADC quota project
gcloud config set project rfm-project-515019
gcloud config set compute/region europe-west2
gcloud auth application-default set-quota-project rfm-project-515019

# 3. Enable required Google Cloud APIs (requires active billing on rfm-project-515019)
gcloud services enable \
  storage.googleapis.com \
  bigquery.googleapis.com \
  dataproc.googleapis.com \
  artifactregistry.googleapis.com \
  container.googleapis.com \
  cloudbuild.googleapis.com
```

> [!TIP]
> **One-Command Option**: Once `gcloud auth login` is done, you can run the entire pipeline automatically with:
> ```bash
> ./scripts/deploy_gcp_end_to_end.sh
> ```
> Or run each service step-by-step below to inspect and verify every stage.

---

## Step 1: Cloud Storage (GCS) — Create Data Lake & Upload 205K+ Data

```bash
# 1. Create the regional GCS bucket in europe-west2 (London)
gcloud storage buckets create gs://rfm-project-515019-debt-recovery \
  --location=europe-west2 \
  --uniform-bucket-level-access

# 2. Upload the 205,000-customer portfolio, A/B experiment data, and mart CSVs
gcloud storage cp data/*.csv gs://rfm-project-515019-debt-recovery/raw/

# 3. Upload the PySpark Dataproc pipeline script
gcloud storage cp dataproc/pyspark_rfm_predictive_pipeline.py gs://rfm-project-515019-debt-recovery/jobs/

# 4. Verify uploaded objects
gcloud storage ls -l gs://rfm-project-515019-debt-recovery/raw/
```

---

## Step 2: BigQuery — Create Warehouse, Load Tables & Build Analytical Views

```bash
# 1. Create the BigQuery dataset in europe-west2
bq --location=europe-west2 mk --dataset rfm-project-515019:rfm_debt_analytics

# 2. Create partitioned & clustered tables from DDL
bq query --use_legacy_sql=false < sql/01_schema_ddl.sql

# 3. Load all 7 datasets from GCS into BigQuery
bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.fact_customer_rfm_snapshot \
  gs://rfm-project-515019-debt-recovery/raw/fact_customer_rfm_snapshot.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.fact_ab_experiment_accounts \
  gs://rfm-project-515019-debt-recovery/raw/fact_ab_experiment_accounts.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.mart_monthly_kpis \
  gs://rfm-project-515019-debt-recovery/raw/mart_monthly_kpis.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.mart_team_performance \
  gs://rfm-project-515019-debt-recovery/raw/mart_team_performance.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.mart_treatment_performance \
  gs://rfm-project-515019-debt-recovery/raw/mart_treatment_performance.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.mart_roll_rate_matrix \
  gs://rfm-project-515019-debt-recovery/raw/mart_roll_rate_matrix.csv

bq load --source_format=CSV --skip_leading_rows=1 --replace \
  rfm-project-515019:rfm_debt_analytics.mart_cumulative_recovery \
  gs://rfm-project-515019-debt-recovery/raw/mart_cumulative_recovery.csv

# 4. Create RFM Scoring, A/B Experiment & Looker Studio Reporting Views
bq query --use_legacy_sql=false < sql/02_rfm_feature_engineering.sql
bq query --use_legacy_sql=false < sql/03_ab_experiment_evaluation.sql
bq query --use_legacy_sql=false < sql/04_looker_studio_views.sql

# 5. Verify A/B Experiment metrics (+8.25% Recovery Rate Lift & -7.0 Days Recovery Time)
bq query --use_legacy_sql=false \
  "SELECT * FROM \`rfm-project-515019.rfm_debt_analytics.vw_ab_experiment_summary\`"
```

---

## Step 3: Cloud Dataproc (PySpark) — Run Distributed RFM & ML Propensity Pipeline

You can run the PySpark job either via **Dataproc Serverless** (no cluster management needed) or on a **Standard Dataproc Cluster**:

### Option 3A: Dataproc Serverless Batch (Recommended)
```bash
# Ensure subnet Private Google Access is enabled for Serverless Spark in europe-west2
gcloud compute networks subnets update default \
  --region=europe-west2 \
  --enable-private-ip-google-access

# Submit the PySpark RFM + Gradient-Boosted Trees (GBTClassifier) Propensity job
gcloud dataproc batches submit pyspark \
  gs://rfm-project-515019-debt-recovery/jobs/pyspark_rfm_predictive_pipeline.py \
  --region=europe-west2 \
  --deps-bucket=gs://rfm-project-515019-debt-recovery \
  -- \
  --input-gcs=gs://rfm-project-515019-debt-recovery/raw/fact_customer_rfm_snapshot.csv \
  --bq-table=rfm-project-515019.rfm_debt_analytics.fact_customer_rfm_snapshot_scored \
  --temp-gcs-bucket=rfm-project-515019-debt-recovery \
  --model-gcs-output=gs://rfm-project-515019-debt-recovery/models/rfm_gbt_propensity_v1
```

### Option 3B: Standard Dataproc Cluster
```bash
gcloud dataproc clusters create rfm-spark-cluster \
  --region=europe-west2 \
  --single-node \
  --master-machine-type=n2-standard-4 \
  --image-version=2.2-debian12

gcloud dataproc jobs submit pyspark \
  gs://rfm-project-515019-debt-recovery/jobs/pyspark_rfm_predictive_pipeline.py \
  --cluster=rfm-spark-cluster \
  --region=europe-west2 \
  -- \
  --input-gcs=gs://rfm-project-515019-debt-recovery/raw/fact_customer_rfm_snapshot.csv \
  --bq-table=rfm-project-515019.rfm_debt_analytics.fact_customer_rfm_snapshot_scored \
  --temp-gcs-bucket=rfm-project-515019-debt-recovery \
  --model-gcs-output=gs://rfm-project-515019-debt-recovery/models/rfm_gbt_propensity_v1
```

---

## Step 4: Artifact Registry — Build & Push the RFM Scoring Docker Container

```bash
# 1. Create the Docker repository in Artifact Registry
gcloud artifacts repositories create rfm-scoring-repo \
  --repository-format=docker \
  --location=europe-west2 \
  --description="RFM Debt Risk Scoring Microservice Repository"

# 2. Build and push the FastAPI Docker image using Cloud Build
gcloud builds submit service/ \
  --tag europe-west2-docker.pkg.dev/rfm-project-515019/rfm-scoring-repo/rfm-scoring-service:v1.0.0

# 3. Verify image in Artifact Registry
gcloud artifacts docker images list \
  europe-west2-docker.pkg.dev/rfm-project-515019/rfm-scoring-repo
```

---

## Step 5: Google Kubernetes Engine (GKE) — Deploy Real-Time API & Daily CronJob

```bash
# 1. Install GKE auth plugin if not already installed
gcloud components install gke-gcloud-auth-plugin --quiet

# 2. Create a GKE Autopilot cluster in europe-west2 (~5-8 minutes)
gcloud container clusters create-auto rfm-analytics-gke \
  --region=europe-west2

# 3. Fetch cluster credentials for kubectl
gcloud container clusters get-credentials rfm-analytics-gke \
  --region=europe-west2

# 4. Deploy the FastAPI RFM scoring service & daily 05:00 UTC CronJob
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/cronjob-daily-scoring.yaml

# 5. Check pod status and get the external LoadBalancer IP
kubectl get pods
kubectl get service rfm-scoring-service-lb
```

Once `EXTERNAL-IP` appears on `rfm-scoring-service-lb`, test your live GKE microservice:

```bash
EXTERNAL_IP=$(kubectl get svc rfm-scoring-service-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Test health endpoint
curl "http://${EXTERNAL_IP}/health"

# Test A/B experiment summary endpoint
curl "http://${EXTERNAL_IP}/ab-experiment-summary"

# Score a live customer debt profile
curl -X POST "http://${EXTERNAL_IP}/score-customer" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "C000105",
    "account_id": "A000105",
    "recency_days": 24,
    "payment_consistency": 0.92,
    "outstanding_debt": 320.0,
    "debt_age_days": 38,
    "failed_contacts_90d": 0,
    "responded_to_contact": 1,
    "psr_flag": 0,
    "vulnerability_flag": 0,
    "active_dispute": 0,
    "active_payment_plan": 0
  }'
```

---

## Step 6: Looker Studio — Build the 6-Page Executive Dashboard

1. Go to [Looker Studio](https://lookerstudio.google.com/) → **Create → Report**.
2. Choose the **BigQuery** connector → Project **`rfm-project-515019`** → Dataset **`rfm_debt_analytics`**.
3. Connect the reporting views (`vw_looker_customer_portfolio`, `vw_ab_experiment_summary`, `mart_monthly_kpis`, `mart_team_performance`, `mart_treatment_performance`, `mart_roll_rate_matrix`, `mart_cumulative_recovery`).
4. Follow [LOOKER_STUDIO_BUILD_GUIDE.md](file:///Users/manojrammopati/.gemini/antigravity/scratch/gcp-rfm-debt-recovery/LOOKER_STUDIO_BUILD_GUIDE.md) for the exact dimension, metric, sort-order, and filter setup for Pages 1–6.

---

## Step 7: Cost Protection / Teardown After Testing (Optional)

> [!CAUTION]
> **GKE clusters and standard Dataproc clusters incur hourly compute charges while running.** BigQuery tables/views and Cloud Storage CSVs cost pennies and should stay live to power your **Looker Studio** dashboard, but you can delete the GKE/Dataproc compute clusters once you have taken your screenshots:

```bash
# Delete GKE cluster when done testing live endpoints (BigQuery & Looker Studio will keep working!)
gcloud container clusters delete rfm-analytics-gke --region=europe-west2 --quiet

# If you created a standard Dataproc cluster in Option 3B, delete it when done:
gcloud dataproc clusters delete rfm-spark-cluster --region=europe-west2 --quiet
```
