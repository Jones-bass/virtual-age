import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd
import requests
from dotenv import find_dotenv, load_dotenv

# Garante que o pacote src/virtual_age seja encontrado mesmo sem 'pip install -e .'
ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from virtual_age.core.database import get_connection
from virtual_age.utils.postgres import save_dataframe

load_dotenv(find_dotenv())

TOKEN = os.getenv("TOKEN")
URL = "https://apitotvsmoda.bhan.com.br/api/totvsmoda/sale-panel/v2/sellers-list/search"
TABELA = "vendedores"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def buscar_sellers(filiais: List[int]) -> pd.DataFrame:
    todos_registros = []
    pagina = 1

    while True:
        payload = {
            "branchs": filiais,
            "page": pagina,
            "pageSize": 500,
        }
        resp = requests.post(URL, headers=HEADERS, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        linhas = data.get("dataRow") or []
        if not linhas:
            break

        todos_registros.extend(linhas)

        if not data.get("hasNext", False):
            break
        pagina += 1

    return pd.DataFrame(todos_registros)


def run() -> int:
    log("🚀 Iniciando carga de Vendedores...")
    df_sellers = buscar_sellers(filiais=[3])  # Ajuste a lista de filiais se necessário

    conn = get_connection()
    try:
        total = save_dataframe(
            conn=conn,
            df_raw=df_sellers,
            table_name=TABELA,
            mode="truncate",
        )
        conn.commit()
        log(f"✅ {total} vendedores gravados na tabela '{TABELA}'.")
        return total
    except Exception:
        conn.rollback()
        log("❌ Falha ao gravar vendedores — rollback executado.")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run()