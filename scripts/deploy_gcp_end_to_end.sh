#!/usr/bin/env bash
# =============================================================================
# End-to-End GCP Provisioning & Deployment Script for RFM Debt Recovery Project
# Project: rfm-project-515019 | Region: europe-west2
# Provisions: Cloud Storage, BigQuery, Dataproc (PySpark), Artifact Registry & GKE
# =============================================================================
set -euo pipefail

export PATH="/Users/manojrammopati/Downloads/google-cloud-sdk/bin:/opt/homebrew/bin:$PATH"
export CLOUDSDK_METRICS_ENVIRONMENT="${CLOUDSDK_METRICS_ENVIRONMENT:+$CLOUDSDK_METRICS_ENVIRONMENT }datacloud.antigravity"

PROJECT_ID="rfm-project-515019"
REGION="europe-west2"
BUCKET_NAME="${PROJECT_ID}-debt-recovery"
BQ_DATASET="rfm_debt_analytics"
AR_REPO="rfm-scoring-repo"
GKE_CLUSTER="rfm-analytics-gke"

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== 1. Setting GCP Project & Enabling Core APIs ==="
gcloud config set project "${PROJECT_ID}"
gcloud config set compute/region "${REGION}"

gcloud services enable \
  storage.googleapis.com \
  bigquery.googleapis.com \
  dataproc.googleapis.com \
  artifactregistry.googleapis.com \
  container.googleapis.com \
  cloudbuild.googleapis.com

echo "=== 2. Creating Cloud Storage Bucket & Uploading 205K Datasets + PySpark Job ==="
gcloud storage buckets create "gs://${BUCKET_NAME}" --location="${REGION}" --uniform-bucket-level-access || true

gcloud storage cp "${PROJECT_ROOT}/data/"*.csv "gs://${BUCKET_NAME}/raw/"
gcloud storage cp "${PROJECT_ROOT}/dataproc/pyspark_rfm_predictive_pipeline.py" "gs://${BUCKET_NAME}/jobs/"

echo "=== 3. Creating BigQuery Dataset, Loading 205K+ Tables & Creating Looker Studio Views ==="
bq --location="${REGION}" mk --dataset --label datacloud:antigravity "${PROJECT_ID}:${BQ_DATASET}" || true

bq query --use_legacy_sql=false --label datacloud:antigravity < "${PROJECT_ROOT}/sql/01_schema_ddl.sql"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.fact_customer_rfm_snapshot" \
  "gs://${BUCKET_NAME}/raw/fact_customer_rfm_snapshot.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.fact_ab_experiment_accounts" \
  "gs://${BUCKET_NAME}/raw/fact_ab_experiment_accounts.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.mart_monthly_kpis" \
  "gs://${BUCKET_NAME}/raw/mart_monthly_kpis.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.mart_team_performance" \
  "gs://${BUCKET_NAME}/raw/mart_team_performance.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.mart_treatment_performance" \
  "gs://${BUCKET_NAME}/raw/mart_treatment_performance.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.mart_roll_rate_matrix" \
  "gs://${BUCKET_NAME}/raw/mart_roll_rate_matrix.csv"

bq load --source_format=CSV --skip_leading_rows=1 --replace --label datacloud:antigravity \
  "${PROJECT_ID}:${BQ_DATASET}.mart_cumulative_recovery" \
  "gs://${BUCKET_NAME}/raw/mart_cumulative_recovery.csv"

bq query --use_legacy_sql=false --label datacloud:antigravity < "${PROJECT_ROOT}/sql/02_rfm_feature_engineering.sql"
bq query --use_legacy_sql=false --label datacloud:antigravity < "${PROJECT_ROOT}/sql/03_ab_experiment_evaluation.sql"
bq query --use_legacy_sql=false --label datacloud:antigravity < "${PROJECT_ROOT}/sql/04_looker_studio_views.sql"

echo "=== 4. Submitting Dataproc Serverless PySpark RFM + ML Propensity Job ==="
gcloud dataproc batches submit pyspark "gs://${BUCKET_NAME}/jobs/pyspark_rfm_predictive_pipeline.py" \
  --region="${REGION}" \
  --deps-bucket="gs://${BUCKET_NAME}" \
  -- \
  --input-gcs="gs://${BUCKET_NAME}/raw/fact_customer_rfm_snapshot.csv" \
  --bq-table="${PROJECT_ID}.${BQ_DATASET}.fact_customer_rfm_snapshot_scored" \
  --temp-gcs-bucket="${BUCKET_NAME}" \
  --model-gcs-output="gs://${BUCKET_NAME}/models/rfm_gbt_propensity_v1" || true

echo "=== 5. Building Container in Artifact Registry & Deploying to GKE ==="
gcloud artifacts repositories create "${AR_REPO}" \
  --repository-format=docker \
  --location="${REGION}" \
  --description="RFM Scoring Microservice Repository" || true

IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/rfm-scoring-service:v1.0.0"
gcloud builds submit "${PROJECT_ROOT}/service" --tag "${IMAGE_URI}"

gcloud container clusters create-auto "${GKE_CLUSTER}" --region="${REGION}" || true
gcloud container clusters get-credentials "${GKE_CLUSTER}" --region="${REGION}"

kubectl apply -f "${PROJECT_ROOT}/k8s/deployment.yaml"
kubectl apply -f "${PROJECT_ROOT}/k8s/cronjob-daily-scoring.yaml"

echo "=== End-to-End GCP Deployment Complete ==="
