# Preparação e integração dos motores RTC locais

## Ambiente confirmado

- JDK ativo: Eclipse Temurin JDK 25.0.5.1 LTS x64. `JAVA_HOME` aponta para `C:\Program Files\Eclipse Adoptium\jdk-25.0.5.10002-hotspot`.
- Release Regime Regular: 1.7.3, tag/commit `354241487cc78173aa4836084b4a29c4da29d353`.
- Release Simples Nacional: 1.0.2, tag/commit `f90b6525e6d5823e784baecfc6fef0ad2f04b74f`.
- Os dois builds `mvnw.cmd -DskipTests package` concluíram com sucesso. JARs: `C:\temp\rtc-motores\calculadora-rtc-regime-regular\target\api-regime-geral.jar` e `C:\temp\rtc-motores\calculadora-rtc-simples-nacional\target\api-simples-nacional.jar`.
- Os bancos locais existentes são abertos pelos motores em modo de leitura; scripts Flyway do Simples Nacional foram preparados a partir da release oficial do Regime Regular.

## Serviços e Swagger/OpenAPI

| Motor | URL base | OpenAPI JSON | Versão verificada |
|---|---|---|---|
| Regime Regular | `http://localhost:8080/api` | `http://localhost:8080/api/api-docs` | `1.7.3`, ambiente `offline`, banco `V0074` |
| Simples Nacional | `http://localhost:8082/api` | `http://localhost:8082/api/api-docs` | `1.0.2`, ambiente `offline`, banco `V0074` |

Os dois serviços foram iniciados com o perfil `offline`. Em 2026-12-10, cada OpenAPI respondeu HTTP 200 e declarou OpenAPI 3.1.0. As releases incluem Springdoc Swagger UI, com rota `/swagger-ui.html` no caminho-base; a verificação automatizada desta implementação consultou diretamente o documento JSON. A Bancada não depende de um executável Swagger CLI.

### Contratos confirmados

- Regime Regular: `POST /calculadora/observabilidade/regime-geral`, versão em `GET /calculadora/dados-abertos/versao`. A resposta 200 pode conter erro por item; `CALCULO_SIMULADO` e `x-warning-dados-simulados` indicam cálculo com dados/alíquotas simulados.
- Simples Nacional: `POST /calculadora/observabilidade/simples-nacional/nao-assistido`, versão em `GET /versao`. O corpo contém estados por item e erros RFC 7807.
- Schemas, payloads fictícios e respostas estão registrados em `specs/001-simular-operacoes/contracts/`.

## Configuração do usuário

As seguintes variáveis persistentes de usuário foram configuradas:

| Variável | Valor |
|---|---|
| `RTC_REGULAR_BASE_URL` | `http://localhost:8080/api` |
| `RTC_REGULAR_JAVA` | `C:\Program Files\Eclipse Adoptium\jdk-25.0.5.10002-hotspot\bin\java.exe` |
| `RTC_REGULAR_JAR` | `C:\temp\rtc-motores\calculadora-rtc-regime-regular\target\api-regime-geral.jar` |
| `RTC_REGULAR_WORKDIR` | `C:\temp\rtc-motores\calculadora-rtc-regime-regular` |
| `RTC_SIMPLES_BASE_URL` | `http://localhost:8082/api` |
| `RTC_SIMPLES_JAVA` | Mesmo executável Temurin JDK 25 informado acima |
| `RTC_SIMPLES_JAR` | `C:\temp\rtc-motores\calculadora-rtc-simples-nacional\target\api-simples-nacional.jar` |
| `RTC_SIMPLES_WORKDIR` | `C:\temp\rtc-motores\calculadora-rtc-simples-nacional` |

Feche e reabra o terminal ou a IDE para carregar as variáveis no novo processo. A Bancada conecta aos serviços locais existentes; se a porta não estiver ativa e Java/JAR estiverem configurados, ela inicia o JAR com perfil `offline` e encerra apenas o processo que iniciou.

## Smoke tests locais

Os exemplos da primeira versão são fictícios, têm um único item NF-e 55 e não gravam dados nos bancos dos motores. Os testes de integração ficam separados da suíte padrão e só executam quando `RTC_RUN_ENGINE_SMOKE=1`. Execute-os em um terminal com as variáveis acima disponíveis:

```powershell
$env:RTC_RUN_ENGINE_SMOKE = "1"
uv run pytest tests/integration -q
```

Os resultados observados em 2026-12-10 e limitações estão registrados em `docs/validacao-mvp.md`.
