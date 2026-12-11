# Modelo de Dados — Bancada RTC

**Funcionalidade**: `001-simular-operacoes`  
**Data**: 2026-12-08

## Convenções

- Identificadores persistidos: UUID serializado como texto.
- Datas de operação: ISO 8601 `YYYY-MM-DD`, sem conversão de fuso.
- Instantes de execução e auditoria: UTC em ISO 8601 com sufixo `Z`.
- Montantes: `Decimal` no domínio; texto decimal canônico no SQLite quando armazenado como coluna; JSON bruto preservado como texto. Nunca converter por `float`.
- Payloads específicos permanecem ligados ao regime e à versão do contrato. Não inventar valor quando o contrato ou o motor não fornece um campo.

## Entidades

### Cenário (`Scenario`)

Representa entradas editáveis para uma operação e pode anteceder uma ou mais tentativas de simulação.

| Campo | Tipo lógico | Regra |
|---|---|---|
| `id` | UUID | Chave primária. |
| `source_simulation_id` | UUID opcional | Simulação da qual o cenário foi duplicado; referência de linhagem, sem alterar a origem. |
| `regime` | enum/string | `REGIME_REGULAR` ou `SIMPLES_NACIONAL`. |
| `operation_date` | data | Data escolhida para a NF-e/operação. |
| `input_data` | JSON textual | Dados do formulário mapeados ao contrato e regime escolhidos. |
| `created_at` | instante UTC | Criação do cenário. |
| `updated_at` | instante UTC | Atualização dos dados editáveis. |

### Simulação (`Simulation`)

Snapshot imutável de uma execução concluída. Uma rejeição, falha de transporte ou resposta incompatível não é uma simulação concluída no histórico.

| Campo | Tipo lógico | Regra |
|---|---|---|
| `id` | UUID | Chave primária, novo em cada execução concluída. |
| `scenario_id` | UUID | Cenário cujas entradas foram executadas. |
| `source_simulation_id` | UUID opcional | Simulação original quando execução pertence a um cenário duplicado. |
| `regime` | enum/string | Snapshot do regime efetivamente enviado. |
| `operation_date` | data | Snapshot da data enviada. |
| `executed_at` | instante UTC | Instante da execução concluída. |
| `engine_release` | string | Release/configuração confirmada da instalação. |
| `engine_application_version` | string opcional | Versão informada pelo serviço, quando existente. |
| `engine_database_version` | string opcional | Versão informada pelo serviço, quando existente. |
| `engine_environment` | string opcional | Perfil/ambiente informado pelo serviço. |
| `contract_version` | string | Release do módulo e referência do contrato usados. |
| `request_payload` | JSON textual | Snapshot exato dos dados enviados, sem credenciais. |
| `response_payload` | JSON textual | Snapshot exato da resposta fiscal concluída. |
| `completion_state` | enum/string | `COMPLETED` ou `COMPLETED_WITH_WARNINGS`, conforme a semântica oficial confirmada. |

O requisito constitucional exige versão do motor verificada. Se o serviço não fornece versão, `engine_release` só pode ser preenchida mediante evidência verificada da instalação (por exemplo, artefato fixado por release e checksum/commit confirmado). Se nenhuma fonte verificável estiver disponível, não registrar a tentativa como concluída.

### Tentativa de execução (`SimulationAttempt`), estado efêmero

Estado transitório mantido na aplicação durante a chamada. Pode representar `RUNNING`, `UNAVAILABLE`, `TIMEOUT`, `CONTRACT_ERROR`, `ENGINE_REJECTED` ou falha de persistência. Não é exibido como resultado calculado e não precisa ser gravado no histórico concluído. A persistência de auditoria das tentativas falhas fica fora desta versão, salvo decisão posterior.

### Comparação (`Comparison`), projeção derivada

Comparação é uma projeção de duas simulações persistidas; não duplica nem recalcula dados fiscais.

| Campo | Tipo lógico | Regra |
|---|---|---|
| `left_simulation_id` | UUID | Uma simulação concluída. |
| `right_simulation_id` | UUID | Outra simulação concluída. |
| `input_differences` | projeção | Campos comparáveis alinhados por significado. |
| `result_differences` | projeção | Apenas campos com equivalência documentada. |
| `unavailable_fields` | lista/projeção | Campos ausentes ou sem correspondência semântica, identificados como indisponíveis. |

## Relações e invariantes

- Um cenário pode originar várias simulações; cada simulação referencia exatamente um cenário.
- Uma simulação concluída é imutável. Corrigir ou alterar entradas cria nova execução, nunca sobrescreve o resultado antigo.
- Duplicar cria novo cenário com novos identificadores e entradas copiadas; mantém a referência de origem e não altera cenário/simulação original.
- Regime, data, payload enviado, resposta, instante e versão verificada são snapshots; alterações futuras do cenário não os atualizam.
- Uma resposta HTTP 2xx pode conter rejeição ou avisos fiscais. O estado é determinado pelo corpo conforme contrato, não somente pelo status HTTP.
- Respostas incompatíveis, timeout e indisponibilidade não recebem valores ou versões presumidos.
- `Decimal` é reconstruído por texto exato; JSON numérico é analisado sem passar por ponto flutuante binário.

## Persistência SQLite proposta

Tabelas `scenarios` e `simulations`, chaves estrangeiras ativadas, índices por instante de execução, regime e referência de cenário. Colunas de payload usam `TEXT`; timestamps usam ISO 8601 UTC; montantes em colunas próprias usam `TEXT`. Migrações são versionadas e aplicadas em transação. SQL deve ser parametrizado. Cada thread/operação cria e fecha sua própria conexão.

O schema concreto deve ser validado junto dos requisitos funcionais na fase Tasks. A aplicação guarda o histórico em `QStandardPaths.AppLocalDataLocation`; os bancos oficiais Java permanecem sob responsabilidade dos módulos e somente leitura no perfil offline.
