# Ambiente de desenvolvimento

## Pré-requisitos

- Windows x64 (Windows 10 versão 1809 ou posterior, ou Windows 11).
- CPython 3.13.x x64, selecionado pelo arquivo `.python-version`.
- uv 0.13.x.
- Para integrações locais: JDK 25 x64 e as releases oficiais descritas em `motores-locais.md`.

## Preparação e comandos

Na raiz do projeto, execute `uv sync --frozen` depois que `uv.lock` estiver gerado e revisado. Inicie a aplicação com `uv run python -m bancada_rtc`. Execute a suíte com `uv run pytest`, verifique estilo com `uv run ruff check .` e formatação com `uv run ruff format --check .`.

Os testes de serviço devem usar clientes substitutos e não precisam iniciar Qt ou processos Java. As verificações dos motores são opt-in e estão separadas da suíte unitária.
