from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
RAW_DIR = STORAGE_DIR / "raw"
RAW_SALES_DIR = RAW_DIR / "sales"
DB_DIR = STORAGE_DIR / "db"
DB_PATH = DB_DIR / "analytics.duckdb"