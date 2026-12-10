import sys
import time
from datetime import datetime
from pathlib import Path

# Garante acesso tanto à pasta rotas/ quanto ao pacote src/virtual_age/
ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
for caminho in (ROOT_DIR, SRC_DIR):
    if str(caminho) not in sys.path:
        sys.path.insert(0, str(caminho))

from rotas import vendas, vendedores
from virtual_age.core.database import log_etl_run

PIPELINES = {
    "vendedores": vendedores.run,
    "vendas": vendas.run,
    # Futuras rotas:
    # "estoque": estoque.run,
    # "produtos": produtos.run,
}


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def executar_pipeline(nome: str, funcao) -> None:
    inicio = time.time()
    try:
        linhas = funcao()
        duracao = time.time() - inicio
        log_etl_run(nome, "SUCESSO", rows_written=linhas, duration_sec=duracao)
        log(f"🏁 '{nome}' concluído em {duracao:.1f}s ({linhas} linhas).")
    except Exception as e:
        duracao = time.time() - inicio
        log_etl_run(nome, "ERRO", duration_sec=duracao, error_message=str(e))
        log(f"❌ Erro em '{nome}': {e}")


def main() -> None:
    alvos = [arg.lower() for arg in sys.argv[1:]]

    if not alvos:
        for nome, func in PIPELINES.items():
            executar_pipeline(nome, func)
        return

    for alvo in alvos:
        if alvo not in PIPELINES:
            log(f"⚠️ Pipeline '{alvo}' não encontrado. Opções: {', '.join(PIPELINES.keys())}")
            sys.exit(1)
        executar_pipeline(alvo, PIPELINES[alvo])


if __name__ == "__main__":
    main()