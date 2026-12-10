# Virtual Age

Biblioteca Python para organizar e reutilizar consultas à API do Virtual Age.

## Objetivo desta versão

Esta versão adiciona a base arquitetural sem modificar os 96 scripts Python originais nem seus caminhos. As consultas existentes continuam como código legado e não foram convertidas automaticamente.

O cliente em `src/virtual_age/core` é a infraestrutura para consultas novas e futuras migrações testadas. Cada conversão deverá preservar endpoint, método, payload, parâmetros, estrutura JSON, DataFrames e arquivos exportados.

## Instalação

```bash
python -m venv .venv
```

Instale as dependências e a biblioteca:

```bash
pip install -r requirements.txt
```

```bash Rodar
python Vendas+Tri/Vendas/Geral/api.py

python sync.py vendedores
```

## Configuração
Copie `.env.example` para `.env` e preencha seu token:

```dotenv
TOKEN=seu_token_aqui
VIRTUAL_AGE_TIMEOUT=60
VIRTUAL_AGE_BASE_URL=https://apitotvsmoda.bhan.com.br/api/totvsmoda
```

## Estrutura

- `src/virtual_age/core`: configuração, cliente HTTP, exceções, paginação genérica e logging.
- `src/virtual_age/utils`: DataFrames e exportação.
- `tests`: testes unitários da infraestrutura nova.
- `examples`: exemplos de uso.
- `docs`: arquitetura, inventário e plano de migração.
- Pastas originais na raiz: scripts preservados sem alteração nesta etapa.

## Segurança

- Nunca registre token ou cabeçalhos de autenticação.
- Não coloque credenciais em exemplos, testes ou documentação.
- Revise JSON/Excel gerados antes de publicar; podem conter dados empresariais.

