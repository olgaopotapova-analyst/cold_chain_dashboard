from pathlib import Path
import pandas as pd

def load_claims_xlsx(file_path: Path) -> tuple[str, pd.DataFrame]:
    df = pd.read_excel(file_path, sheet_name="Sheet1")
    return "Sheet1", df