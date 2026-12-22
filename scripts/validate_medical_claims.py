import pandas as pd

from sqlalchemy import text

from app.config import settings
from app.database.connection import engine


REFERENCE_DATE = "2026-12-07"


VALIDATION_QUERIES = {

    "total_claims": {
        "expected": 10000,
        "query": """
            SELECT COUNT(*)
            FROM claims
        """
    },

    "total_service_items": {
        "expected": 35316,
        "query": """
            SELECT COUNT(*)
            FROM claim_service_items
        """
    },

    "claims_without_service_items": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM claims c
            WHERE NOT EXISTS (
                SELECT 1
                FROM claim_service_items s
                WHERE s.claim_id = c.claim_id
            )
        """
    },

    "claim_amount_mismatches": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM (
                SELECT c.claim_id
                FROM claims c
                JOIN claim_service_items s
                    ON c.claim_id = s.claim_id
                GROUP BY c.claim_id, c.claimed_amount
                HAVING c.claimed_amount
                    <> SUM(s.billed_amount)
            ) AS mismatches
        """
    },

    "invalid_coverage_claims": {
        "expected": 500,
        "query": """
            SELECT COUNT(*)
            FROM claims c
            JOIN member_coverage mc
                ON c.coverage_id = mc.coverage_id
            WHERE
                c.service_start_date
                    < mc.coverage_start_date
                OR
                c.service_end_date
                    > mc.coverage_end_date
        """
    },

    "non_covered_claims": {
        "expected": 800,
        "query": """
            SELECT COUNT(*)
            FROM claims c
            JOIN member_coverage mc
                ON c.coverage_id = mc.coverage_id
            JOIN plan_benefits pb
                ON mc.plan_id = pb.plan_id
                AND c.claim_type = pb.service_category
                AND c.network_type = pb.network_type
            WHERE pb.is_covered = FALSE
        """
    },

    "duplicate_submissions": {
        "expected": 500,
        "query": """
            SELECT COALESCE(
                SUM(duplicate_count - 1), 0
            )
            FROM (
                SELECT COUNT(*) AS duplicate_count
                FROM claims c
                JOIN member_coverage mc
                    ON c.coverage_id = mc.coverage_id
                GROUP BY
                    mc.patient_id,
                    c.provider_id,
                    c.claim_type,
                    c.service_start_date,
                    c.service_end_date,
                    c.claimed_amount
                HAVING COUNT(*) > 1
            ) AS duplicates
        """
    },

    "treatment_before_birth": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM claims c
            JOIN member_coverage mc
                ON c.coverage_id = mc.coverage_id
            JOIN patients p
                ON mc.patient_id = p.patient_id
            WHERE c.service_start_date < p.date_of_birth
        """
    },

    "future_treatment_dates": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM claims
            WHERE service_end_date > :reference_date
        """
    },

    "invalid_provider_networks": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM claims c
            JOIN member_coverage mc
                ON c.coverage_id = mc.coverage_id
            WHERE NOT EXISTS (
                SELECT 1
                FROM provider_networks pn
                WHERE pn.provider_id = c.provider_id
                    AND pn.plan_id = mc.plan_id
                    AND pn.network_type = c.network_type
                    AND pn.effective_from
                        <= c.service_start_date
                    AND pn.effective_to
                        >= c.service_end_date
            )
        """
    },

    "invalid_service_item_dates": {
        "expected": 0,
        "query": """
            SELECT COUNT(*)
            FROM claim_service_items s
            JOIN claims c
                ON s.claim_id = c.claim_id
            WHERE s.service_date IS NULL
                OR s.service_date < c.service_start_date
                OR s.service_date > c.service_end_date
        """
    }
}



def validate_medical_claims():

    results = []

    with engine.connect() as connection:

        for name, config in VALIDATION_QUERIES.items():

            query = text(config["query"])

            actual = connection.execute(
                query,
                {"reference_date": REFERENCE_DATE}
            ).scalar_one()

            expected = config["expected"]

            status = (
                "PASSED"
                if actual == expected
                else "FAILED"
            )

            results.append({

                "validation": name,

                "expected": expected,

                "actual": actual,

                "status": status
            })

    df = pd.DataFrame(results)

    print("Medical Claims Data Validation")
    print("-" * 85)

    print(df.to_string(index=False))

    print("-" * 85)

    print(
        f"Total validations: {len(df)}"
    )

    print(
        f"Passed: {(df['status'] == 'PASSED').sum()}"
    )

    print(
        f"Failed: {(df['status'] == 'FAILED').sum()}"
    )

    return df



def validate_scenario_labels():

    labels_path = (
        settings.synthetic_data_dir
        / "historical_claim_labels.csv"
    )

    labels_df = pd.read_csv(labels_path)

    query = text("""
        SELECT claim_id
        FROM claims
    """)

    with engine.connect() as connection:

        claims_df = pd.read_sql(
            query,
            connection
        )

    database_ids = set(claims_df["claim_id"])

    label_ids = set(labels_df["claim_id"])

    print("\nScenario Labels Validation")
    print("-" * 60)

    print(f"Total labels: {len(labels_df)}")

    print(
        f"Unique claim IDs: "
        f"{labels_df['claim_id'].nunique()}"
    )

    print(
        f"Duplicate labels: "
        f"{labels_df['claim_id'].duplicated().sum()}"
    )

    print(
        f"Missing labels: "
        f"{len(database_ids - label_ids)}"
    )

    print(
        f"Unknown claim IDs: "
        f"{len(label_ids - database_ids)}"
    )

    print("\nScenario Distribution:")

    print(
        labels_df["scenario"]
        .value_counts()
        .to_string()
    )

    return labels_df



if __name__ == "__main__":

    validate_medical_claims()

    validate_scenario_labels()