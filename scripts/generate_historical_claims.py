import random
import pandas as pd

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.config import settings
from app.database.connection import engine

from scripts.generate_synthetic_data import insert_records
from scripts.generate_insurance_rules import fetch_records

from scripts.medical_catalogue import MEDICAL_CATALOGUE


random.seed(42)

REFERENCE_DATE = date(2026, 12, 7)

NUMBER_OF_CLAIMS = 10000


SCENARIO_COUNTS = {
    "VALID_CLAIM": 7000,
    "NON_COVERED_SERVICE": 800,
    "SUSPICIOUS_BILLING": 700,
    "INVALID_COVERAGE": 500,
    "DUPLICATE_CLAIM": 500,
    "PRIOR_AUTH_REVIEW": 500
}


def prepare_lookups(
    patients,
    providers,
    networks,
    benefits
):

    patient_lookup = {
        patient["patient_id"]: patient
        for patient in patients
    }

    provider_lookup = {}

    for provider in providers:

        provider_type = provider["provider_type"]

        provider_lookup.setdefault(
            provider_type, []
        ).append(provider)

    network_lookup = {

        (
            network["provider_id"],
            network["plan_id"]
        ): network

        for network in networks
    }

    benefit_lookup = {

        (
            benefit["plan_id"],
            benefit["service_category"],
            benefit["network_type"]
        ): benefit

        for benefit in benefits
    }

    return (
        patient_lookup,
        provider_lookup,
        network_lookup,
        benefit_lookup
    )



def generate_service_dates(
    coverage,
    patient,
    duration,
    scenario
):

    start_date = max(
        coverage["coverage_start_date"],
        patient["date_of_birth"]
    )

    end_date = min(
        coverage["coverage_end_date"],
        REFERENCE_DATE
    )

    if scenario == "INVALID_COVERAGE":

        start_date = max(
            coverage["coverage_end_date"]
            + timedelta(days=1),

            patient["date_of_birth"]
        )

        end_date = REFERENCE_DATE

    maximum_start = (
        end_date - timedelta(days=duration)
    )

    if maximum_start < start_date:

        return None

    available_days = (
        maximum_start - start_date
    ).days

    service_start = (
        start_date
        + timedelta(
            days=random.randint(0, available_days)
        )
    )

    service_end = (
        service_start
        + timedelta(days=duration)
    )

    return service_start, service_end




def generate_service_items(
    claim_id,
    claim_type,
    service_start,
    scenario,
    item_counter
):

    catalogue = MEDICAL_CATALOGUE[claim_type]

    service_items = []

    for line_number, service in enumerate(
        catalogue["services"],
        start=1
    ):

        description, procedure_code, minimum, maximum = (
            service
        )

        billed_amount = (
            Decimal(
                random.randint(
                    minimum * 100,
                    maximum * 100
                )
            ) / Decimal("100")
        )

        # Introduce a synthetic billing anomaly

        if (
            scenario == "SUSPICIOUS_BILLING"
            and line_number == 1
        ):

            billed_amount *= Decimal(
                random.choice([3, 4, 5])
            )

        service_items.append({

            "service_item_id": (
                f"SVC-{item_counter:07d}"
            ),

            "claim_id": claim_id,

            "line_number": line_number,

            "service_date": service_start,

            "service_description": description,

            "service_category": claim_type,

            "diagnosis_code": (
                catalogue["diagnosis_code"]
            ),

            "procedure_code": procedure_code,

            "procedure_code_system": (
                "CPT" if procedure_code else None
            ),

            "revenue_code": None,

            "quantity": Decimal("1"),

            "billed_amount": billed_amount,

            "allowed_amount": None,

            "source_document_id": None,

            "source_page": None
        })

        item_counter += 1

    return service_items, item_counter





def select_provider(
    claim_type,
    provider_lookup
):

    catalogue = MEDICAL_CATALOGUE[claim_type]

    eligible_providers = []

    for provider_type in catalogue["provider_types"]:

        eligible_providers.extend(
            provider_lookup.get(provider_type, [])
        )

    if not eligible_providers:

        raise RuntimeError(
            f"No provider found for {claim_type}"
        )

    return random.choice(eligible_providers)



def generate_single_claim(
    claim_number,
    scenario,
    coverages,
    patient_lookup,
    provider_lookup,
    network_lookup,
    benefit_lookup,
    item_counter
):

    # Try to find a compatible combination

    for attempt in range(500):

        coverage = random.choice(coverages)

        patient = patient_lookup[
            coverage["patient_id"]
        ]

        claim_type = random.choice(
            list(MEDICAL_CATALOGUE.keys())
        )

        catalogue = MEDICAL_CATALOGUE[claim_type]

        provider = select_provider(
            claim_type,
            provider_lookup
        )

        network = network_lookup.get(
            (
                provider["provider_id"],
                coverage["plan_id"]
            )
        )

        if network is None:

            continue

        network_type = network["network_type"]

        benefit = benefit_lookup.get(
            (
                coverage["plan_id"],
                claim_type,
                network_type
            )
        )

        if benefit is None:

            continue

        # Apply scenario-specific conditions

        if scenario == "NON_COVERED_SERVICE":

            if benefit["is_covered"]:

                continue

        else:

            if not benefit["is_covered"]:

                continue

        if scenario == "PRIOR_AUTH_REVIEW":

            if not benefit["prior_authorization_required"]:

                continue

        elif scenario == "VALID_CLAIM":

            if benefit["prior_authorization_required"]:

                continue

        duration = random.randint(
            *catalogue["duration"]
        )

        service_dates = generate_service_dates(
            coverage,
            patient,
            duration,
            scenario
        )

        if service_dates is None:

            continue

        service_start, service_end = service_dates

        # Avoid overlapping alternative valid coverage

        if scenario == "INVALID_COVERAGE":

            alternative_coverage = any(

                other["patient_id"] == patient["patient_id"]

                and other["coverage_start_date"] <= service_end

                and other["coverage_end_date"] >= service_start

                for other in coverages
            )

            if alternative_coverage:

                continue

        # Verify provider network dates

        if not (
            network["effective_from"] <= service_start
            and service_end <= network["effective_to"]
        ):

            continue

        break

    else:

        raise RuntimeError(
            f"Unable to generate scenario: {scenario}"
        )

    claim_id = f"CLM-2026-{claim_number:06d}"

    service_items, item_counter = (
        generate_service_items(
            claim_id,
            claim_type,
            service_start,
            scenario,
            item_counter
        )
    )

    claimed_amount = sum(

        (
            item["billed_amount"]
            for item in service_items
        ),

        Decimal("0.00")
    )

    # Generate submission date after treatment

    submission_delay = random.randint(1, 30)

    submission_date = min(

        service_end + timedelta(days=submission_delay),

        REFERENCE_DATE
    )

    submitted_at = datetime(
        submission_date.year,
        submission_date.month,
        submission_date.day,
        12,
        0,
        tzinfo=timezone.utc
    )

    claim = {

        "claim_id": claim_id,

        "coverage_id": coverage["coverage_id"],

        "provider_id": provider["provider_id"],

        "reported_provider_name": (
            provider["provider_name"]
        ),

        "claim_type": claim_type,

        "treatment_description": (
            catalogue["diagnosis"]
        ),

        "service_start_date": service_start,

        "service_end_date": service_end,

        "claimed_amount": claimed_amount,

        "amount_paid_by_patient": claimed_amount,

        "currency": "USD",

        "network_type": network_type,

        "claim_status": "SUBMITTED",

        "submission_idempotency_key": (
            f"SYNTHETIC-{claim_id}"
        ),

        "submitted_at": submitted_at,

        "created_at": submitted_at,

        "updated_at": submitted_at
    }

    return claim, service_items, item_counter





def generate_duplicate_claim(
    original_claim,
    original_items,
    claim_number,
    item_counter
):

    claim_id = f"CLM-2026-{claim_number:06d}"

    duplicate_claim = original_claim.copy()

    duplicate_claim["claim_id"] = claim_id

    duplicate_claim["submission_idempotency_key"] = (
        f"SYNTHETIC-{claim_id}"
    )

    original_submission = original_claim[
        "submitted_at"
    ]

    duplicate_submission = min(

        original_submission
        + timedelta(days=random.randint(1, 5)),

        datetime(
            2026, 12, 7,
            23, 59,
            tzinfo=timezone.utc
        )
    )

    duplicate_claim["submitted_at"] = (
        duplicate_submission
    )

    duplicate_claim["created_at"] = (
        duplicate_submission
    )

    duplicate_claim["updated_at"] = (
        duplicate_submission
    )

    duplicate_items = []

    for original_item in original_items:

        item = original_item.copy()

        item["service_item_id"] = (
            f"SVC-{item_counter:07d}"
        )

        item["claim_id"] = claim_id

        duplicate_items.append(item)

        item_counter += 1

    return (
        duplicate_claim,
        duplicate_items,
        item_counter
    )






def generate_historical_claims():

    print("Generating historical medical claims")
    print("-" * 70)

    with engine.begin() as connection:

        patients = fetch_records(
            connection, "patients"
        )

        providers = fetch_records(
            connection, "providers"
        )

        coverages = fetch_records(
            connection, "member_coverage"
        )

        networks = fetch_records(
            connection, "provider_networks"
        )

        benefits = fetch_records(
            connection, "plan_benefits"
        )

        (
            patient_lookup,
            provider_lookup,
            network_lookup,
            benefit_lookup

        ) = prepare_lookups(
            patients,
            providers,
            networks,
            benefits
        )

        claims = []

        all_service_items = []

        scenario_labels = []

        valid_claims = []

        claim_number = 1

        item_counter = 1

        # Generate non-duplicate claims

        for scenario, count in SCENARIO_COUNTS.items():

            if scenario == "DUPLICATE_CLAIM":

                continue

            print(
                f"Generating {count} "
                f"{scenario} records..."
            )

            for _ in range(count):

                (
                    claim,
                    service_items,
                    item_counter

                ) = generate_single_claim(
                    claim_number,
                    scenario,
                    coverages,
                    patient_lookup,
                    provider_lookup,
                    network_lookup,
                    benefit_lookup,
                    item_counter
                )

                claims.append(claim)

                all_service_items.extend(
                    service_items
                )

                scenario_labels.append({

                    "claim_id": claim["claim_id"],

                    "scenario": scenario,

                    "original_claim_id": None
                })

                if scenario == "VALID_CLAIM":

                    valid_claims.append(
                        (claim, service_items)
                    )

                claim_number += 1

        # Generate duplicate claims

        duplicate_count = SCENARIO_COUNTS[
            "DUPLICATE_CLAIM"
        ]

        print(
            f"Generating {duplicate_count} "
            "DUPLICATE_CLAIM records..."
        )

        selected_claims = random.sample(
            valid_claims,
            duplicate_count
        )

        for original_claim, original_items in selected_claims:

            (
                duplicate_claim,
                duplicate_items,
                item_counter

            ) = generate_duplicate_claim(
                original_claim,
                original_items,
                claim_number,
                item_counter
            )

            claims.append(duplicate_claim)

            all_service_items.extend(
                duplicate_items
            )

            scenario_labels.append({

                "claim_id": duplicate_claim["claim_id"],

                "scenario": "DUPLICATE_CLAIM",

                "original_claim_id": (
                    original_claim["claim_id"]
                )
            })

            claim_number += 1

        # Validate generated count

        if len(claims) != NUMBER_OF_CLAIMS:

            raise RuntimeError(
                "Unexpected number of claims"
            )

        # Insert claim records

        insert_records(
            connection,
            "claims",
            claims
        )

        # Insert claim service items

        insert_records(
            connection,
            "claim_service_items",
            all_service_items
        )

    # Save scenario labels separately

    labels_df = pd.DataFrame(scenario_labels)

    output_path = (
        settings.synthetic_data_dir
        / "historical_claim_labels.csv"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    labels_df.to_csv(
        output_path,
        index=False
    )

    print("-" * 70)

    print(f"Claims generated: {len(claims)}")

    print(
        f"Service items generated: "
        f"{len(all_service_items)}"
    )

    print(f"Scenario labels saved: {output_path}")

    print("-" * 70)

    print(
        labels_df["scenario"]
        .value_counts()
        .to_string()
    )

    print("-" * 70)

    print("Historical claims generated successfully")


if __name__ == "__main__":

    generate_historical_claims()