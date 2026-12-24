CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS citizen_action_audit (
    action_id VARCHAR(32) PRIMARY KEY,
    citizen_token VARCHAR(64) NOT NULL,
    msisdn_masked VARCHAR(20) NOT NULL,
    channel VARCHAR(20) NOT NULL,
    telco_provider VARCHAR(20) NOT NULL,
    action_type VARCHAR(40) NOT NULL,
    payload JSONB NOT NULL,
    agency_receipt_ref VARCHAR(64) NOT NULL,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_citizen ON citizen_action_audit(citizen_token);
