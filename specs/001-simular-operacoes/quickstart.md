# Quickstart de Desenvolvimento — Bancada RTC

## Pré-requisitos verificados

- Windows x64, CPython 3.13.x e uv 0.13.x.
- JDK Temurin 25.0.5.1 x64.
- Regime Regular 1.7.3 e Simples Nacional 1.0.2 em modo `offline`, com bancos locais preparados.
- Serviços locais nas portas 8080 e 8082; OpenAPI 3.1.0 disponível em `/api/api-docs` em cada serviço.
- Os clientes da aplicação confirmam a versão publicada pelo endpoint de cada motor antes de enviar a operação.

Os caminhos concretos dos motores estão em `docs/motores-locais.md`. As variáveis `RTC_REGULAR_*` e `RTC_SIMPLES_*` já foram persistidas para o usuário atual; reinicie o terminal ou a IDE para que o processo herde os novos valores.

## Executar a Bancada RTC

Na raiz do projeto:

```powershell
uv sync --frozen
uv run python -m bancada_rtc
```

A tela de simulação coleta os dados em campos próprios. Selecione o regime e a data, informe os campos do item e os dados tributários exibidos para esse regime; a aplicação monta o JSON exigido pelo motor internamente. Os contratos e payloads fictícios de referência estão em `contracts/`.

Quando um serviço já estiver ativo, a aplicação reutiliza-o. Caso contrário, inicia o JAR configurado no perfil `offline`; ao fechar, encerra apenas os processos Java iniciados por ela.

## Verificar código e integração

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Os testes unitários e de contrato usam dublês e não precisam dos motores. Para executar os smoke tests e o fluxo integrado com payloads fictícios, em um terminal que tenha as variáveis `RTC_*` carregadas:

```powershell
$env:RTC_RUN_ENGINE_SMOKE = "1"
uv run pytest tests/integration -q
```

## Estado da validação

| Verificação | Resultado |
|---|---|
| JDK, tags/commits, builds e bancos locais | Confirmados; builds Maven concluídos |
| OpenAPI e endpoints de versão | HTTP 200; OpenAPI 3.1.0 e releases corretas |
| Clientes e contratos das duas releases | Implementados e cobertos com `httpx.MockTransport` |
| Suíte padrão | 45 passaram; 3 smoke tests opt-in ignorados |
| Ruff lint e formatação | Aprovados |
| Smoke tests locais e fluxo SQLite completo | 3 passaram com `RTC_RUN_ENGINE_SMOKE=1` |

As evidências detalhadas e limites da UI JSON estão em `docs/validacao-mvp.md`.
