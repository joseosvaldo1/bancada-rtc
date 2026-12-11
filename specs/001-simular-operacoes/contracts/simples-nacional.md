# Contrato de Integração — Simples Nacional

**Release de referência**: 1.0.2 (`f90b652`)  
**Fonte documental**: [README 1.0.2](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/blob/1.0.2/README.md), [roadmap](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional/blob/1.0.2/ROADMAP.md), DTO de entrada da release e Swagger/OpenAPI da instância local.

## Estado de confirmação

A instância local da release 1.0.2 foi compilada com Temurin JDK 25.0.5.1 e iniciada no perfil `offline`, porta 8082, usando o banco preparado localmente. Em 2026-12-10, `GET /api/api-docs` respondeu HTTP 200 e declarou OpenAPI 3.1.0. O endpoint `GET /api/versao` respondeu `versaoApp=1.0.2`, `ambiente=offline` e `versaoDb=V0074`.

O endpoint confirmado para NF-e 55 é `POST /api/calculadora/observabilidade/simples-nacional/nao-assistido`, schema `OperacaoSimplesNaoAssistidaInput`, resposta 200 `ObservabilidadeSimplesDomain`. O Swagger declara respostas 400, 422 e 500 em `ProblemDetail`. O exemplo NF-e de um item está incluído diretamente no OpenAPI. O arquivo `docs/exemplos.md` local é uma cópia do exemplo de Regime Regular e não foi usado como contrato do Simples Nacional.

## Mapeamento obrigatório a confirmar

- O exemplo `NF-e — CRT 1` do OpenAPI confirma `tpDoc="55"`, `CRT="1"`, `data` em `YYYY-MM-DD`, linha de alíquotas efetivas do Anexo I e um item com `numero`, `cAtivSN`, `cClassTrib`, `baseCalculo` e `valorImpostoSeletivo`.
- `baseCalculo` e `valorImpostoSeletivo` são texto decimal no formato indicado pelo schema. As alíquotas efetivas também são texto em pontos percentuais; o serializador preserva `Decimal` sem converter para `float`.
- `ObservabilidadeSimplesDomain` contém `oper`, `resolucaoAliquotas`, `objetos` e `total`. Cada objeto de item tem `estadoItem`, `tribCalc` e `erros`; `estadoItem=NAO_CALCULADO` informa que não houve cálculo para aquele item.
- Falhas HTTP 400, 422 e 500 usam `ProblemDetail` com `type`, `title`, `status`, `detail`, `instance` e propriedades adicionais. A resposta 200 é por item, portanto a aplicação confere os estados no corpo.
- A versão é obtida em `GET /api/versao`: `versaoApp`, `versaoDb`, `descricaoVersaoDb`, `dataVersaoDb`, `arquivoDb` e `ambiente`.

## Payload fictício confirmado no OpenAPI local

O objeto abaixo reproduz o exemplo `NF-e — CRT 1` publicado pelo OpenAPI local, mantido como payload de um item e sem dados pessoais:

```json
{
  "id": "bancada-rtc-simples-demo-001",
  "versao": "3.0.0",
  "data": "2027-03-15",
  "tpDoc": "55",
  "CRT": "1",
  "aliquotasEfetivas": {
    "fatorR": true,
    "impedimentoSublimite": false,
    "anexoI": {
      "pCBSSN": "1.1612",
      "pIBSSN": "0.0129"
    }
  },
  "itens": [
    {
      "numero": 1,
      "cAtivSN": "01",
      "cClassTrib": "000001",
      "ncm": "22030000",
      "baseCalculo": "1000.00",
      "valorImpostoSeletivo": "0.00"
    }
  ]
}
```

## Comportamento do cliente

O adaptador do Simples Nacional mantém isolados URL, DTOs JSON e semântica de respostas do módulo. Classifica indisponibilidade, timeout, incompatibilidade, rejeição, cálculo concluído e cálculo acompanhado de avisos. Não reutiliza suposições específicas do cliente Regular. Não executa cálculo fiscal em Python e não preenche campo ausente.

## Verificação de integração

Schema, erros e metadados foram confirmados no OpenAPI local em 2026-12-10. O payload de exemplo do OpenAPI foi executado contra a instância offline durante a validação de implementação; resultado e limites ficam em `docs/validacao-mvp.md`. O smoke test não usa os exemplos copiados de `docs/exemplos.md` nem dados reais, identificadores pessoais ou credenciais.
