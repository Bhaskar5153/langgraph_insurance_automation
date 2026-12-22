import os
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from app.config import settings

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=settings.db_user,
    password=settings.db_password,
    port=settings.db_port,
    host=settings.db_host,
    database=settings.db_name
)

engine = create_engine(url=database_url, pool_pre_ping=True, pool_size=5, pool_timeout=30, max_overflow=10, pool_recycle=1800)


def test_connection():
    with engine.connect() as connection:
        query = text("""
        SELECT
            current_database() AS database_name,
            current_schema() AS schema_name,
            current_user AS username,
            CURRENT_TIMESTAMP AS server_time
        """)

        result = connection.execute(statement=query)
        database_info = result.mappings().one()

        print("Postgresql connection is successful")
        print("-"*50)

        for key, value in database_info.items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    test_connection()