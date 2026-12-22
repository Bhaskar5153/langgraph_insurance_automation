import random
import pandas as pd

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import MetaData, Table

from app.config import settings
from app.database.connection import engine
from scripts.generate_synthetic_data import insert_records
from scripts.generate_insurance_rules import fetch_records
from scripts.medical_catalogue import MEDICAL_CATALOGUE

random.seed(42)

NETWORK_TYPES = ["IN_NETWORK", "OUT_OF_NETWORK"]
BENEFIT_YEAR = 2026

PRICE_FACTORS = {
    "PLN-001": Decimal("0.85"),
    "PLN-002": Decimal("0.80"),
    "PLN-003": Decimal("0.75"),
    "PLN-004": Decimal("0.78"),
    "PLN-005": Decimal("0.82")
}

NETWORK_FACTORS = {
    "IN_NETWORK": Decimal("1.00"),
    "OUT_OF_NETWORK": Decimal("0.90")
}


def money(value):
    return Decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )




def generate_allowed_price_schedules(health_plans):
    records = []
    counter = 1

    for plan in health_plans:
        plan_id = plan["plan_id"]
        plan_factor = PRICE_FACTORS[plan_id]

        for claim_type, catalogue in MEDICAL_CATALOGUE.items():
            for service in catalogue["services"]:
                description, procedure_code, minimum, maximum = service

                reference_price = (
                    Decimal(minimum) + Decimal(maximum)
                ) / Decimal("2")

                for network_type in NETWORK_TYPES:
                    network_factor = NETWORK_FACTORS[network_type]

                    allowed_unit_price = money(
                        reference_price
                        * plan_factor
                        * network_factor
                    )

                    records.append({
                        "price_id": f"PRC-{counter:06d}",
                        "plan_id": plan_id,
                        "service_category": claim_type,
                        "service_description": description,
                        "procedure_code": procedure_code,
                        "network_type": network_type,
                        "allowed_unit_price": allowed_unit_price,
                        "effective_from": plan["effective_from"],
                        "effective_to": plan["effective_to"]
                    })

                    counter += 1

    return records



def generate_missing_accumulators(coverages, existing_accumulators):
    existing_keys = {
        (
            row["coverage_id"],
            row["benefit_year"],
            row["network_type"]
        )
        for row in existing_accumulators
    }

    records = []

    for coverage in coverages:
        coverage_id = coverage["coverage_id"]

        for network_type in NETWORK_TYPES:
            key = (
                coverage_id,
                BENEFIT_YEAR,
                network_type
            )

            if key in existing_keys:
                continue

            network_code = (
                "IN" if network_type == "IN_NETWORK" else "OUT"
            )

            records.append({
                "accumulator_id": (
                    f"ACC-H-{coverage_id}-{network_code}"
                ),
                "coverage_id": coverage_id,
                "benefit_year": BENEFIT_YEAR,
                "network_type": network_type,
                "deductible_used": Decimal("0.00"),
                "out_of_pocket_used": Decimal("0.00")
            })

    return records




def load_scenario_labels():
    labels_path = (
        settings.synthetic_data_dir
        / "historical_claim_labels.csv"
    )

    labels_df = pd.read_csv(labels_path)

    return labels_df



def generate_prior_authorizations(claims, labels_df):
    claim_lookup = {
        claim["claim_id"]: claim
        for claim in claims
    }

    target_ids = labels_df.loc[
        labels_df["scenario"] == "PRIOR_AUTH_REVIEW",
        "claim_id"
    ].tolist()

    target_claims = [
        claim_lookup[claim_id]
        for claim_id in target_ids
    ]

    if len(target_claims) != 500:
        raise RuntimeError(
            "Expected exactly 500 prior authorization scenarios."
        )

    # Group claims using the authorization matching criteria.
    groups = defaultdict(list)

    for claim in target_claims:
        key = (
            claim["coverage_id"],
            claim["provider_id"],
            claim["claim_type"]
        )
        groups[key].append(claim)

    # Avoid generating authorizations that unintentionally
    # match another target claim.
    isolated_claims = []

    for group in groups.values():
        for claim in group:
            overlapping = any(
                other["claim_id"] != claim["claim_id"]
                and other["service_start_date"] <= claim["service_end_date"]
                and other["service_end_date"] >= claim["service_start_date"]
                for other in group
            )

            if not overlapping:
                isolated_claims.append(claim)

    if len(isolated_claims) < 400:
        raise RuntimeError(
            "Not enough independent claims for authorization fixtures."
        )

    random.shuffle(isolated_claims)

    selected_claims = isolated_claims[:400]

    records = []
    authorization_labels = []

    for counter, claim in enumerate(selected_claims, start=1):
        status = "APPROVED" if counter <= 300 else "DENIED"

        catalogue = MEDICAL_CATALOGUE[claim["claim_type"]]

        request_date = (
            claim["service_start_date"] - timedelta(days=10)
        )

        decision_date = (
            claim["service_start_date"] - timedelta(days=5)
        )

        requested_at = datetime.combine(
            request_date,
            datetime.min.time(),
            tzinfo=timezone.utc
        )

        decided_at = datetime.combine(
            decision_date,
            datetime.min.time(),
            tzinfo=timezone.utc
        )

        authorization_id = f"AUTH-{counter:06d}"

        records.append({
            "authorization_id": authorization_id,
            "coverage_id": claim["coverage_id"],
            "provider_id": claim["provider_id"],
            "service_category": claim["claim_type"],
            "diagnosis_code": catalogue["diagnosis_code"],
            "procedure_code": None,
            "authorization_status": status,
            "authorized_from": claim["service_start_date"],
            "authorized_to": claim["service_end_date"],
            "authorized_amount": None,
            "requested_at": requested_at,
            "decided_at": decided_at,
            "decision_reason": (
                "Synthetic authorization criteria satisfied"
                if status == "APPROVED"
                else "Synthetic authorization criteria not satisfied"
            )
        })

        authorization_labels.append({
            "claim_id": claim["claim_id"],
            "authorization_id": authorization_id,
            "expected_authorization_status": status
        })

    selected_ids = {
        claim["claim_id"]
        for claim in selected_claims
    }

    for claim in target_claims:
        if claim["claim_id"] not in selected_ids:
            authorization_labels.append({
                "claim_id": claim["claim_id"],
                "authorization_id": None,
                "expected_authorization_status": "MISSING"
            })

    return records, authorization_labels



def generate_claim_status_history(claims):
    records = []

    for claim in claims:
        if claim["claim_status"] != "SUBMITTED":
            raise RuntimeError(
                f"Unexpected claim status: {claim['claim_id']}"
            )

        records.append({
            "claim_id": claim["claim_id"],
            "previous_status": None,
            "new_status": "SUBMITTED",
            "changed_by": "SYNTHETIC_DATA_GENERATOR",
            "actor_type": "SYSTEM",
            "workflow_node": "claim_intake",
            "reason": "Synthetic medical claim application registered",
            "event_id": f"SUBMIT-{claim['claim_id']}",
            "changed_at": claim["submitted_at"]
        })

    return records



def generate_adjudication_data():
    print("Generating financial adjudication reference data")
    print("-" * 70)

    labels_df = load_scenario_labels()

    with engine.begin() as connection:
        # Retrieve existing database records
        health_plans = fetch_records(connection, "health_plans")
        coverages = fetch_records(connection, "member_coverage")
        claims = fetch_records(connection, "claims")
        existing_accumulators = fetch_records(
            connection, "benefit_accumulators"
        )

        print(f"Health plans loaded: {len(health_plans)}")
        print(f"Coverage records loaded: {len(coverages)}")
        print(f"Claims loaded: {len(claims)}")
        print(f"Existing accumulators: {len(existing_accumulators)}")
        print("-" * 70)

        # Generate reference data
        prices = generate_allowed_price_schedules(health_plans)

        missing_accumulators = generate_missing_accumulators(
            coverages,
            existing_accumulators
        )

        authorizations, authorization_labels = (
            generate_prior_authorizations(claims, labels_df)
        )

        status_history = generate_claim_status_history(claims)

        # Verify expected record counts
        assert len(prices) == 320
        assert len(missing_accumulators) == 300
        assert len(authorizations) == 400
        assert len(status_history) == 10000

        # Insert allowed price schedules
        insert_records(
            connection,
            "allowed_price_schedules",
            prices
        )

        # Append missing accumulator records
        accumulator_table = Table(
            "benefit_accumulators",
            MetaData(),
            schema=settings.db_schema,
            autoload_with=connection
        )

        if missing_accumulators:
            connection.execute(
                accumulator_table.insert(),
                missing_accumulators
            )

        print(
            f"benefit_accumulators: "
            f"{len(missing_accumulators)} additional records inserted"
        )

        # Insert authorization records
        insert_records(
            connection,
            "prior_authorizations",
            authorizations
        )

        # Insert initial claim status history
        insert_records(
            connection,
            "claim_status_history",
            status_history
        )

    # Save evaluation labels separately
    authorization_df = pd.DataFrame(authorization_labels)

    output_path = (
        settings.synthetic_data_dir
        / "authorization_labels.csv"
    )

    authorization_df.to_csv(output_path, index=False)

    print("-" * 70)
    print(f"Allowed price schedules: {len(prices)}")
    print(f"Additional accumulators: {len(missing_accumulators)}")
    print(f"Prior authorizations: {len(authorizations)}")
    print(f"Claim history records: {len(status_history)}")

    print("\nAuthorization Scenario Distribution:")

    print(
        authorization_df["expected_authorization_status"]
        .value_counts()
        .to_string()
    )

    print(f"\nAuthorization labels saved: {output_path}")
    print("-" * 70)
    print("Adjudication reference data generated successfully")


if __name__ == "__main__":
    generate_adjudication_data()