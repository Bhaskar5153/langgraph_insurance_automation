import argparse

from app.config import settings
from app.database.connection import engine


def apply_migration(file_name):

    migration_dir = (
        settings.base_dir
        / "app"
        / "database"
        / "migrations"
    ).resolve()

    migration_path = (
        migration_dir / file_name
    ).resolve()

    if migration_path.parent != migration_dir:

        raise ValueError(
            "Invalid migration file path"
        )

    if not migration_path.is_file():

        raise FileNotFoundError(
            f"Migration not found: {migration_path}"
        )

    sql = migration_path.read_text(
        encoding="utf-8"
    )

    print(f"Applying migration: {file_name}")

    with engine.begin() as connection:

        connection.exec_driver_sql(sql)

    print("Migration executed successfully")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "file_name",
        help="SQL migration file name"
    )

    args = parser.parse_args()

    apply_migration(args.file_name)