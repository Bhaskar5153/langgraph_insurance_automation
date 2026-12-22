import random

from datetime import date

from faker import Faker
from sqlalchemy import MetaData, Table, select, func

from app.config import settings
from app.database.connection import engine


fake = Faker("en_US")

SEED = 42

Faker.seed(SEED)
random.seed(SEED)

REFERENCE_DATE = date(2026, 12, 7)

NUMBER_OF_MEMBERS = 500
NUMBER_OF_SPOUSES = 150
NUMBER_OF_CHILDREN = 200



def generate_members():

    members = []

    for i in range(1, NUMBER_OF_MEMBERS + 1):

        member_id = f"MEM-{i:05d}"

        first_name = fake.first_name()
        last_name = fake.last_name()

        member = {

            "member_id": member_id,

            "first_name": first_name,

            "last_name": last_name,

            "date_of_birth": fake.date_between(
                start_date=date(1951, 1, 1),
                end_date=date(2005, 12, 7)
            ),

            "email": f"member{i:05d}@example.com",

            "phone": f"202-555-{100 + i % 100:04d}",

            "address_line": fake.street_address(),

            "city": fake.city(),

            "state": fake.state_abbr(),

            "zip_code": fake.zipcode(),

            "status": random.choices(
                ["ACTIVE", "INACTIVE"],
                weights=[95, 5],
                k=1
            )[0]
        }

        members.append(member)

    return members



def generate_patients(members):

    patients = []

    patient_counter = 1

    # Create SELF patient for every member

    for member in members:

        patients.append({

            "patient_id": f"PAT-{patient_counter:05d}",

            "member_id": member["member_id"],

            "first_name": member["first_name"],

            "last_name": member["last_name"],

            "date_of_birth": member["date_of_birth"],

            "relationship": "SELF"
        })

        patient_counter += 1

    # Select members who will have spouses

    spouse_members = random.sample(
        members,
        NUMBER_OF_SPOUSES
    )

    for member in spouse_members:

        patients.append({

            "patient_id": f"PAT-{patient_counter:05d}",

            "member_id": member["member_id"],

            "first_name": fake.first_name(),

            "last_name": member["last_name"],

            "date_of_birth": fake.date_between(
                start_date=date(1951, 1, 1),
                end_date=date(2005, 12, 7)
            ),

            "relationship": "SPOUSE"
        })

        patient_counter += 1

    # Select eligible adult members for children

    eligible_parents = [
        member
        for member in members
        if member["date_of_birth"] <= date(1996, 12, 7)
    ]

    child_members = random.choices(
        eligible_parents,
        k=NUMBER_OF_CHILDREN
    )

    for member in child_members:

        patients.append({

            "patient_id": f"PAT-{patient_counter:05d}",

            "member_id": member["member_id"],

            "first_name": fake.first_name(),

            "last_name": member["last_name"],

            "date_of_birth": fake.date_between(
                start_date=date(2009, 1, 1),
                end_date=date(2025, 12, 31)
            ),

            "relationship": "CHILD"
        })

        patient_counter += 1

    return patients




def generate_health_plans():

    plan_configs = [

        ("PLN-001", "PPO Gold", "PPO"),

        ("PLN-002", "PPO Silver", "PPO"),

        ("PLN-003", "HMO Standard", "HMO"),

        ("PLN-004", "EPO Premium", "EPO"),

        ("PLN-005", "POS Plus", "POS")
    ]

    health_plans = []

    for plan_id, plan_name, plan_type in plan_configs:

        health_plans.append({

            "plan_id": plan_id,

            "plan_name": plan_name,

            "plan_type": plan_type,

            "plan_version": "2026-V1",

            "effective_from": date(2026, 1, 1),

            "effective_to": date(2026, 12, 31),

            "status": "ACTIVE"
        })

    return health_plans




def generate_providers():

    provider_configs = [

        ("HOSPITAL", "General Medicine", 15),

        ("CLINIC", "Primary Care", 10),

        ("PHYSICIAN", "Internal Medicine", 10),

        ("DIAGNOSTIC_CENTER", "Radiology", 5),

        ("PHARMACY", "Pharmaceutical Services", 5),

        ("REHABILITATION_CENTER", "Physical Therapy", 5)
    ]

    providers = []

    provider_counter = 1

    for provider_type, specialty, count in provider_configs:

        for _ in range(count):

            provider_id = f"PRV-{provider_counter:05d}"

            if provider_type == "PHYSICIAN":

                provider_name = (
                    f"Dr. {fake.first_name()} "
                    f"{fake.last_name()}"
                )

            else:

                provider_name = (
                    f"Synthetic {fake.last_name()} "
                    f"{provider_type.replace('_', ' ').title()}"
                )

            provider = {

                "provider_id": provider_id,

                "npi": None,

                "provider_name": provider_name,

                "provider_type": provider_type,

                "specialty": specialty,

                "address_line": fake.street_address(),

                "city": fake.city(),

                "state": fake.state_abbr(),

                "zip_code": fake.zipcode(),

                "phone": (
                    f"202-555-{100 + provider_counter:04d}"
                ),

                "status": "ACTIVE"
            }

            providers.append(provider)

            provider_counter += 1

    return providers




def insert_records(connection, table_name, records):

    if not records:
        return

    table = Table(
        table_name,
        MetaData(),
        schema=settings.db_schema,
        autoload_with=connection
    )

    existing_count = connection.execute(
        select(func.count()).select_from(table)
    ).scalar_one()

    if existing_count > 0:

        raise RuntimeError(
            f"{table_name} already contains data. "
            "Aborting to prevent duplicate records."
        )

    connection.execute(
        table.insert(),
        records
    )

    print(
        f"{table_name}: "
        f"{len(records)} records inserted"
    )



def generate_synthetic_data():

    print("Generating synthetic healthcare data")
    print("-" * 60)

    members = generate_members()

    patients = generate_patients(members)

    health_plans = generate_health_plans()

    providers = generate_providers()

    print(f"Members generated: {len(members)}")
    print(f"Patients generated: {len(patients)}")
    print(f"Health plans generated: {len(health_plans)}")
    print(f"Providers generated: {len(providers)}")

    print("-" * 60)

    with engine.begin() as connection:

        insert_records(
            connection,
            "members",
            members
        )

        insert_records(
            connection,
            "patients",
            patients
        )

        insert_records(
            connection,
            "health_plans",
            health_plans
        )

        insert_records(
            connection,
            "providers",
            providers
        )

    print("-" * 60)
    print("Synthetic master data generation completed")


if __name__ == "__main__":

    generate_synthetic_data()



    