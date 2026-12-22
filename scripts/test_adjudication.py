import argparse
import json
import pandas as pd

from app.config import settings
from app.services.adjudication_service import AdjudicationService


def test_adjudication(claim_id=None):
    service = AdjudicationService()

    if claim_id is None:
        labels_path = (
            settings.synthetic_data_dir
            / "historical_claim_labels.csv"
        )

        labels_df = pd.read_csv(labels_path)

        claim_id = labels_df.loc[
            labels_df["scenario"] == "VALID_CLAIM",
            "claim_id"
        ].iloc[0]

    result = service.preview(claim_id)

    print("Medical Claim Financial Adjudication")
    print("=" * 80)

    print(f"Claim ID: {claim_id}")
    print(f"Status: {result['status']}")

    if result["status"] != "CALCULATION_COMPLETED":
        print(json.dumps(result, indent=4, default=str))
        return

    pricing = result["pricing"]
    financials = result["financials"]

    print("\nMedical Service Pricing")
    print("-" * 80)

    pricing_df = pd.DataFrame(pricing["service_items"])

    columns = [
        "service_description",
        "quantity",
        "billed_amount",
        "allowed_unit_price",
        "allowed_amount",
        "non_allowed_amount"
    ]

    print(pricing_df[columns].to_string(index=False))

    print("\nFinancial Adjudication Summary")
    print("-" * 80)

    for key, value in financials.items():
        print(f"{key:35}: {value}")

    print("-" * 80)
    print(f"Accumulator ID: {result['accumulator_id']}")
    print(f"Benefit year: {result['benefit_year']}")

    print("\nPreview completed.")
    print("No database financial records were modified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--claim-id",
        default=None
    )

    args = parser.parse_args()

    test_adjudication(args.claim_id)