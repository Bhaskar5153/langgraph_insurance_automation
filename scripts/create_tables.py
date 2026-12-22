from app.config import settings
from app.database.connection import engine


def create_tables():

    schema_sql = settings.schema_path.read_text(
        encoding="utf-8"
    )

    with engine.begin() as connection:

        connection.exec_driver_sql(schema_sql)

    print("Medical claims tables created successfully")


if __name__ == "__main__":

    create_tables()