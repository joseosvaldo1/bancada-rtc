# Tasks: Bancada RTC — Primeira Versão

**Entrada**: Artefatos em `specs/001-simular-operacoes/`  
**Pré-requisitos**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/` e `quickstart.md`  
**Ordem**: Setup → Fundação → US1 (P1) → US2 (P2) → US3 (P3) → validação final.

## Fase 1: Preparação

**Objetivo**: Preparar ambientes Python e motores de referência. A preparação Java não bloqueia desenvolvimento com clientes simulados.

- [X] T001 Criar `.python-version` com CPython 3.13.x e registrar a versão patch selecionada no lock, conforme `plan.md`.
- [X] T002 Criar `pyproject.toml` com pacote `src/bancada_rtc`, dependências de execução PySide6 6.12.1 e HTTPX 0.28.1, e ferramentas pytest 9.2.0, pytest-qt 4.5.0 e Ruff 0.17.6 no grupo dev.
- [X] T003 [P] Configurar Ruff e pytest, incluindo `qt_api = "pyside6"`, em `pyproject.toml`.
- [X] T004 Gerar `uv.lock` com uv 0.13.x e validar a resolução para Windows x64/Python 3.13, sem atualizar as versões aprovadas sem registrar decisão em `research.md`.
- [X] T005 [P] Criar `docs/ambiente.md` com pré-requisitos Windows x64, CPython 3.13, uv 0.13.x, comandos `uv sync --frozen`, execução, pytest e Ruff.
- [X] T006 [P] Preparar e verificar JDK 25 x64, checkout/tag 1.7.3 e commit `3542414`, Maven Wrapper, banco oficial, perfil offline, portas, Swagger e endpoint de versão do Regime Regular; registrar evidências em `docs/motores-locais.md`.
- [X] T007 [P] Preparar e verificar JDK 25 x64, checkout/tag 1.0.2 e commit `f90b652`, Maven Wrapper, perfil offline, portas, Swagger e endpoint de versão do Simples Nacional; validar em `docs/motores-locais.md` se os scripts Flyway devem ser preparados a partir do repositório Regime Regular.
- [X] T008 Registrar no contrato `specs/001-simular-operacoes/contracts/regime-regular.md` o schema, erros, avisos, versão e payload fictício confirmados pelo Swagger local da release fixada; esta tarefa depende de T006.
- [X] T009 Registrar no contrato `specs/001-simular-operacoes/contracts/simples-nacional.md` o schema, erros, avisos, versão e payload fictício confirmados pelo Swagger local da release fixada; esta tarefa depende de T007.

## Fase 2: Fundação

**Objetivo**: Definir estrutura, tipos compartilhados, configuração e infraestrutura que bloqueiam as histórias.

- [X] T010 Criar a estrutura de pacotes `src/bancada_rtc/{domain,application,infrastructure/api_clients,infrastructure/persistence/migrations,infrastructure/engines,presentation/controllers,presentation/views,presentation/table_models,presentation/workers}` e `tests/{unit,contract,integration}` conforme `plan.md`.
- [X] T011 [P] Criar tipos e invariantes independentes de UI, HTTP e SQLite em `src/bancada_rtc/domain/value_objects.py` e `src/bancada_rtc/domain/errors.py`, usando `Decimal` para montantes e tipos explícitos para regime e estados.
- [X] T012 Criar modelos `Scenario` e `Simulation` em `src/bancada_rtc/domain/models.py`; implementar `Scenario.id`, `Scenario.source_simulation_id`, `Scenario.regime`, `Scenario.operation_date`, `Scenario.input_data`, `Scenario.created_at`, `Scenario.updated_at`, `Simulation.id`, `Simulation.scenario_id`, `Simulation.source_simulation_id`, `Simulation.regime`, `Simulation.operation_date`, `Simulation.executed_at`, `Simulation.engine_release`, `Simulation.engine_application_version`, `Simulation.engine_database_version`, `Simulation.engine_environment`, `Simulation.contract_version`, `Simulation.request_payload`, `Simulation.response_payload` e `Simulation.completion_state` conforme `data-model.md`.
- [X] T013 [P] Criar os ports de cliente de motor e repositório em `src/bancada_rtc/application/ports.py`, mantendo o domínio e os serviços desacoplados de PySide6, HTTPX e sqlite3.
- [X] T014 Criar configuração local validada de caminhos Java/JAR, diretório de trabalho, URLs/portas e tempos limite em `src/bancada_rtc/configuration.py` e compor as dependências em `src/bancada_rtc/bootstrap.py`; não inserir endpoints ou valores fiscais presumidos antes da confirmação dos contratos T008/T009.
- [X] T015 Implementar conexão, localização via `QStandardPaths.AppLocalDataLocation`, chaves estrangeiras, SQL parametrizado e migrações versionadas/transacionais em `src/bancada_rtc/infrastructure/persistence/sqlite_connection.py` e `src/bancada_rtc/infrastructure/persistence/migrations/`.
- [X] T016 Implementar serialização JSON exata para `Decimal`, sem passagem por `float`, em `src/bancada_rtc/infrastructure/api_clients/contract_serialization.py`.
- [X] T017 Criar inicialização da aplicação e composição das dependências em `src/bancada_rtc/__main__.py` e `src/bancada_rtc/bootstrap.py`.

## Fase 3: US1 — Simular uma operação (P1, MVP)

**Objetivo**: Capturar uma venda NF-e 55 de um item, selecionar o cliente pelo regime, executar sem bloquear a UI e exibir estados/resultados oficiais.

**Teste independente**: Com clientes simulados, submeter operação válida em cada regime e conferir seleção do cliente, progresso, bloqueio de repetição e apresentação tipada. Exercitar validação, timeout, indisponibilidade, incompatibilidade contratual, rejeição fiscal HTTP 2xx, resultado com avisos e persistência falha sem iniciar motores Java.

- [X] T018 [P] [US1] Confirmar com `httpx.MockTransport` requisições, respostas e metadados do cliente Regime Regular conforme Swagger registrado em `tests/contract/test_regular_client.py`; depende de T008.
- [X] T019 [P] [US1] Confirmar com `httpx.MockTransport` requisições, respostas e metadados do cliente Simples Nacional conforme Swagger registrado em `tests/contract/test_simples_client.py`; depende de T009.
- [X] T020 [US1] Implementar validação de campos e conversão dos dados do formulário em modelos de domínio em `src/bancada_rtc/domain/value_objects.py`; cobrir campos e formatos mapeados nos contratos T008/T009.
- [X] T021 [P] [US1] Implementar cliente HTTP do Regime Regular em `src/bancada_rtc/infrastructure/api_clients/regular_client.py`, isolando URL/schema/códigos confirmados, timeout, indisponibilidade, resposta incompatível, rejeição fiscal e conclusão com avisos; depende de T008 e T016.
- [X] T022 [P] [US1] Implementar cliente HTTP do Simples Nacional em `src/bancada_rtc/infrastructure/api_clients/simples_client.py`, isolando URL/schema/códigos confirmados, timeout, indisponibilidade, resposta incompatível, rejeição fiscal e conclusão com avisos; depende de T009 e T016.
- [X] T023 [US1] Implementar serviço de simulação com seleção estrita por regime, snapshots do request/response e bloqueio de resultado concluído sem versão de motor verificável em `src/bancada_rtc/application/simulation_service.py`.
- [X] T024 [P] [US1] Implementar gerenciamento assíncrono de processos Java com `QProcess`, checagem de saúde/versão e encerramento somente de processos iniciados pela aplicação em `src/bancada_rtc/infrastructure/engines/process_manager.py`; exige evidências T006/T007.
- [X] T025 [US1] Implementar worker `QRunnable` com sinais tipados de progresso, sucesso e erro em `src/bancada_rtc/presentation/workers/simulation_worker.py`, chamando o serviço fora da thread principal.
- [X] T026 [US1] Implementar formulário PySide6 para regime, data e campos do item NF-e 55 em `src/bancada_rtc/presentation/views/simulation_view.py`, preservando entradas após falha e marcando campos inválidos.
- [X] T027 [US1] Implementar controller MVC em `src/bancada_rtc/presentation/controllers/simulation_controller.py` para impedir envio duplicado, mostrar progresso e encaminhar sinais à thread principal.
- [X] T028 [US1] Exibir em `src/bancada_rtc/presentation/views/result_view.py` a identificação de simulação, valores/memória recebidos, avisos distintos, rejeição fiscal e categorias de falha, sem calcular nem preencher campos ausentes.
- [X] T029 [US1] Integrar formulário, resultado, serviços, repositório e janela principal em `src/bancada_rtc/presentation/main_window.py` e `src/bancada_rtc/bootstrap.py`, apresentando falha de salvamento sem alegar inclusão no histórico.
- [X] T030 [US1] Cobrir seleção de regime, payload, validação, falhas, rejeição HTTP 2xx, avisos e bloqueio de envio repetido em `tests/unit/test_simulation_service.py` e `tests/unit/test_simulation_controller.py`, usando dublês e pytest-qt apenas para componentes Qt.

## Fase 4: US2 — Consultar o histórico (P2)

**Objetivo**: Persistir execuções concluídas e recuperar, após reabertura, os dados enviados, resultados e metadados.

**Teste independente**: Salvar execução concluída com cliente simulado, fechar e reabrir banco SQLite temporário, localizar e conferir regime, data, instante, release verificada, entradas, resposta, avisos e memória; confirmar tela vazia sem dados fictícios.

- [X] T031 [US2] Implementar schema SQLite de `Scenario` e `Simulation`, índices por execução/regime/cenário, snapshots imutáveis e constraints correspondentes a `data-model.md` em `src/bancada_rtc/infrastructure/persistence/migrations/001_initial_schema.sql`.
- [X] T032 [US2] Implementar gravação/leitura de cenários e simulações concluídas com transações e conexões por operação em `src/bancada_rtc/infrastructure/persistence/history_repository.py`; persistir `Scenario.id`, `Scenario.source_simulation_id`, `Scenario.regime`, `Scenario.operation_date`, `Scenario.input_data`, `Scenario.created_at`, `Scenario.updated_at`, `Simulation.id`, `Simulation.scenario_id`, `Simulation.source_simulation_id`, `Simulation.regime`, `Simulation.operation_date`, `Simulation.executed_at`, `Simulation.engine_release`, `Simulation.engine_application_version`, `Simulation.engine_database_version`, `Simulation.engine_environment`, `Simulation.contract_version`, `Simulation.request_payload`, `Simulation.response_payload` e `Simulation.completion_state` segundo `data-model.md`.
- [X] T033 [US2] Implementar consulta/listagem e carregamento de detalhes do histórico em `src/bancada_rtc/application/history_service.py`, excluindo falhas e rejeições da coleção de resultados concluídos.
- [X] T034 [P] [US2] Criar modelo tabular `QAbstractTableModel` com regime e datas relevantes em `src/bancada_rtc/presentation/table_models/history_table_model.py`.
- [X] T035 [US2] Criar tela de histórico vazio/listagem/detalhes em `src/bancada_rtc/presentation/views/history_view.py` e controller em `src/bancada_rtc/presentation/controllers/history_controller.py`, exibindo entradas, resultado, avisos, memória e versão.
- [X] T036 [US2] Integrar navegação para histórico na `src/bancada_rtc/presentation/main_window.py` e os serviços/repositorio em `src/bancada_rtc/bootstrap.py`.
- [X] T037 [US2] Testar precisão `Decimal`, persistência/reabertura, snapshots, metadados e exclusão de falhas em `tests/unit/test_history_repository.py` e `tests/unit/test_history_service.py`.
- [X] T038 [US2] Testar estado vazio, listagem, seleção e detalhes persistidos em `tests/unit/test_history_view.py`.

## Fase 5: US3 — Duplicar e comparar cenários (P3)

**Objetivo**: Criar cenário editável a partir de simulação salva e comparar duas execuções sem alterar registros originais ou presumir equivalências.

**Teste independente**: Duplicar registro persistido, alterar um campo e executar com cliente simulado; confirmar novo identificador, linhagem e preservação byte a byte do original. Comparar duas simulações e verificar diferenças de entradas, resultados mapeados e campos indisponíveis.

- [X] T039 [US3] Implementar duplicação em `src/bancada_rtc/application/scenario_service.py`, criando novo cenário/ID e referência à origem, copiando entradas e deixando resultado novo pendente sem modificar cenário ou simulação fonte.
- [X] T040 [US3] Implementar em `src/bancada_rtc/application/comparison_service.py` a projeção `Comparison.left_simulation_id`, `Comparison.right_simulation_id`, `Comparison.input_differences`, `Comparison.result_differences` e `Comparison.unavailable_fields`, conforme as definições correspondentes em `data-model.md`; receber mapeamentos semânticos explícitos para campos de entrada e resultado e indicar como indisponíveis os não encontrados.
- [X] T041 [P] [US3] Criar componente de formulário para abrir e editar cenário duplicado em `src/bancada_rtc/presentation/views/scenario_view.py`.
- [X] T042 [US3] Criar apresentação lado a lado para duas simulações, destacando diferenças e campos indisponíveis, em `src/bancada_rtc/presentation/views/comparison_view.py`.
- [X] T043 [US3] Implementar controller de duplicação/seleção/comparação em `src/bancada_rtc/presentation/controllers/scenario_controller.py` e integrar navegação em `src/bancada_rtc/presentation/main_window.py`.
- [X] T044 [US3] Testar duplicação imutável e linhagem em `tests/unit/test_scenario_service.py` e diferenças/indisponibilidades em `tests/unit/test_comparison_service.py`.
- [X] T045 [US3] Testar edição do duplicado, seleção de pares e renderização lado a lado em `tests/unit/test_comparison_view.py`.

## Fase 6: Validação final e documentação

**Objetivo**: Validar cada história isoladamente, integrações oficiais e jornada completa nos dois regimes.

- [X] T046 [P] Validar a US1 isoladamente com `uv run pytest tests/unit/test_simulation_service.py tests/unit/test_simulation_controller.py tests/contract/` e registrar resultado em `docs/validacao-mvp.md`.
- [X] T047 [P] Validar a US2 isoladamente com `uv run pytest tests/unit/test_history_repository.py tests/unit/test_history_service.py tests/unit/test_history_view.py` e registrar resultado em `docs/validacao-mvp.md`.
- [X] T048 [P] Validar a US3 isoladamente com `uv run pytest tests/unit/test_scenario_service.py tests/unit/test_comparison_service.py tests/unit/test_comparison_view.py` e registrar resultado em `docs/validacao-mvp.md`.
- [X] T049 Executar smoke test fictício do Regime Regular 1.7.3/`3542414` com banco oficial preparado, payload NF-e 55 de um item conforme Swagger e versão verificada; salvar evidência sem dados reais em `tests/integration/test_regular_engine.py` e `docs/validacao-mvp.md`; depende de T006, T008 e T021–T024.
- [X] T050 Executar smoke test fictício do Simples Nacional 1.0.2/`f90b652` com banco oficial preparado, payload NF-e 55 de um item conforme Swagger e versão verificada; salvar evidência sem dados reais em `tests/integration/test_simples_engine.py` e `docs/validacao-mvp.md`; depende de T007, T009 e T022–T024.
- [X] T051 Executar `uv run pytest`, `uv run ruff check .` e `uv run ruff format --check .` e registrar resultados em `docs/validacao-mvp.md`.
- [X] T052 Executar fluxo completo de venda com um item nos dois regimes, incluindo simulação, reabertura do histórico, duplicação, alteração e comparação; documentar resultados e limitações em `docs/validacao-mvp.md`.
- [X] T053 Atualizar `README.md` com instalação, configuração dos motores, execução, testes e limitações confirmadas, vinculando `docs/ambiente.md` e `docs/motores-locais.md`.
- [X] T054 Revisar implementação, contratos e documentação contra os sete princípios da constituição, registrando evidências e conflitos remanescentes em `docs/validacao-mvp.md`.

## Dependências e ordem de execução

- T001–T005 preparam ambiente; T006 e T007 são verificações independentes dos motores. T008 depende de T006; T009 depende de T007. Histórias podem avançar com clientes simulados enquanto T006–T009 estiverem pendentes, mas os clientes reais e smoke tests ficam bloqueados até a confirmação do contrato local.
- Antes de iniciar qualquer implementação, revisar constituição, `spec.md`, `plan.md` e `tasks.md` contra os princípios constitucionais e resolver ou registrar bloqueios; a análise de consistência desta etapa serve como gate prévio. T054 permanece como auditoria final da implementação e das evidências.
- T010–T017 formam a fundação e precedem as histórias. T018/T019 e T021/T022 podem ser feitos em paralelo por operarem arquivos distintos, mas cada cliente depende do seu contrato confirmado. T024 e os smoke tests exigem motores preparados.
- US1 precede US2: salvar e consultar simulações concluídas é requisito de entrada da US2. US3 depende da persistência da US2. A ordem executável do MVP é T001–T005, T010–T017, depois T020–T030 com dublês e contratos simulados onde necessário; T006–T009 desbloqueiam integração real.
- Paralelismo explícito: T005–T007; T011/T013; T018/T019; T021/T022 após contratos; T034; T041; validações independentes T046–T048. Não paralelizar tarefas que editam o mesmo arquivo ou dependem de artefato ainda não confirmado.

## Critérios independentes por história

- **US1**: cliente correspondente ao regime selecionado; worker mantém UI responsiva; entradas inválidas identificadas; timeout, indisponibilidade, incompatibilidade e rejeição fiscal distinguíveis; avisos visíveis; valores/memória exibidos sem recálculo; falha não apaga formulário nem vira resultado concluído.
- **US2**: execução concluída sobrevive fechamento/reabertura SQLite; entradas, resposta e metadados são recuperáveis; valores decimais são exatos; falhas/rejeições não aparecem como conclusão; tela vazia é explícita.
- **US3**: duplicação gera cenário novo e editável com linhagem; registro e resposta originais permanecem inalterados; comparação mostra diferenças comparáveis e marca ausências/semântica não mapeada como indisponíveis.

## Bloqueios e decisões necessárias

- T006–T009, T021/T022 para integração real, T024 e T049/T050 dependem da preparação local dos motores, dos bancos e da confirmação dos Swagger/OpenAPI. Desenvolvimento da UI, domínio, serviços com clientes simulados, persistência e comparação pode seguir sem eles.
- O Simples Nacional instrui preparar scripts Flyway a partir do Regime Regular; a compatibilidade entre releases e sequência do banco deve ser confirmada em T007 antes de documentar comandos finais ou executar o motor.
- Se o contrato local contradisser os campos comuns definidos em `spec.md` (NF-e 55, um item/NCM) ou as regras de `data-model.md`, bloquear apenas o mapeamento afetado (T008/T009 e cliente correspondente) e registrar decisão necessária em `docs/motores-locais.md`; não inventar endpoint, campo ou equivalência.
- Não foi identificado conflito entre constituição, especificação e plano que impeça gerar estas tarefas. A exigência constitucional de versão verificável é atendida pelo bloqueio explícito de persistência como concluída sem versão comprovada.

## Estratégia de implementação

1. Preparar configuração e fundação sem depender dos motores.
2. Entregar US1 com clientes simulados e testes unitários/contratuais; integrar cada release após confirmação local.
3. Validar US1 independentemente como MVP.
4. Entregar US2 e validar fechamento/reabertura e precisão.
5. Entregar US3 e validar preservação do original e campos indisponíveis.
6. Executar smoke tests dos dois motores e fluxo completo antes de declarar o MVP validado.
