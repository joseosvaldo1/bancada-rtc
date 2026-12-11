# Bancada RTC

![Bancada RTC](src/bancada_rtc/assets/bancada-rtc.svg)

> Simulação e comparação de operações da Reforma Tributária do Consumo em uma aplicação desktop para Windows.

A **Bancada RTC** é uma ferramenta de apoio para explorar operações nos motores locais do **Regime Regular** e do **Simples Nacional**. A aplicação organiza os dados da operação, envia a solicitação ao motor selecionado e apresenta a resposta para consulta e comparação.

> **Importante:** os cálculos são executados pelos motores oficiais integrados. A Bancada RTC não substitui orientação profissional, validação fiscal nem sistemas de emissão de documentos fiscais. Use dados fictícios durante a exploração e valide qualquer resultado com o profissional responsável.

## O que você pode fazer

- Simular uma operação de um item nos regimes Regular e Simples Nacional.
- Consultar o resultado, avisos e a resposta retornada pelo motor.
- Guardar simulações localmente em um histórico SQLite.
- Duplicar cenários, ajustar dados e executar novas simulações.
- Comparar resultados e identificar campos não disponíveis para comparação.
- Usar os serviços locais existentes ou deixar a aplicação iniciar os JARs configurados.

## Captura de tela

> Adicione aqui uma captura da aplicação quando houver uma imagem pronta para distribuição.

## Requisitos

- Windows x64
- CPython 3.13.x x64
- [uv](https://docs.astral.sh/uv/)
- Eclipse Temurin JDK 25 x64 para iniciar os motores locais pela aplicação
- Releases locais compatíveis dos motores Regime Regular e Simples Nacional

As versões de motores verificadas, os requisitos dos serviços e a configuração completa estão em [`docs/motores-locais.md`](docs/motores-locais.md). A Bancada RTC não distribui os motores nem os bancos oficiais.

## Instalação e execução

No PowerShell, na pasta do projeto:

```powershell
uv sync --frozen
uv run python -m bancada_rtc
```

Para executar simulações, configure os endereços locais dos serviços e, se desejar que a aplicação os inicie, os caminhos de Java, JAR e diretório de trabalho. Consulte o guia de [motores locais](docs/motores-locais.md) para todos os detalhes. Após alterar variáveis persistentes do Windows, abra um novo terminal para que os valores sejam carregados.

## Desenvolvimento

Instale as dependências travadas com `uv sync --frozen`. Para executar verificações de código:

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Os testes unitários e de contrato não precisam dos motores. Os testes locais de integração são opt-in e usam payloads fictícios:

```powershell
$env:RTC_RUN_ENGINE_SMOKE = "1"
uv run pytest tests/integration -q
```

## Como funciona

A interface coleta os dados e a aplicação monta a solicitação para o motor selecionado. Adaptadores HTTP separados integram cada regime; os cálculos tributários não são implementados em Python. As chamadas ocorrem fora da thread da interface. O histórico e os resultados ficam em SQLite na área de dados local do usuário, enquanto os bancos dos motores permanecem externos.

Contratos, schemas e exemplos fictícios ficam em [`specs/001-simular-operacoes/contracts/`](specs/001-simular-operacoes/contracts/). Para detalhes de ambiente e resultados de validação, consulte [`docs/ambiente.md`](docs/ambiente.md) e [`docs/validacao-mvp.md`](docs/validacao-mvp.md).

## Documentação

- [Preparação do ambiente](docs/ambiente.md)
- [Configuração dos motores locais](docs/motores-locais.md)
- [Estado e validação do MVP](docs/validacao-mvp.md)
- [Especificação da funcionalidade](specs/001-simular-operacoes/spec.md)

## Privacidade e dados

O histórico é armazenado localmente. Os motores oficiais são serviços separados e recebem os dados enviados para simulação. Não use informações fiscais reais sem avaliar previamente o ambiente e os procedimentos aplicáveis. Os bancos locais dos motores são externos e a aplicação não os altera.

## Apoie o projeto

Se a Bancada RTC ajudar no seu trabalho, você pode apoiar o projeto via PIX pelo Max:

**Chave PIX:** `josebezerra@max.com.br`
