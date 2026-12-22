import json
import pandas as pd

from app.config import settings
from app.services.claim_verification_service import (
    ClaimVerificationService
)


def test_claim_verification():
    labels_path = (
        settings.synthetic_data_dir
        / "historical_claim_labels.csv"
    )

    labels_df = pd.read_csv(labels_path)

    service = ClaimVerificationService()

    scenarios = [
        "VALID_CLAIM",
        "INVALID_COVERAGE",
        "NON_COVERED_SERVICE",
        "PRIOR_AUTH_REVIEW",
        "SUSPICIOUS_BILLING",
        "DUPLICATE_CLAIM"
    ]

    results = []

    for scenario in scenarios:
        claim_id = labels_df.loc[
            labels_df["scenario"] == scenario,
            "claim_id"
        ].iloc[0]

        print("\n" + "=" * 80)
        print(f"TEST SCENARIO: {scenario}")
        print(f"CLAIM ID: {claim_id}")
        print("=" * 80)

        result = service.verify(claim_id)

        print(json.dumps(
            result,
            indent=4,
            default=str
        ))

        results.append({
            "claim_id": claim_id,
            "scenario": scenario,
            "verification_status": result["status"],
            "review_reason": result["review_reason"]
        })

    print("\nVerification Summary")
    print("-" * 80)

    print(pd.DataFrame(results).to_string(index=False))


if __name__ == "__main__":
    test_claim_verification()