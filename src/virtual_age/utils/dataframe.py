"""Conversões auxiliares para pandas sem alterar dados recebidos."""
from typing import Any
import pandas as pd


def to_dataframe(records: Any) -> pd.DataFrame:
    if records is None:
        return pd.DataFrame()
    if isinstance(records, pd.DataFrame):
        return records.copy()
    return pd.DataFrame(records)
