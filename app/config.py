import os

from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:

    # Application Configuration
    app_name: str = os.getenv("APP_NAME", "Medical Claims Automation")

    app_env: str = os.getenv("APP_ENV", "development")
    app_host: str = os.getenv("APP_HOST", "127.0.0.1")
    app_port: int = int(os.getenv("APP_PORT", "8085"))

    # PostgreSQL Configuration
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_NAME", "medical_claims_db")
    db_user: str = os.getenv("DB_USER", "postgres")

    db_password: str = field(
        default_factory=lambda: os.environ["DB_PASSWORD"],
        repr=False
    )

    db_schema: str = os.getenv("DB_SCHEMA", "public")

    # Google Cloud Configuration
    gcp_project_id: str = os.getenv("GCP_PROJECT_ID", "")
    gcp_location: str = os.getenv("GCP_LOCATION", "global")

    # LangGraph Configuration
    langgraph_recursion_limit: int = int(os.getenv("LANGGRAPH_RECURSION_LIMIT", "50"))

    # Directory Configuration
    base_dir: Path = BASE_DIR

    data_dir: Path = BASE_DIR / "data"

    synthetic_data_dir: Path = (BASE_DIR / "data" / "synthetic")

    medical_documents_dir: Path = (BASE_DIR / "data" / "medical_documents")

    policy_documents_dir: Path = (BASE_DIR / "data" / "policy_documents")

    eob_documents_dir: Path = (BASE_DIR / "data" / "eob_documents")

    schema_path: Path = (BASE_DIR / "app" / "database" / "schema.sql")


settings = Settings()


if __name__ == "__main__":
    print(settings)