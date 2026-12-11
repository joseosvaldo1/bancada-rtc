# Plano de Implementação: Bancada RTC — Primeira Versão

**Funcionalidade**: `001-simular-operacoes`  
**Especificação**: `specs/001-simular-operacoes/spec.md`  
**Data**: 2026-12-08

## Resumo

Aplicação desktop Windows x64 em Python 3.13, com PySide6, para simular uma venda de mercadoria em NF-e modelo 55 com um item identificado por NCM nos motores oficiais do Regime Regular e do Simples Nacional. A primeira versão consulta o histórico persistido e permite duplicar e comparar cenários. Os motores oficiais são a única fonte de cálculo fiscal.

O plano escolhe camadas com MVC na interface. A apresentação captura interações e mostra estados; os serviços de aplicação coordenam casos de uso; o domínio contém tipos e invariantes sem dependência de UI, rede ou banco; os adaptadores isolam contratos HTTP e SQLite. Valores monetários permanecem `Decimal` até a serialização conforme contrato.

## Contexto Técnico

| Área | Decisão | Evidência e validação |
|---|---|---|
| Plataforma | Windows x64, Windows 10 versão 1809 ou posterior / Windows 11 | Compatibilidade declarada pelo Qt 6.12. Validar a estação-alvo na implementação. |
| Python | CPython 3.13.x, com o patch de segurança disponível no momento de gerar o lock | PySide6 6.12.1 declara Python >=3.10,<3.16 e publica wheel `abi3 win_amd64`. Confirmar resolução e inicialização no Windows x64. |
| Gerenciador | `uv` 0.13.x; referência atual 0.13.13 | Gerar `pyproject.toml`, `.python-version` e `uv.lock` na fase de implementação. Instalação e resolução ficam pendentes. |
| Interface | PySide6 6.12.1, Qt Widgets, `QMainWindow`, `QTableView` e modelo `QAbstractTableModel` | Compatível documentalmente com CPython 3.13 e Windows x64. Conferir wheel, plugin de plataforma e abertura da janela. |
| HTTP | HTTPX 0.28.1 | Atende à faixa 0.28.x solicitada. HTTPX 0.29.0 já existe; a compatibilidade prática e a decisão de manter a restrição devem ser revistas ao resolver dependências. |
| Concorrência | `QThreadPool`, `QRunnable` e sinais Qt | HTTP, inicialização/verificação dos motores e leituras demoradas não bloqueiam a thread de UI. Sinais entregam atualizações à thread principal. |
| Persistência | `sqlite3` da biblioteca padrão; arquivo no diretório local de dados da aplicação | Usar `QStandardPaths.AppLocalDataLocation`, migrações versionadas, transações curtas e conexão criada na thread que a utiliza. |
| Domínio | `dataclasses`, `Decimal`, `datetime`, `pathlib`, `json` e `logging` da biblioteca padrão | Não introduzir dependências de PySide6, HTTPX ou SQLite nos objetos de domínio. |
| Testes e qualidade | pytest 9.2.0, pytest-qt 4.5.0, Ruff 0.17.6 e HTTPX `MockTransport` | Grupo de desenvolvimento. Configurar `qt_api=pyside6`; testes de serviços substituem clientes e não iniciam UI nem Java. Instalação pendente. |
| Motor Regime Regular | release 1.7.3, commit `3542414`; JDK 25 x64; Maven Wrapper | Usar release/tag e validar o commit, o Swagger e a preparação do banco oficial localmente. |
| Motor Simples Nacional | release 1.0.2, commit `f90b652`; JDK 25 x64; Maven Wrapper | Usar release/tag e validar o commit, o Swagger e a preparação do banco oficial localmente. |

### Categorias de dependências

- **Execução direta**: PySide6 6.12.1 e HTTPX 0.28.1.
- **Biblioteca padrão**: `sqlite3`, `decimal`, `dataclasses`, `datetime`, `json`, `pathlib`, `logging`, `concurrent.futures` apenas se necessário fora do pool Qt.
- **Desenvolvimento**: pytest, pytest-qt e Ruff; `httpx.MockTransport` para testes de contrato do cliente.
- **Executáveis externos**: JDK 25 x64 e os dois módulos Java oficiais, fixados por release e commit. Maven Wrapper é usado para preparar/verificar as releases, não como dependência da aplicação instalada.

### Premissas e escolhas de desenho

- O tipo de operação comum aos regimes é venda de mercadoria em NF-e modelo 55 com um item identificado por NCM, conforme decisão registrada na especificação. Os campos e formatos exatos ainda devem ser mapeados a partir dos Swagger/OpenAPI das releases fixadas.
- A aplicação inicia os JARs configurados que ainda não estiverem disponíveis, acompanha a inicialização por `QProcess` assíncrono e só encerra processos que ela própria iniciou. Endereços, portas, caminhos de Java/JAR e diretório de trabalho são configuração local. A inicialização deve verificar saúde e metadados de versão antes de habilitar simulações.
- O banco oficial dos motores é externo e somente leitura no perfil offline. O banco próprio da Bancada RTC guarda o histórico e não substitui nem altera o banco oficial.
- HTTPX usa tempos limite explícitos e configuráveis. Valor inicial proposto: conexão 3 s, leitura 30 s, escrita 10 s e pool 3 s; validar contra execução local dos módulos.
- Não se registra simulação fiscal concluída sem versão do motor verificada. Se a versão não puder ser obtida, a interface informa a condição e a operação não é persistida como concluída.
- Resultados fiscais e entradas são preservados como snapshots. Falhas e rejeições não podem ser confundidas com cálculo concluído. Avisos fiscais podem acompanhar resultado concluído.
- Usar SOLID e Clean Code como critérios de revisão, sem abstrações sem consumidor: responsabilidades pequenas, dependências direcionadas a contratos, nomes de código em inglês e documentação em português do Brasil.

### Verificações de compatibilidade pendentes

1. Confirmar Windows alvo e arquitetura x64, instalação e versão de CPython 3.13.x por `uv`.
2. Resolver e instalar o lock no Windows; confirmar wheels/imports de PySide6 6.12.1 e HTTPX 0.28.1 e abrir a janela Qt.
3. Construir ou obter cada release oficial pelo Maven Wrapper; confirmar JDK 25 x64, inicialização dos JARs, portas, perfil offline, banco oficial e encerramento de processos.
4. Abrir Swagger/OpenAPI das duas releases locais e registrar schemas, erros, avisos, formatos numéricos e endpoints de versão usados pelos clientes.
5. Executar uma verificação de integração por motor com payload fictício de um item conforme o respectivo contrato e conferir metadados de versão do serviço.
6. Confirmar permissões e gravação/reabertura do SQLite em `%LOCALAPPDATA%` e comportamento durante execução concorrente.

Essas verificações não foram executadas nesta fase. O pedido proíbe instalar dependências e alterar a configuração de execução; por isso permanecem explicitamente pendentes.

## Verificação da Constituição

| Princípio | Aplicação no plano | Evidência a conferir durante implementação |
|---|---|---|
| Motor oficial como fonte do cálculo | O serviço delega ao cliente do regime; não há cálculo tributário em Python; UI rotula simulações e diferencia estados | Revisar ausência de fórmulas fiscais; testes de serviço e contrato; revisar estados de UI |
| Responsabilidades em camadas | View/Controller/serviço/clientes/repositório/domínio têm limites explícitos | Inspecionar dependências e imports; domínio sem PySide6, HTTPX e SQLite |
| Contrato oficial | Clientes isolados por módulo e versionados com referência ao Swagger da release | Conferir schemas e exemplos contra Swagger/OpenAPI local; testes de resposta incompatível e falhas |
| Precisão e rastreabilidade | `Decimal`, payload/resposta brutos, regime, datas e versões verificadas; duplicação append-only | Testes de serialização/persistência sem float; confirmar snapshot original após duplicar |
| Interface responsiva | `QThreadPool`/`QRunnable`, sinais e atualizações de widgets na thread principal; progresso e bloqueio de repetição | Revisar afinidade dos sinais e executar verificação manual de responsividade |
| Testabilidade e proteção de dados | Serviços testáveis com clientes substitutos; uma prova local por motor; logs sem dados reais | pytest sem UI/Java; integração local com dados fictícios; revisão de logs e fixtures |
| Idioma, SOLID e Clean Code | Código, identificadores e comentários em inglês; documentos em pt-BR; responsabilidades pequenas e interfaces explícitas | Revisar nomes, comentários, documentação e dependências; Ruff e revisão de código |

Nenhuma exceção à Constituição é proposta.

## Estrutura do Projeto

```text
.
├── .python-version
├── pyproject.toml
├── uv.lock
├── src/
│   └── bancada_rtc/
│       ├── __init__.py
│       ├── __main__.py
│       ├── bootstrap.py
│       ├── domain/
│       │   ├── models.py
│       │   ├── value_objects.py
│       │   └── errors.py
│       ├── application/
│       │   ├── ports.py
│       │   ├── simulation_service.py
│       │   ├── history_service.py
│       │   ├── scenario_service.py
│       │   └── comparison_service.py
│       ├── infrastructure/
│       │   ├── api_clients/
│       │   │   ├── regular_client.py
│       │   │   ├── simples_client.py
│       │   │   └── contract_serialization.py
│       │   ├── persistence/
│       │   │   ├── sqlite_connection.py
│       │   │   ├── history_repository.py
│       │   │   └── migrations/
│       │   └── engines/
│       │       └── process_manager.py
│       └── presentation/
│           ├── main_window.py
│           ├── controllers/
│           ├── views/
│           ├── table_models/
│           └── workers/
├── tests/
│   ├── unit/
│   ├── contract/
│   └── integration/
└── docs/
```

Os nomes são uma proposta para a fase de implementação. Contratos públicos entre camadas devem ser pequenos e cobrir casos de uso existentes. Os testes de integração Java são opt-in e não são pré-requisito para os testes unitários do serviço.

### Decisões de armazenamento e execução

- Histórico: `%LOCALAPPDATA%\BancadaRTC\history.sqlite3`; determinar caminho com `QStandardPaths.AppLocalDataLocation` e criar o diretório quando necessário.
- Motores: releases fixadas fora do diretório de dados do usuário; caminhos configuráveis. A Bancada RTC não modifica o banco oficial.
- Comunicação: clientes HTTPX separados, um por contrato/regime; URLs base e limites de tempo explícitos. Clientes não contêm lógica de apresentação.
- Concorrência: worker executa chamadas HTTP e operações potencialmente demoradas; o worker emite resultado tipado por sinais. Widgets e modelos Qt são alterados exclusivamente na thread principal.
- Persistência: conexão SQLite pertence à operação/thread que a criou; consultas parametrizadas, transações curtas, migrações versionadas e valores monetários canônicos como texto decimal exato.

## Rastreamento de Complexidade

| Risco / complexidade | Tratamento previsto | Situação |
|---|---|---|
| Dois contratos fiscais com formatos potencialmente diferentes | Clientes e serializadores independentes; modelo comum limitado a conceitos comparáveis | Mapeamento Swagger pendente |
| Inicialização e ciclo de vida de dois processos Java | Gerenciador dedicado com sinais assíncronos; nunca bloquear a UI; encerrar apenas processos próprios | Prova local pendente |
| Valor monetário JSON | Manter `Decimal`; estratégia de serialização definida por schema; proibir ida por `float` | Confirmar schema pendente |
| Comparação sem equivalência fiscal completa | Comparar só campos mapeados; marcar ausência como indisponível | Mapeamento semântico será documentado durante implementação |
| Teste local depende de JDK, JARs e bancos oficiais | Marcar verificação como integração local separada; manter testes do serviço isolados | Dependências ainda não instaladas |

Não se propõe exceção arquitetural nem dependência adicional para reduzir esses riscos.
