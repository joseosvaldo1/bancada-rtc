# Contrato de Integração — Regime Regular

**Release de referência**: 1.7.3 (`3542414`)  
**Fonte documental**: [README 1.7.3](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/blob/1.7.3/README.md), [exemplos da release](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/blob/1.7.3/docs/exemplos.md), Swagger/OpenAPI da instância local.

## Estado de confirmação

A instância local da release 1.7.3 foi compilada com Temurin JDK 25.0.5.1 e iniciada no perfil `offline`, porta 8080, usando o banco preparado localmente. Em 2026-12-10, `GET /api/api-docs` respondeu HTTP 200 e declarou OpenAPI 3.1.0. O endpoint `GET /api/calculadora/dados-abertos/versao` respondeu `versaoApp=1.7.3`, `ambiente=offline` e `versaoDb=V0074`.

O endpoint confirmado para cálculo observável é `POST /api/calculadora/observabilidade/regime-geral`, schema `OperacaoInput`, resposta 200 `ObservabilidadeROCDomain`. O Swagger declara respostas 400, 422 e 500 como `ProblemDetail`. A resposta 200 pode conter erros por item; sucesso HTTP, sozinho, não significa cálculo concluído. O header `x-warning-dados-simulados` identifica alíquotas de teste quando presente.

## Mapeamento obrigatório a confirmar

- `OperacaoInput` exige `id`, `versao`, `municipio` e `itens`; cada `ItemOperacaoInput` exige `numero`, `cst` e `cClassTrib`. `dhFatoGerador` é data/hora ISO 8601 com offset; `dataHoraEmissao` está obsoleto. `tpDoc=55` identifica NF-e. A instância também aceita `uf`.
- Para fatos geradores a partir de 2027, `aliquotasNominais` é exigido por item; o schema documenta `cbs`, `ibsEstadual` e `ibsMunicipal` como números. `baseCalculo` também é número JSON. O cliente converte valores `Decimal` sem passar por `float`.
- `ObservabilidadeROCDomain` contém operação, objetos por item e totais. Cada objeto declara `estadoItem`, `tribCalc` e `erros`; a documentação da release lista `CALCULADO`, `CALCULO_SIMULADO`, `INCONSISTENCIA_ENTRADA`, `NAO_IMPLEMENTADO` e `FALHA_TECNICA`. O resultado `CALCULO_SIMULADO` pode vir acompanhado de `x-warning-dados-simulados`.
- Falhas HTTP 400, 422 e 500 usam `ProblemDetail` com `type`, `title`, `status`, `detail`, `instance` e propriedades adicionais. Erros de item podem vir em HTTP 200 dentro de `objetos[].erros`.
- A versão é obtida em `GET /api/calculadora/dados-abertos/versao`: `versaoApp`, `descricaoVersaoApp`, `versaoDb`, `descricaoVersaoDb`, `dataVersaoDb` e `ambiente`.

## Payload fictício confirmado no Swagger local

O payload abaixo reduz para um único item o exemplo oficial da própria release para observabilidade. Usa NF-e 55, NCM e valores inteiramente fictícios:

```json
{
  "id": "bancada-rtc-regular-demo-001",
  "versao": "1.0.0",
  "dhFatoGerador": "2027-03-10T10:00:00-03:00",
  "municipio": 4314902,
  "uf": "RS",
  "tpDoc": 55,
  "itens": [
    {
      "numero": 1,
      "ncm": "10063021",
      "cst": "200",
      "cClassTrib": "200003",
      "baseCalculo": 100.00,
      "quantidade": 20,
      "unidade": "KG",
      "aliquotasNominais": {
        "cbs": 8.8,
        "ibsEstadual": 0.05,
        "ibsMunicipal": 0.05
      }
    }
  ]
}
```

## Comportamento do cliente

O adaptador HTTP do Regime Regular é o único lugar que conhece URLs, JSON e códigos do contrato. Deve classificar separadamente indisponibilidade, timeout, incompatibilidade de resposta, rejeição fiscal e cálculo concluído com avisos. Resposta 2xx não implica cálculo concluído. Não recalcula campos nem preenche ausências. Mantém `Decimal` sem ida por `float`.

## Verificação de integração

Contrato, schema, erros e metadados foram confirmados na instância local em 2026-12-10. O payload ilustrativo foi executado contra o endpoint local durante a validação de implementação; resultado observado e limites ficam registrados em `docs/validacao-mvp.md`. Não foram usados dados reais, identificadores pessoais ou credenciais.
