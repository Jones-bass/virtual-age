"""Exportação de DataFrames para Excel."""
from pathlib import Path
from typing import Mapping
import pandas as pd


def export_excel(
    sheets: Mapping[str, pd.DataFrame], destination: str | Path, *, engine: str = "xlsxwriter"
) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine=engine) as writer:
        for sheet_name, dataframe in sheets.items():
            dataframe.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    return path
