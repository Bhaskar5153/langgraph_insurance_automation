import pandas as pd

from app.config import settings
from app.services.claim_verification_service import (
    ClaimVerificationService
)


def test_authorization():
    labels_path = (
        settings.synthetic_data_dir
        / "authorization_labels.csv"
    )

    labels_df = pd.read_csv(labels_path)

    service = ClaimVerificationService()

    results = []

    for row in labels_df.itertuples(index=False):
        result = service.verify(row.claim_id)

        authorization = result[
            "verification_results"
        ].get("authorization", {})

        actual_status = authorization.get(
            "authorization_status",
            "NOT_EXECUTED"
        )

        expected_status = row.expected_authorization_status

        results.append({
            "claim_id": row.claim_id,
            "expected": expected_status,
            "actual": actual_status,
            "status": (
                "PASSED"
                if expected_status == actual_status
                else "FAILED"
            )
        })

    df = pd.DataFrame(results)

    print("Prior Authorization Service Validation")
    print("-" * 70)

    print(df.head(10).to_string(index=False))

    print("\nValidation Summary")
    print(df["status"].value_counts().to_string())

    print("\nExpected vs Actual")
    print(pd.crosstab(df["expected"], df["actual"]))

    failed = df[df["status"] == "FAILED"]

    if not failed.empty:
        print("\nFailed Cases")
        print(failed.to_string(index=False))


if __name__ == "__main__":
    test_authorization()