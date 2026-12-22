import random

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import MetaData, Table, select

from app.config import settings
from app.database.connection import engine

from scripts.generate_synthetic_data import insert_records


random.seed(42)

REFERENCE_DATE = date(2026, 12, 7)

START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 12, 31)

CLAIM_TYPES = [
    "INPATIENT",
    "OUTPATIENT",
    "EMERGENCY",
    "DIAGNOSTIC",
    "PHYSICIAN_VISIT",
    "SURGERY",
    "PHARMACY",
    "PHYSICAL_THERAPY"
]

NETWORK_TYPES = [
    "IN_NETWORK",
    "OUT_OF_NETWORK"
]



def fetch_records(connection, table_name):

    table = Table(
        table_name,
        MetaData(),
        schema=settings.db_schema,
        autoload_with=connection
    )

    query = select(table).order_by(*table.primary_key.columns)

    result = connection.execute(query)

    records = [
        dict(row)
        for row in result.mappings().all()
    ]

    return records




def generate_member_coverage(patients, health_plans):

    coverages = []

    coverage_counter = 1

    plan_ids = [
        plan["plan_id"]
        for plan in health_plans
    ]

    # Assign a common primary plan to each family
    member_plans = {}

    for patient in patients:

        member_id = patient["member_id"]

        if member_id not in member_plans:

            member_plans[member_id] = random.choice(
                plan_ids
            )

    # Select patients with historical coverage

    historical_patients = set(
        random.sample(
            [p["patient_id"] for p in patients],
            150
        )
    )

    for patient in patients:

        patient_id = patient["patient_id"]
        member_id = patient["member_id"]

        current_plan_id = member_plans[member_id]

        coverage_status = random.choices(
            ["ACTIVE", "EXPIRED", "TERMINATED"],
            weights=[90, 7, 3],
            k=1
        )[0]

        coverage_start = START_DATE
        coverage_end = END_DATE

        if patient_id in historical_patients:

            coverage_start = date(2026, 7, 1)

        if coverage_status == "EXPIRED":

            coverage_end = date(2026, 11, 30)

        elif coverage_status == "TERMINATED":

            coverage_end = date(2026, 10, 31)

        coverages.append({

            "coverage_id": f"COV-{coverage_counter:05d}",

            "policy_number": (
                f"POL-{member_id.split('-')[1]}-2026"
            ),

            "patient_id": patient_id,

            "plan_id": current_plan_id,

            "group_number": (
                f"GRP-{current_plan_id.split('-')[1]}"
            ),

            "coverage_start_date": coverage_start,

            "coverage_end_date": coverage_end,

            "coverage_status": coverage_status
        })

        coverage_counter += 1

        # Generate historical coverage

        if patient_id in historical_patients:

            previous_plan_id = random.choice([
                plan_id
                for plan_id in plan_ids
                if plan_id != current_plan_id
            ])

            coverages.append({

                "coverage_id": (
                    f"COV-{coverage_counter:05d}"
                ),

                "policy_number": (
                    f"POL-{patient_id}-HIST"
                ),

                "patient_id": patient_id,

                "plan_id": previous_plan_id,

                "group_number": (
                    f"GRP-{previous_plan_id.split('-')[1]}"
                ),

                "coverage_start_date": START_DATE,

                "coverage_end_date": (
                    coverage_start - timedelta(days=1)
                ),

                "coverage_status": "EXPIRED"
            })

            coverage_counter += 1

    return coverages




def generate_provider_networks(providers, health_plans):

    provider_networks = []

    network_counter = 1

    for provider in providers:

        for plan in health_plans:

            network_type = random.choices(
                NETWORK_TYPES,
                weights=[75, 25],
                k=1
            )[0]

            provider_networks.append({

                "network_id": (
                    f"NET-{network_counter:05d}"
                ),

                "provider_id": provider["provider_id"],

                "plan_id": plan["plan_id"],

                "network_type": network_type,

                "effective_from": START_DATE,

                "effective_to": END_DATE
            })

            network_counter += 1

    return provider_networks



PLAN_CONFIGS = {

    "PLN-001": {

        "IN_NETWORK": {
            "deductible": 1000,
            "coinsurance": 20,
            "out_of_pocket_max": 5000
        },

        "OUT_OF_NETWORK": {
            "deductible": 2000,
            "coinsurance": 30,
            "out_of_pocket_max": None
        },

        "out_of_network_covered": True
    },

    "PLN-002": {

        "IN_NETWORK": {
            "deductible": 1500,
            "coinsurance": 25,
            "out_of_pocket_max": 6500
        },

        "OUT_OF_NETWORK": {
            "deductible": 3000,
            "coinsurance": 40,
            "out_of_pocket_max": None
        },

        "out_of_network_covered": True
    },

    "PLN-003": {

        "IN_NETWORK": {
            "deductible": 500,
            "coinsurance": 10,
            "out_of_pocket_max": 4000
        },

        "OUT_OF_NETWORK": {
            "deductible": 500,
            "coinsurance": 10,
            "out_of_pocket_max": 4000
        },

        "out_of_network_covered": False
    },

    "PLN-004": {

        "IN_NETWORK": {
            "deductible": 750,
            "coinsurance": 15,
            "out_of_pocket_max": 4500
        },

        "OUT_OF_NETWORK": {
            "deductible": 750,
            "coinsurance": 15,
            "out_of_pocket_max": 4500
        },

        "out_of_network_covered": False
    },

    "PLN-005": {

        "IN_NETWORK": {
            "deductible": 1000,
            "coinsurance": 20,
            "out_of_pocket_max": 5500
        },

        "OUT_OF_NETWORK": {
            "deductible": 2500,
            "coinsurance": 35,
            "out_of_pocket_max": None
        },

        "out_of_network_covered": True
    }
}



SERVICE_CONFIGS = {

    "INPATIENT": {
        "copay": 0,
        "prior_authorization": True
    },

    "OUTPATIENT": {
        "copay": 0,
        "prior_authorization": False
    },

    "EMERGENCY": {
        "copay": 150,
        "prior_authorization": False
    },

    "DIAGNOSTIC": {
        "copay": 25,
        "prior_authorization": False
    },

    "PHYSICIAN_VISIT": {
        "copay": 30,
        "prior_authorization": False
    },

    "SURGERY": {
        "copay": 0,
        "prior_authorization": True
    },

    "PHARMACY": {
        "copay": 15,
        "prior_authorization": False
    },

    "PHYSICAL_THERAPY": {
        "copay": 40,
        "prior_authorization": False
    }
}


def generate_plan_benefits(health_plans):

    benefits = []

    benefit_counter = 1

    for plan in health_plans:

        plan_id = plan["plan_id"]

        plan_config = PLAN_CONFIGS[plan_id]

        for claim_type in CLAIM_TYPES:

            service_config = SERVICE_CONFIGS[claim_type]

            for network_type in NETWORK_TYPES:

                financial_config = plan_config[
                    network_type
                ]

                is_covered = True

                if network_type == "OUT_OF_NETWORK":

                    is_covered = plan_config[
                        "out_of_network_covered"
                    ]

                # Emergency coverage exception

                if claim_type == "EMERGENCY":

                    is_covered = True

                    financial_config = plan_config[
                        "IN_NETWORK"
                    ]

                benefit = {

                    "benefit_id": (
                        f"BEN-{benefit_counter:05d}"
                    ),

                    "plan_id": plan_id,

                    "service_category": claim_type,

                    "network_type": network_type,

                    "is_covered": is_covered,

                    "annual_deductible": Decimal(
                        financial_config["deductible"]
                        if is_covered else 0
                    ),

                    "copay": Decimal(
                        service_config["copay"]
                        if is_covered else 0
                    ),

                    "member_coinsurance": Decimal(
                        financial_config["coinsurance"]
                        if is_covered else 0
                    ),

                    "out_of_pocket_max": (
                        Decimal(
                            financial_config[
                                "out_of_pocket_max"
                            ]
                        )
                        if is_covered and
                        financial_config[
                            "out_of_pocket_max"
                        ] is not None
                        else None
                    ),

                    "prior_authorization_required": (
                        is_covered and
                        service_config[
                            "prior_authorization"
                        ]
                    ),

                    "annual_benefit_limit": None
                }

                benefits.append(benefit)

                benefit_counter += 1

    return benefits



def generate_benefit_accumulators(coverages):

    accumulators = []

    accumulator_counter = 1

    latest_coverages = {}

    for coverage in coverages:

        patient_id = coverage["patient_id"]

        existing = latest_coverages.get(
            patient_id
        )

        if (
            existing is None or
            coverage["coverage_start_date"] >
            existing["coverage_start_date"]
        ):

            latest_coverages[patient_id] = coverage

    for coverage in latest_coverages.values():

        for network_type in NETWORK_TYPES:

            accumulators.append({

                "accumulator_id": (
                    f"ACC-{accumulator_counter:05d}"
                ),

                "coverage_id": coverage["coverage_id"],

                "benefit_year": 2026,

                "network_type": network_type,

                "deductible_used": Decimal("0.00"),

                "out_of_pocket_used": Decimal("0.00")
            })

            accumulator_counter += 1

    return accumulators



DOCUMENT_CONFIGS = {

    "INPATIENT": (
        "DISCHARGE_SUMMARY",
        True
    ),

    "OUTPATIENT": (
        "PHYSICIAN_NOTES",
        False
    ),

    "EMERGENCY": (
        "EMERGENCY_REPORT",
        False
    ),

    "DIAGNOSTIC": (
        "DIAGNOSTIC_REPORT",
        False
    ),

    "PHYSICIAN_VISIT": (
        "PHYSICIAN_NOTES",
        False
    ),

    "SURGERY": (
        "OPERATIVE_REPORT",
        True
    ),

    "PHARMACY": (
        "PRESCRIPTION",
        True
    ),

    "PHYSICAL_THERAPY": (
        "THERAPY_REPORT",
        False
    )
}

def generate_document_requirements(health_plans):

    requirements = []

    requirement_counter = 1

    for plan in health_plans:

        for claim_type in CLAIM_TYPES:

            additional_document, is_required = (
                DOCUMENT_CONFIGS[claim_type]
            )

            documents = [

                (
                    "ITEMIZED_MEDICAL_BILL",
                    True
                ),

                (
                    "PAYMENT_RECEIPT",
                    True
                ),

                (
                    additional_document,
                    is_required
                )
            ]

            for document_type, required in documents:

                requirements.append({

                    "requirement_id": (
                        f"REQ-{requirement_counter:05d}"
                    ),

                    "plan_id": plan["plan_id"],

                    "claim_type": claim_type,

                    "document_type": document_type,

                    "is_required": required,

                    "condition_description": (
                        "Mandatory for claim submission"
                        if required
                        else "Supporting document if needed"
                    )
                })

                requirement_counter += 1

    return requirements




def generate_insurance_rules():

    print("Generating insurance business rules")
    print("-" * 60)

    with engine.begin() as connection:

        # Retrieve existing master records

        patients = fetch_records(
            connection,
            "patients"
        )

        health_plans = fetch_records(
            connection,
            "health_plans"
        )

        providers = fetch_records(
            connection,
            "providers"
        )

        print(f"Patients loaded: {len(patients)}")

        print(f"Health plans loaded: {len(health_plans)}")

        print(f"Providers loaded: {len(providers)}")

        print("-" * 60)

        # Validate master data

        if not patients or not health_plans or not providers:

            raise RuntimeError(
                "Master data is missing. "
                "Generate master data first."
            )

        # Generate insurance business records

        coverages = generate_member_coverage(
            patients,
            health_plans
        )

        provider_networks = generate_provider_networks(
            providers,
            health_plans
        )

        plan_benefits = generate_plan_benefits(
            health_plans
        )

        accumulators = generate_benefit_accumulators(
            coverages
        )

        document_requirements = (
            generate_document_requirements(
                health_plans
            )
        )

        # Insert generated records

        insert_records(
            connection,
            "member_coverage",
            coverages
        )

        insert_records(
            connection,
            "provider_networks",
            provider_networks
        )

        insert_records(
            connection,
            "plan_benefits",
            plan_benefits
        )

        insert_records(
            connection,
            "benefit_accumulators",
            accumulators
        )

        insert_records(
            connection,
            "document_requirements",
            document_requirements
        )

    print("-" * 60)

    print("Insurance business rules generated successfully")

if __name__ == "__main__":

    generate_insurance_rules()