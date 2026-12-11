# Especificação Funcional: Bancada RTC — Primeira Versão

**Funcionalidade**: `001-simular-operacoes`

**Criado em**: 2026-12-08

**Status**: Rascunho para validação

**Entrada**: Solicitação do responsável pelo projeto para especificar a primeira versão da Bancada RTC.

## Clarifications

### Session 2026-12-08

- Q: Qual operação de um item a primeira versão deve padronizar para os dois regimes? → A: Venda de mercadoria em NF-e modelo 55.

## Cenários de Usuário e Testes

### História 1 — Simular uma operação (Prioridade: P1)

Como profissional fiscal, quero informar uma operação de um item e escolher o regime tributário para consultar a simulação oficial, seus avisos e sua memória de cálculo, quando disponíveis.

**Por que esta prioridade**: A simulação é o valor central da primeira versão. Histórico e comparação dependem de uma simulação identificável.

**Teste independente**: Informar os dados válidos de uma venda de mercadoria em NF-e modelo 55, com um item identificado por NCM, selecionar cada regime em execuções separadas e confirmar o andamento e a exibição do resultado comunicado pelo motor, sem apresentar a simulação como apuração oficial.

**Cenários de aceitação**:

1. **Dado** que os dados da operação são válidos e um regime foi selecionado, **quando** o usuário iniciar a simulação, **então** a aplicação informa que o processamento está em andamento, impede o envio repetido da mesma ação e apresenta o resultado quando recebido.
2. **Dado** que a simulação foi concluída, **quando** a resposta incluir valores e memória de cálculo, **então** a aplicação exibe esses dados sem recalculá-los e identifica o resultado como simulação.
3. **Dado** que a resposta inclua avisos junto de um cálculo, **quando** o resultado for exibido, **então** os avisos ficam visíveis e distintos dos valores calculados.
4. **Dado** que o motor rejeite a operação ou informe inconsistência, **quando** a resposta for recebida, **então** a aplicação apresenta a rejeição e sua mensagem sem exibir o caso como cálculo concluído.
5. **Dado** que os dados informados sejam inválidos, **quando** o usuário tentar iniciar a simulação, **então** a aplicação identifica os campos inválidos e não apresenta um resultado como calculado.
6. **Dado** que o motor esteja indisponível, exceda o tempo limite ou devolva uma resposta incompatível com o contrato vigente, **quando** a tentativa terminar, **então** a aplicação distingue a falha correspondente e preserva os dados preenchidos para nova tentativa.

### História 2 — Consultar o histórico (Prioridade: P2)

Como profissional fiscal, quero reabrir a aplicação e consultar uma simulação salva para recuperar suas entradas, seu resultado e o contexto em que foi executada.

**Por que esta prioridade**: O histórico torna os resultados consultáveis após o encerramento da aplicação e fornece a base para comparação.

**Teste independente**: Concluir e salvar uma simulação, encerrar e reabrir a aplicação, localizar o registro e conferir entradas, resultado e metadados.

**Cenários de aceitação**:

1. **Dado** que exista uma simulação concluída e salva, **quando** o usuário abrir o histórico, **então** o registro apresenta regime, data da operação, instante de execução e versão do motor.
2. **Dado** que o usuário selecione um registro do histórico, **quando** abrir seus detalhes, **então** a aplicação apresenta os dados enviados e o resultado original, incluindo avisos e memória de cálculo quando registrados.
3. **Dado** que ainda não existam simulações salvas, **quando** o usuário consultar o histórico, **então** a aplicação informa que não há registros sem apresentar dados fictícios como reais.
4. **Dado** que uma execução tenha falhado ou sido rejeitada, **quando** o usuário consultar o histórico, **então** a aplicação não a confunde com uma simulação concluída; falhas não são registradas como resultados concluídos.

### História 3 — Duplicar e comparar cenários (Prioridade: P3)

Como profissional fiscal, quero duplicar uma simulação, alterar um dado e comparar os cenários lado a lado para entender as diferenças sem perder o resultado original.

**Por que esta prioridade**: A comparação permite explorar alternativas e depende da rastreabilidade do histórico.

**Teste independente**: Duplicar uma simulação salva, alterar a data da operação, executar a nova simulação e comparar entradas e resultados, confirmando que o registro original permanece igual.

**Cenários de aceitação**:

1. **Dado** que exista uma simulação salva, **quando** o usuário solicitar sua duplicação, **então** a aplicação cria um novo cenário editável com os dados de entrada copiados e mantém intactos o registro e o resultado originais.
2. **Dado** que o usuário altere um campo do cenário duplicado, **quando** salvar ou simular esse cenário, **então** a aplicação mantém a alteração apenas no novo registro.
3. **Dado** que dois cenários tenham sido selecionados para comparação, **quando** a comparação for exibida, **então** entradas e resultados comparáveis aparecem lado a lado, com diferenças identificáveis.
4. **Dado** que um campo não exista em um dos cenários ou não tenha correspondência semântica entre os resultados, **quando** a comparação for exibida, **então** o campo é identificado como indisponível e não recebe um valor presumido.

### Casos de Borda

- O motor pode concluir um cálculo acompanhado de avisos; avisos não devem ser convertidos em rejeições nem ocultados.
- O motor pode rejeitar um item ou retornar uma resposta sem valores calculados; a aplicação deve distinguir isso de uma falha de conexão.
- A versão do motor pode não estar disponível ou não ser verificável. Nesse caso, a aplicação não pode registrar uma versão presumida como se fosse confirmada.
- O usuário pode encerrar a aplicação durante uma execução. A consulta posterior não deve apresentar uma execução incompleta como resultado concluído.
- A persistência pode falhar ao salvar uma simulação. A aplicação deve informar que o resultado não foi salvo e não afirmar que ele estará disponível no histórico.
- Os resultados de regimes diferentes podem conter campos sem correspondência direta. A comparação deve sinalizar esses campos sem inventar equivalências.
- Uma nova tentativa após falha pode produzir resultado diferente; cada execução concluída deve manter seu próprio registro.

## Requisitos

### Requisitos Funcionais

- **RF-001**: A aplicação DEVE permitir iniciar uma simulação escolhendo entre Regime Regular e Simples Nacional.
- **RF-002**: A aplicação DEVE aceitar os dados necessários para uma venda de mercadoria em NF-e modelo 55, com um único item identificado por NCM, nos dois regimes.
- **RF-003**: A aplicação DEVE validar os dados antes do envio e identificar cada campo inválido de forma compreensível.
- **RF-004**: A aplicação DEVE informar quando uma simulação estiver em andamento e impedir o envio repetido da mesma ação enquanto ela estiver ativa.
- **RF-005**: A aplicação DEVE apresentar os valores e os dados de memória de cálculo recebidos, quando fornecidos, sem criar valores ausentes.
- **RF-006**: A aplicação DEVE identificar os resultados como simulações e distinguir cálculo concluído, cálculo acompanhado de avisos, rejeição fiscal e falha de execução.
- **RF-007**: A aplicação DEVE distinguir indisponibilidade, tempo limite excedido e resposta incompatível com o contrato vigente.
- **RF-008**: A aplicação DEVE preservar os dados preenchidos quando uma tentativa falhar e permitir que o usuário solicite nova tentativa.
- **RF-009**: A aplicação DEVE salvar os dados enviados e o resultado de cada simulação concluída.
- **RF-010**: Cada registro concluído DEVE apresentar o regime, a data da operação, o instante de execução e a versão verificada do motor.
- **RF-011**: A aplicação DEVE permitir consultar os registros salvos após ser encerrada e reaberta.
- **RF-012**: A aplicação DEVE apresentar, nos detalhes do histórico, as entradas, os resultados, avisos e memória de cálculo que tenham sido registrados.
- **RF-013**: A aplicação DEVE permitir duplicar os dados de uma simulação salva para criar um novo cenário editável.
- **RF-014**: A duplicação DEVE preservar o registro original e seu resultado, sem alterações.
- **RF-015**: A aplicação DEVE permitir selecionar dois cenários e comparar lado a lado as entradas alteradas e os resultados comparáveis.
- **RF-016**: A comparação DEVE identificar campos indisponíveis ou sem correspondência semântica e não DEVE presumir equivalência.
- **RF-017**: A aplicação DEVE informar claramente quando o histórico estiver vazio ou quando um registro não puder ser salvo.

### Entidades Principais

- **Cenário de operação**: conjunto de dados de uma operação de um único item, regime escolhido e data da operação. Pode ser duplicado e editado antes de uma nova execução.
- **Simulação**: execução de um cenário, com estado, dados enviados, resposta recebida e instante de execução. Uma execução concluída também mantém a versão verificada do motor.
- **Registro de histórico**: simulação concluída preservada para consulta após o encerramento da aplicação.
- **Comparação**: apresentação lado a lado de dois cenários, entradas alteradas e resultados com correspondência identificável.

## Critérios de Sucesso

### Resultados Mensuráveis

- **CS-001**: Em todas as simulações concluídas, o usuário consegue identificar o regime, a data da operação, o instante de execução e a versão verificada do motor.
- **CS-002**: Em todas as tentativas, o usuário consegue distinguir andamento, conclusão com ou sem avisos, rejeição fiscal e falha de execução.
- **CS-003**: Em 100% das simulações salvas, entradas e resultado permanecem consultáveis após encerrar e reabrir a aplicação.
- **CS-004**: Em 100% das duplicações, o registro original e seu resultado permanecem inalterados.
- **CS-005**: Para cada comparação, diferenças entre entradas são visíveis e campos sem correspondência são identificados como indisponíveis.
- **CS-006**: O fluxo completo de simulação de uma venda de mercadoria em NF-e modelo 55, com um item identificado por NCM, pode ser validado nos dois regimes sem exigir emissão de documento fiscal.

## Premissas e Dependências

- A primeira versão limita cada simulação a uma venda de mercadoria em NF-e modelo 55, com um único item identificado por NCM, nos dois regimes.
- A compatibilidade dos campos concretos desta operação DEVE ser confirmada contra a documentação interativa da versão local de cada módulo na fase Plan.
- O profissional fiscal responsável valida os campos e a interpretação fiscal antes da implementação.
- Os valores monetários e estados apresentados ao usuário correspondem aos dados recebidos do motor oficial; a aplicação não recalcula tributos.
- Uma simulação só é considerada concluída quando o motor informa um resultado calculado e a versão do motor pode ser verificada conforme a Constituição.
- Comparações mostram equivalências somente quando os campos têm significado compatível nos dois cenários.

## Referências Consultadas

- Repositório oficial do módulo do Regime Regular: [ReceitaFederal/calculadora-rtc-regime-regular](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular).
- Exemplos do módulo do Regime Regular: [docs/exemplos.md](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/blob/main/docs/exemplos.md).
- Repositório oficial do módulo do Simples Nacional: [ReceitaFederal/calculadora-rtc-simples-nacional](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional).
- A decisão de produto é venda de mercadoria em NF-e modelo 55, com um item identificado por NCM. Na fase Plan, a documentação interativa correspondente à versão local de cada módulo deverá confirmar os campos e a compatibilidade contratual desta operação.
- Emissão de documentos fiscais, importação de XML, processamento em lote e apuração oficial estão fora do escopo desta versão.
