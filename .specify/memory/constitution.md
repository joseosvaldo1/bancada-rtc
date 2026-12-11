<!--
Sync Impact Report
Version change: 1.0.0 → 1.1.0 (novo princípio e expansão material das regras).
Modified principles: nenhum.
Added sections: princípio 7, Idioma e qualidade do código.
Removed sections: nenhuma.
Follow-up TODOs: confirmar a data original de ratificação.
-->

# Constituição da Bancada RTC

## Core Principles

### 1. Motores oficiais como fonte do cálculo fiscal

- Todo cálculo tributário DEVE ser delegado ao módulo oficial correspondente ao regime selecionado.
- É PROIBIDO reproduzir em Python regras fiscais oficiais ou preencher campos ausentes na resposta com valores presumidos.
- A interface DEVE identificar os resultados como simulações e distinguir erros, avisos e cálculos concluídos.
- Verificação: revisar o fluxo de cálculo para confirmar que os clientes chamam o motor oficial e que nenhum cálculo fiscal paralelo ou preenchimento presumido ocorre. Verificar por testes a apresentação dos estados de erro, aviso e conclusão.

### 2. Responsabilidades da arquitetura

- A View DEVE exibir dados e capturar interações.
- O Controller DEVE encaminhar ações do usuário aos serviços e atualizar a interface com o resultado.
- O serviço de aplicação DEVE escolher o cliente conforme o regime e coordenar a execução da simulação.
- Os detalhes de HTTP e dos contratos JSON DEVEM ficar nos clientes das APIs. O acesso ao SQLite DEVE ficar no repositório.
- As classes de domínio DEVEM ser independentes de PySide6, HTTP e SQLite.
- Verificação: inspecionar dependências e responsabilidades das classes. Testes do serviço DEVEM substituir os clientes e o repositório por dublês ou implementações de teste.

### 3. Contratos verificáveis com as APIs

- Toda integração DEVE usar o contrato oficial da versão do módulo adotada no projeto e registrar referência ao Swagger, OpenAPI ou documentação correspondente.
- É PROIBIDO presumir endpoints, campos ou códigos de erro.
- O cliente DEVE tratar separadamente indisponibilidade, timeout, resposta incompatível com o contrato e erros ou avisos fiscais informados pelo motor, inclusive em respostas HTTP de sucesso.
- Verificação: revisar a referência e a versão do contrato de cada cliente. Testes DEVEM cobrir cada categoria de falha e respostas fiscais de erro ou aviso com HTTP de sucesso.

### 4. Precisão e rastreabilidade

- Valores monetários manipulados em Python DEVEM usar Decimal. A serialização e a persistência DEVEM preservar sua precisão.
- Cada simulação concluída DEVE registrar os dados enviados, o resultado, o regime, a data da operação, o instante de execução e a versão do motor.
- A versão do motor DEVE vir do serviço ou da configuração verificada da instalação.
- Duplicar um cenário DEVE criar um novo registro e preservar a simulação original e o resultado que ela produziu.
- Verificação: testar conversão, serialização e leitura do banco com valores decimais representativos. Testar a presença dos metadados e confirmar que a duplicação cria novo registro sem alterar o original.

### 5. Interface responsiva

- Chamadas HTTP e operações demoradas DEVEM ocorrer fora da thread principal da interface.
- Atualizações dos widgets DEVEM ocorrer na thread principal.
- Durante uma simulação, a interface DEVE informar o andamento e impedir o envio duplicado da mesma ação.
- Verificação: revisar o uso de threads ou mecanismos assíncronos e sinais de atualização da interface. Testes ou inspeção manual DEVEM confirmar andamento, proteção contra envio duplicado e atualização segura dos widgets.

### 6. Testabilidade e proteção dos dados

- Os testes automatizados do serviço DEVEM rodar sem iniciar a interface gráfica ou os motores Java. DEVEM usar clientes de teste para verificar a seleção do regime e o tratamento de falhas.
- Cada integração DEVE ter ao menos uma verificação com o respectivo motor Java local, usando dados fictícios e um exemplo compatível com o contrato oficial.
- Logs e exemplos versionados DEVEM excluir dados fiscais reais, identificadores pessoais e credenciais.
- Verificação: executar os testes do serviço sem GUI ou processos Java; revisar a existência e os dados usados nos testes locais de integração; inspecionar logs e exemplos versionados para confirmar que não contêm dados protegidos.

### 7. Idioma e qualidade do código

- Todo o código-fonte DEVE usar inglês em nomes de módulos, pacotes, arquivos, classes, funções, métodos, variáveis, constantes e símbolos.
- Comentários e docstrings incorporados ao código DEVEM ser escritos em inglês.
- Toda a documentação do projeto DEVE ser escrita em português do Brasil.
- O código DEVE seguir os princípios SOLID e Clean Code. Cada classe e função DEVE ter responsabilidade clara, dependências explícitas e nomes que expressem sua intenção. A duplicação evitável DEVE ser removida.
- Verificação: revisar identificadores, comentários e docstrings do código quanto ao idioma; revisar a documentação quanto ao português do Brasil; avaliar responsabilidades, dependências, clareza e duplicação em revisões de código. Ferramentas de lint e análise estática DEVEM ser usadas quando configuradas no projeto.

## Restrições do Projeto

- A Bancada RTC DEVE ser uma aplicação desktop em Python com PySide6 para simular e comparar operações fiscais da Reforma Tributária do Consumo.
- A aplicação DEVE integrar via HTTP os dois módulos oficiais da Calculadora RTC da Receita Federal, executados localmente em Java: Regime Regular e Simples Nacional.
- O histórico de simulações DEVE ser armazenado em SQLite.
- A arquitetura DEVE ser em camadas, com MVC na interface desktop.
- A primeira versão DEVE cobrir a simulação de um item nos dois regimes, a consulta ao histórico e a duplicação de cenários para comparação.
- Verificação: revisar especificações, planos, tarefas e implementação contra este escopo. Confirmar a presença das integrações, persistência e fluxos da primeira versão.

## Revisão e Critérios de Conformidade

- Toda especificação, plano, tarefa e implementação DEVE ser revisada contra cada princípio aplicável antes de prosseguir.
- A revisão DEVE apontar o princípio e o critério de verificação relacionado a cada não conformidade.
- Verificação: registrar na revisão os princípios avaliados e evidências em artefatos, testes ou inspeção de código.

## Governance

- Esta Constituição define os critérios inegociáveis do projeto e DEVE orientar a revisão de especificações, planos, tarefas e código.
- Mudanças nas regras DEVEM alterar explicitamente esta Constituição, incluir justificativa e atualizar a versão.
- A versão DEVE seguir versionamento semântico: MAJOR para remoções ou redefinições incompatíveis de princípios; MINOR para novos princípios, seções ou expansão material das regras; PATCH para esclarecimentos sem mudança semântica.
- A data de última alteração DEVE ser atualizada a cada emenda. A data de ratificação registra a adoção original e só DEVE mudar se a Constituição for ratificada novamente.
- Se uma especificação, um plano ou uma implementação contrariar um princípio, o Codex DEVE apontar a regra afetada e corrigir o artefato antes de prosseguir.
- Se a correção exigir mudar a própria regra, o Codex DEVE solicitar uma decisão explícita ao responsável pelo projeto antes de alterar a regra ou prosseguir com a não conformidade.
- Em cada revisão, o Codex DEVE verificar a conformidade com esta Constituição e indicar evidências verificáveis. Exceções exigem alteração explícita da Constituição conforme este processo.

**Version**: 1.1.0 | **Ratified**: TODO(RATIFICATION_DATE): confirmar data original de adoção | **Last Amended**: 2026-12-08
