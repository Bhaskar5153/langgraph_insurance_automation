import pandas as pd

from sqlalchemy import inspect, MetaData, Table, select, func

from app.config import settings
from app.database.connection import engine


def validate_tables():

    inspector = inspect(engine)

    tables = inspector.get_table_names(
        schema=settings.db_schema
    )

    results = []

    with engine.connect() as connection:

        for table_name in sorted(tables):

            table = Table(
                table_name,
                MetaData(),
                schema=settings.db_schema,
                autoload_with=connection
            )

            query = select(func.count()).select_from(table)

            row_count = connection.execute(query).scalar_one()

            results.append({
                "table_name": table_name,
                "columns": len(table.columns),
                "row_count": row_count,
                "status": "POPULATED" if row_count > 0 else "EMPTY"
            })

    df = pd.DataFrame(results)

    print(f"Database: {settings.db_name}")
    print(f"Schema: {settings.db_schema}")
    print(f"Total tables: {len(tables)}")

    print("-" * 75)

    print(df.to_string(index=False))

    print("-" * 75)

    print(f"Total records: {df['row_count'].sum()}")
    print(f"Populated tables: {(df['row_count'] > 0).sum()}")
    print(f"Empty tables: {(df['row_count'] == 0).sum()}")

    return df


if __name__ == "__main__":

    validate_tables()