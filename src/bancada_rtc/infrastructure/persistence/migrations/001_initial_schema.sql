CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY,
    source_simulation_id TEXT NULL,
    regime TEXT NOT NULL CHECK (regime IN ('REGIME_REGULAR', 'SIMPLES_NACIONAL')),
    operation_date TEXT NOT NULL,
    input_data TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS simulations (
    id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES scenarios(id),
    source_simulation_id TEXT NULL,
    regime TEXT NOT NULL CHECK (regime IN ('REGIME_REGULAR', 'SIMPLES_NACIONAL')),
    operation_date TEXT NOT NULL,
    executed_at TEXT NOT NULL,
    engine_release TEXT NOT NULL,
    engine_application_version TEXT NULL,
    engine_database_version TEXT NULL,
    engine_environment TEXT NULL,
    contract_version TEXT NOT NULL,
    request_payload TEXT NOT NULL,
    response_payload TEXT NOT NULL,
    completion_state TEXT NOT NULL CHECK (completion_state IN ('COMPLETED', 'COMPLETED_WITH_WARNINGS'))
);

CREATE INDEX IF NOT EXISTS idx_simulations_executed_at ON simulations(executed_at);
CREATE INDEX IF NOT EXISTS idx_simulations_regime ON simulations(regime);
CREATE INDEX IF NOT EXISTS idx_simulations_scenario_id ON simulations(scenario_id);

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
