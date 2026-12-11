# Estado de implementação e validação

Data do registro: 2026-12-10.

## Ambiente

- CPython 3.13.5 x64 e uv 0.13.7 disponíveis; lock travado com `uv sync --frozen`.
- PySide6 6.12.1, HTTPX 0.28.1, pytest 9.2.0, pytest-qt 4.5.0 e Ruff 0.17.6 instalados.
- `uv run pytest -q`: 45 passaram, 3 smoke tests opt-in foram ignorados sem `RTC_RUN_ENGINE_SMOKE=1`.
- `uv run ruff check .`: aprovado.
- `uv run ruff format --check .`: aprovado.
- Inicialização de `build_main_window()` com configuração local: os dois clientes foram compostos e a ação de simulação ficou habilitada.

## Motores e contratos

- Temurin JDK 25.0.5.1 x64 ativo; releases e commits fixados: Regime Regular 1.7.3 / `354241487cc78173aa4836084b4a29c4da29d353`; Simples Nacional 1.0.2 / `f90b6525e6d5823e784baecfc6fef0ad2f04b74f`.
- Os dois Maven Wrapper builds concluíram com `-DskipTests package`; JARs executáveis gerados nos diretórios `target` das releases.
- Os serviços offline responderam nas portas 8080 e 8082. Ambos os OpenAPI JSON retornaram HTTP 200 e `openapi=3.1.0`.
- Endpoint de versão do Regime Regular confirmou app 1.7.3, ambiente offline e banco V0074. Simples Nacional confirmou app 1.0.2, ambiente offline e banco V0074.
- Os contratos, schemas, estados e payloads fictícios de NF-e 55 com um item estão em `specs/001-simular-operacoes/contracts/`.
- As oito variáveis `RTC_*` de URL, JDK, JAR e diretório de trabalho foram gravadas no ambiente persistente do usuário.

## Histórias

- **US1**: clientes HTTP por regime validam uma NF-e 55 de um item, conferem versão antes do POST, mantêm precisão decimal, classificam rejeições, avisos e falhas; a tela e o worker executam sem bloquear a interface. Resultado bruto, metadados e estado são exibidos e persistidos atomicamente.
- **US2**: histórico SQLite foi exercitado com fechamento/reabertura, preservação Decimal, snapshots e rollback de gravação incompleta; tela de histórico vazio, listagem e detalhes foram verificados.
- **US3**: cenário duplicado conserva a origem, pode ser editado e simulado, e mapeamentos explícitos comparam campos compatíveis enquanto identificam os demais como indisponíveis.

## Validações locais opt-in

- `tests/integration/test_regular_engine.py`: passou com payload fictício; o motor respondeu `CALCULO_SIMULADO`, com aviso de dados simulados e memória de cálculo. Versão 1.7.3 verificada.
- `tests/integration/test_simples_engine.py`: passou com payload fictício; o motor respondeu `CALCULADO`, com valores e memória de cálculo. Versão 1.0.2 e banco V0074 verificados.
- `tests/integration/test_full_flow.py`: passou simulação nos dois regimes, reabertura SQLite, duplicação, edição, nova simulação e comparação.
- Execução conjunta de `uv run pytest tests/integration -q` com `RTC_RUN_ENGINE_SMOKE=1`: 3 passaram.
- Validações focadas previstas no plano: US1 (20 testes), US2 (4 testes) e US3 (3 testes), todas aprovadas.
- O gerenciador de processos foi testado para reutilizar uma porta ativa, iniciar em perfil offline e encerrar somente seu processo filho.

Os payloads de integração usam somente valores fictícios e bancos locais em modo de leitura. Não foram enviados dados fiscais reais nem foram criados registros nos bancos oficiais.

## Revisão da Constituição

| Princípio | Evidência revisada |
|---|---|
| 1. Motores oficiais como fonte do cálculo | `SimulationService` delega para o cliente do regime; clientes enviam POST aos endpoints oficiais observáveis e não calculam tributos em Python. Estados de resultado e aviso vêm do corpo/header do motor. |
| 2. Responsabilidades da arquitetura | Views capturam/exibem dados, controllers coordenam fluxo, serviços implementam casos de uso, adaptadores isolam HTTP/SQLite e domínio não importa PySide6, HTTPX ou sqlite3. |
| 3. Contratos verificáveis | Contratos referenciam OpenAPI 3.1.0 das releases locais, schemas e endpoints de versão. Testes `MockTransport` cobrem sucesso, rejeições, avisos, versões divergentes e falhas HTTP. |
| 4. Precisão e rastreabilidade | Entrada JSON converte frações em `Decimal`; serialização não passa por `float`; cliente bloqueia release divergente; payloads, respostas e metadados são persistidos juntos em transação. Duplicação cria cenário/ID novo e preserva o original. |
| 5. Interface responsiva | Chamadas HTTP ocorrem em `QRunnable`; progresso/sucesso/erro retornam por sinais; controles bloqueiam submissão duplicada e widgets são atualizados pelo controller Qt. |
| 6. Testabilidade e proteção dos dados | Testes de unidade/contrato não iniciam Java; três smoke tests opt-in usam apenas payloads fictícios e bancos em modo de leitura. Nenhum segredo ou dado fiscal real é colocado nos testes. |
| 7. Idioma e qualidade do código | Identificadores, comentários e docstrings adicionados estão em inglês; documentação está em português do Brasil; Ruff check e formatação passaram. |

Não encontrei conflito com os sete princípios. O limite de UX da tela JSON está descrito abaixo.

## Limites observados

- A UI coleta os campos mínimos de um item em formulários específicos por regime e monta o payload de integração internamente. A validação fiscal continua pertencendo ao motor oficial; a Bancada não substitui uma emissão fiscal nem calcula tributos.
- A validação local comprova conexão, versão e execução dos exemplos fictícios; não substitui validação fiscal pelo profissional responsável para dados de produção.
