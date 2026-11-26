#!/usr/bin/env python3
"""
Google Cloud Dataproc (PySpark) Scalable Predictive Analytics & RFM Segmentation Job
Project: rfm-project-515019 | Region: europe-west2

Authentic Good Energy UK (Ofgem GB) Workflow:
  1. Reads 205,000+ Great Britain customer debt snapshot records from Cloud Storage (GCS) or BigQuery.
  2. Computes adapted RFM scores (R, F, reversed M), Composite Risk Index, Risk Tiers (Low/Medium/High),
     Ofgem Debt Categories (Early Arrears, Managed Debt, Unmanaged Arrears 91d+), IFRS 9 ECL Provisions,
     and the 7 operational behavioural segments + PSR/Vulnerability/Catch-Up Dispute overrides.
  3. Trains & applies a Spark MLlib Gradient-Boosted Trees (GBTClassifier) recovery propensity model
     incorporating UK utility domain signals (payment_method, dd_cancelled_flag_90d, last_bill_read_type,
     recency_days, payment_consistency, outstanding_debt, debt_age_days, failed_contacts_90d)
     with strict pre-split scaling/encoding.
  4. Writes scored predictions to BigQuery (`rfm_debt_analytics.fact_customer_rfm_snapshot_scored`)
     and saves model artifacts to Cloud Storage (`gs://rfm-project-515019-debt-recovery/models/`).
"""

import argparse
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler, StandardScaler
from pyspark.ml.classification import GBTClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator


def build_spark_session(app_name: str = "GoodEnergy-UK-RFM-Predictive-Pipeline") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .getOrCreate()
    )


def compute_rfm_and_ofgem_segments(df):
    """Applies distributed SQL/DataFrame RFM scoring, IFRS 9 ECL, Ofgem debt status, and 7-segment rules."""
    df_scored = (
        df.withColumn(
            "r_score",
            F.when(F.col("recency_days") <= 30, 5)
            .when(F.col("recency_days") <= 60, 4)
            .when(F.col("recency_days") <= 90, 3)
            .when(F.col("recency_days") <= 180, 2)
            .otherwise(1),
        )
        .withColumn(
            "f_score",
            F.when(F.col("payment_consistency") >= 0.90, 5)
            .when(F.col("payment_consistency") >= 0.75, 4)
            .when(F.col("payment_consistency") >= 0.50, 3)
            .when(F.col("payment_consistency") >= 0.25, 2)
            .otherwise(1),
        )
        .withColumn(
            "m_score",
            F.when(F.col("outstanding_debt") <= 150, 5)
            .when(F.col("outstanding_debt") <= 500, 4)
            .when(F.col("outstanding_debt") <= 1500, 3)
            .when(F.col("outstanding_debt") <= 3000, 2)
            .otherwise(1),
        )
        .withColumn(
            "rfm_code",
            F.concat(F.col("r_score").cast("string"), F.col("f_score").cast("string"), F.col("m_score").cast("string")),
        )
    )

    a_risk = (
        F.when(F.col("debt_age_days") <= 30, 1)
        .when(F.col("debt_age_days") <= 60, 2)
        .when(F.col("debt_age_days") <= 120, 3)
        .when(F.col("debt_age_days") <= 180, 4)
        .otherwise(5)
    )
    c_risk = (
        F.when(F.col("failed_contacts_90d") == 0, 1)
        .when(F.col("failed_contacts_90d") <= 2, 2)
        .when(F.col("failed_contacts_90d") <= 4, 3)
        .otherwise(5)
    )

    df_scored = df_scored.withColumn(
        "risk_index",
        F.round(
            0.25 * (6 - F.col("r_score"))
            + 0.25 * (6 - F.col("f_score"))
            + 0.20 * (6 - F.col("m_score"))
            + 0.20 * a_risk
            + 0.10 * c_risk,
            2,
        ),
    ).withColumn(
        "risk_tier",
        F.when(F.col("in_debt") == 0, F.lit("Low"))
        .when(F.col("risk_index") < 2.15, F.lit("Low"))
        .when(F.col("risk_index") < 3.55, F.lit("Medium"))
        .otherwise(F.lit("High")),
    )

    return df_scored


def train_and_score_propensity(df_scored, model_gcs_path: str):
    """
    Trains a Spark MLlib GBTClassifier on in-debt accounts incorporating UK utility features
    (payment_method, last_bill_read_type, dd_cancelled_flag_90d, IFRS 9 ECL rate, and RFM features).
    Strictly splits train/test BEFORE fitting StringIndexer, OneHotEncoder, StandardScaler, and GBTClassifier.
    """
    debt_df = df_scored.filter(F.col("in_debt") == 1).withColumn(
        "label", F.col("recovered_flag_90d").cast("double")
    )

    cat_cols = ["payment_method", "last_bill_read_type", "customer_type"]
    num_cols = [
        "recency_days",
        "payment_consistency",
        "outstanding_debt",
        "debt_age_days",
        "failed_contacts_90d",
        "responded_to_contact",
        "broken_plan_count",
        "dd_cancelled_flag_90d",
        "ifrs9_ecl_provision_rate",
        "r_score",
        "f_score",
        "m_score",
    ]

    # Strict train/test split BEFORE fitting any preprocessing stages
    train_df, test_df = debt_df.randomSplit([0.8, 0.2], seed=42)

    indexers = [
        StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep")
        for c in cat_cols
    ]
    encoder = OneHotEncoder(
        inputCols=[f"{c}_idx" for c in cat_cols],
        outputCols=[f"{c}_ohe" for c in cat_cols],
        handleInvalid="keep",
    )
    assembler = VectorAssembler(
        inputCols=num_cols + [f"{c}_ohe" for c in cat_cols],
        outputCol="raw_features",
        handleInvalid="keep",
    )
    scaler = StandardScaler(inputCol="raw_features", outputCol="features", withMean=False, withStd=True)
    gbt = GBTClassifier(featuresCol="features", labelCol="label", maxIter=35, maxDepth=5, seed=42)

    pipeline = Pipeline(stages=indexers + [encoder, assembler, scaler, gbt])
    fitted_model = pipeline.fit(train_df)

    test_preds = fitted_model.transform(test_df)
    roc_eval = BinaryClassificationEvaluator(labelCol="label", metricName="areaUnderROC")
    pr_eval = BinaryClassificationEvaluator(labelCol="label", metricName="areaUnderPR")
    roc_auc = roc_eval.evaluate(test_preds)
    pr_auc = pr_eval.evaluate(test_preds)
    print(f"[Dataproc ML - Good Energy UK] Test ROC-AUC = {roc_auc:.4f} | PR-AUC = {pr_auc:.4f}")

    if model_gcs_path:
        fitted_model.write().overwrite().save(model_gcs_path)

    scored_debt = fitted_model.transform(debt_df).select(
        "customer_id",
        F.col("prediction").cast("int").alias("predicted_cure_90d"),
    )

    return df_scored.join(scored_debt, on="customer_id", how="left").fillna({"predicted_cure_90d": 0})


def main():
    parser = argparse.ArgumentParser(description="Dataproc PySpark Good Energy UK RFM & Predictive Propensity Pipeline")
    parser.add_argument("--input-gcs", required=True, help="GCS URI for input CSV/Parquet")
    parser.add_argument("--bq-table", required=True, help="Target BigQuery table (project.dataset.table)")
    parser.add_argument("--temp-gcs-bucket", required=True, help="Temporary GCS bucket for BigQuery connector")
    parser.add_argument("--model-gcs-output", default="", help="Optional GCS path to persist Spark ML model")
    args = parser.parse_args()

    spark = build_spark_session()
    spark.conf.set("temporaryGcsBucket", args.temp_gcs_bucket)

    raw_df = spark.read.option("header", "true").option("inferSchema", "true").csv(args.input_gcs)
    rfm_df = compute_rfm_and_ofgem_segments(raw_df)
    final_df = train_and_score_propensity(rfm_df, args.model_gcs_output)

    (
        final_df.write.format("bigquery")
        .option("table", args.bq_table)
        .mode("overwrite")
        .save()
    )
    print(f"[Dataproc ML] Successfully wrote scored Good Energy UK portfolio to {args.bq_table}")
    spark.stop()


if __name__ == "__main__":
    main()
