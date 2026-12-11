# Pesquisa e decisões técnicas — Bancada RTC

**Funcionalidade**: `001-simular-operacoes`  
**Data da pesquisa**: 2026-12-08

## Decisões

### Plataforma e ambiente Python

| Componente | Escolha | Evidência documental | Verificação prática |
|---|---|---|---|
| Sistema | Windows x64, Windows 10 1809+ ou Windows 11 | Qt 6.12 lista Windows 10 1809 e Windows 11 x86_64; 6.12 é a última linha Qt com suporte a Windows 10. [Qt for Windows](https://doc.qt.io/qtforpython-6/overviews/qtdoc-windows.html) | Pendente: validar a estação alvo. |
| Python | CPython 3.13.x, patch de segurança atual no momento do lock | [Python no Windows](https://docs.python.org/3.13/using/windows.html); PySide6 6.12.1 aceita Python >=3.10,<3.16. | Pendente: provisionar com uv e verificar CPython x64. |
| Gerenciador | uv 0.13.x; versão de referência 0.13.13 | [Releases do uv](https://github.com/astral-sh/uv/releases), [projetos uv](https://docs.astral.sh/uv/guides/projects/) | Pendente: instalar/resolver. |

### Dependências

| Pacote | Versão planejada | Categoria e justificativa | Evidência / risco |
|---|---|---|---|
| PySide6 | 6.12.1 | Execução; Widgets e integração com Qt | [PyPI](https://pypi.org/project/PySide6/6.12.1/): wheel `abi3 win_amd64`, Python >=3.10,<3.16. Compatibilidade prática com Python 3.13 pendente. |
| HTTPX | 0.28.1 | Execução; cliente HTTP síncrono executado em workers e `MockTransport` em testes | [0.28.1](https://pypi.org/project/httpx/0.28.1/). Há HTTPX 0.29.0 mais recente ([PyPI](https://pypi.org/project/httpx/)); a escolha 0.28.x respeita o pedido do projeto. Validar resolução para Python 3.13. |
| pytest | 9.2.0 | Desenvolvimento; testes unitários | [PyPI](https://pypi.org/project/pytest/9.2.0/). Instalação pendente. |
| pytest-qt | 4.5.0 | Desenvolvimento; testes dos componentes Qt quando necessários | [PyPI](https://pypi.org/project/pytest-qt/4.5.0/). Configurar backend `pyside6`; testes de serviço não devem criar QApplication. |
| Ruff | 0.17.6 | Desenvolvimento; lint e formatação | [PyPI](https://pypi.org/project/ruff/). Instalação pendente. |
| Biblioteca padrão | SQLite, Decimal, dataclasses, datetime, JSON, pathlib, logging | Execução sem dependências externas | Documentação Python: [sqlite3](https://docs.python.org/3.13/library/sqlite3.html), [JSON](https://docs.python.org/3.13/library/json.html). |

**Regra de dependências**: PySide6 e HTTPX são dependências diretas de execução. pytest, pytest-qt e Ruff pertencem ao grupo de desenvolvimento. Não adicionar ORM, framework web, biblioteca de cálculo tributário ou serializador fiscal até que uma necessidade concreta seja demonstrada. Fixar dependências transitivas pelo `uv.lock` na fase de implementação.

### Interface e concorrência

Adotar Qt Widgets com `QMainWindow`, `QTableView` e `QAbstractTableModel`. A documentação Qt descreve o modelo/view para separar apresentação tabular dos dados ([QTableView](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QTableView.html), [QAbstractTableModel](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QAbstractTableModel.html)).

Executar chamadas HTTP, inicialização/verificação de processos e operações de armazenamento que possam demorar fora da thread principal, com `QThreadPool` e `QRunnable`. Workers comunicam resultado e progresso por sinais; o receptor da UI atualiza widgets/modelos na thread principal. Referências: [tecnologias de threads Qt](https://doc.qt.io/qtforpython-6.10/overviews/qtdoc-threads-technologies.html), [sinais e slots](https://doc.qt.io/qtforpython-6/overviews/qtcore-signalsandslots.html).

Para processos Java, `QProcess` oferece sinais assíncronos de início, saída e término. Não usar esperas bloqueantes na UI. A aplicação rastreia propriedade do processo para encerrar apenas instâncias que iniciou. [QProcess](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QProcess.html).

### HTTP, módulos fiscais e contrato

| Módulo | Release/commit escolhidos | Dados documentados | Validação necessária |
|---|---|---|---|
| Regime Regular | 1.7.3 / `3542414` | [Release](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/releases), [README 1.7.3](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/blob/1.7.3/README.md), [exemplos](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/blob/1.7.3/docs/exemplos.md). README descreve Java 25+, Maven Wrapper, API local e perfil offline; exemplos cobrem operações e itens. | Pendente: Swagger/OpenAPI da instalação; schema exato de NF-e 55 com um item, códigos de erro/avisos, versão efetivamente reportada, porta, banco e smoke test fictício. |
| Simples Nacional | 1.0.2 / `f90b652` | [Release](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/releases), [README 1.0.2](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/blob/1.0.2/README.md), [roadmap](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/blob/1.0.2/ROADMAP.md), [DTO de entrada](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/blob/1.0.2/src/main/java/br/gov/serpro/rtc/api/simplesnacional/model/input/OperacaoSimplesInput.java). README especifica Java 25+, Maven Wrapper e API local. | Pendente: consultar Swagger local para forma do payload, respostas, avisos, endpoint de versão, porta, banco e smoke test fictício. O arquivo `docs/exemplos.md` desta release parece conter exemplo copiado do Regime Regular; não usar esse payload como evidência do contrato SN. |

Os dois projetos publicam serviços Java locais e instruções para banco oficial no perfil offline. O build do Maven Wrapper pode precisar baixar Maven na primeira execução; “offline” descreve o modo de execução da calculadora e não comprova build offline. O módulo SN instrui preparar scripts Flyway a partir do repositório oficial Regime Regular. Procedimento e compatibilidade do banco devem ser verificados localmente antes de fixar o quickstart operacional.

A especificação já escolheu venda de mercadoria em NF-e modelo 55 com um item e NCM. Isso é uma escolha funcional documentada. O mapeamento de cada campo comum para os DTOs e Swagger das releases permanece pendente. Nenhum endpoint, campo ausente ou código de erro será inferido pelo cliente.

### Precisão, histórico e persistência

- Manter montantes e taxas representados como `Decimal` no domínio. O serializador deve seguir o tipo indicado no OpenAPI (número JSON ou string) sem passar por `float`. O módulo JSON padrão não serializa `Decimal` diretamente; o cliente deve usar conversão explícita por contrato. [JSON Python](https://docs.python.org/3.13/library/json.html).
- Persistir valores decimais e snapshots de payload/resposta em texto canônico no SQLite, sem perda de casas. Reconstruir `Decimal` pela representação textual.
- Criar conexão SQLite dentro da operação/thread que a usa e não compartilhar conexão entre workers. Usar SQL parametrizado e transações curtas. [sqlite3](https://docs.python.org/3.13/library/sqlite3.html).
- Usar `QStandardPaths.AppLocalDataLocation` para localizar dados próprios da aplicação no Windows. [QStandardPaths](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QStandardPaths.html).
- Registrar release/commit configurados e metadados de versão efetivamente reportados pelo serviço quando disponíveis. Não preencher versão ausente com valor presumido; impedir que execução sem versão verificada seja registrada como concluída.

### Testes e qualidade

- Testes de serviço injetam clientes substitutos para verificar seleção de regime, payload, indisponibilidade, timeout, resposta incompatível e erro/aviso fiscal sem iniciar Qt ou Java.
- Testes de cliente usam `httpx.MockTransport` com fixtures fictícias conformes aos schemas confirmados localmente. [HTTPX transports](https://www.python-httpx.org/advanced/transports/).
- Uma verificação manual/automatizável de integração por motor usa release local, banco oficial e operação fictícia de um item conforme Swagger. Ela fica separada da suíte unitária.
- pytest-qt fica reservado a componentes que dependam de Qt. Não tornar a aplicação GUI ou os motores pré-requisito para testar regras de orquestração.
- Logs, fixtures e exemplos versionados não contêm dados fiscais reais, identificadores pessoais ou credenciais.

## Fontes oficiais consultadas

- [Python 3.13 para Windows](https://docs.python.org/3.13/using/windows.html)
- [PySide6 6.12.1 no PyPI](https://pypi.org/project/PySide6/6.12.1/)
- [Plataformas Windows do Qt for Python](https://doc.qt.io/qtforpython-6/overviews/qtdoc-windows.html)
- [HTTPX 0.28.1 no PyPI](https://pypi.org/project/httpx/0.28.1/) e [HTTPX atual](https://pypi.org/project/httpx/)
- [uv releases](https://github.com/astral-sh/uv/releases) e [uv projects](https://docs.astral.sh/uv/guides/projects/)
- Releases e documentos dos dois módulos RTC listados acima.

## Limites desta pesquisa

O repositório não contém código-fonte, `pyproject.toml`, lock de dependências, executáveis Java, bancos dos motores nem Swagger local. A evidência consultada é documental e de releases públicas. Conforme pedido, não foram instalados pacotes, construídos módulos, iniciados motores ou executados testes. Os itens práticos listados permanecem pendentes para Plan/Implement conforme o artefato.
