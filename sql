-- Enable PostGIS for geospatial land registry & agricultural/climate scoring
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. PSEUDONYMIZED CITIZEN FEATURE STORE
CREATE TABLE citizen_profiles (
    citizen_token VARCHAR(64) PRIMARY KEY, -- Salted SHA-256(NIN)
    state_code VARCHAR(3) NOT NULL,        -- e.g., 'LOS', 'KAN', 'FCT', 'RIV'
    lga_code VARCHAR(10) NOT NULL,
    geo_location GEOGRAPHY(Point, 4326),   -- LGA centroid or ward coordinates
    age_bracket VARCHAR(15),               -- '18-25', '26-35', '36-50', '51+'
    gender CHAR(1),
    household_size INT DEFAULT 1,
    dependents_count INT DEFAULT 0,
    primary_occupation_code VARCHAR(20),   -- ISCO-08 standardized code
    estimated_monthly_income_ngn NUMERIC(12, 2),
    nhf_contributor BOOLEAN DEFAULT FALSE, -- National Housing Fund status
    nhf_months_contributed INT DEFAULT 0,
    is_msme_registered BOOLEAN DEFAULT FALSE,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. WELFARE & SOCIAL INVESTMENT PROGRAMS CATALOG (NSIP, BOI, FMARD)
CREATE TABLE welfare_programs (
    program_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    program_code VARCHAR(30) UNIQUE NOT NULL, -- e.g., 'NSIP-CCT-2026', 'FGN-AGRI-INPUT'
    agency_name VARCHAR(100) NOT NULL,        -- e.g., 'Federal Ministry of Humanitarian Affairs'
    title VARCHAR(200) NOT NULL,
    benefit_type VARCHAR(50),                 -- 'CASH_TRANSFER', 'INPUT_VOUCHER', 'EQUIPMENT_GRANT'
    benefit_value_ngn NUMERIC(12, 2),
    target_states VARCHAR(3)[],               -- NULL means nationwide
    min_vulnerability_score NUMERIC(4, 3),    -- ML threshold (0.000 to 1.000)
    is_active BOOLEAN DEFAULT TRUE,
    budget_remaining_ngn NUMERIC(16, 2)
);

-- 3. REAL ESTATE, HOUSING SCHEMES & LAND REGISTRY (FMBN, FHA, State Registries)
CREATE TABLE housing_listings (
    property_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    registry_title_ref VARCHAR(80) UNIQUE NOT NULL, -- C-of-O or Governor's Consent hash
    title_verified BOOLEAN DEFAULT FALSE,
    developer_partner VARCHAR(120),                 -- FHA or vetted Private Real Estate Consortium
    state_code VARCHAR(3) NOT NULL,
    lga_code VARCHAR(10) NOT NULL,
    coordinates GEOGRAPHY(Point, 4326),
    housing_tier VARCHAR(30),                       -- 'SOCIAL_HOUSING', 'AFFORDABLE', 'MIDDLE_INCOME'
    unit_price_ngn NUMERIC(14, 2) NOT NULL,
    fmbn_mortgage_eligible BOOLEAN DEFAULT TRUE,
    max_tenure_years INT DEFAULT 25,
    interest_rate_pct NUMERIC(4, 2) DEFAULT 6.00,   -- NHF 6% single-digit rate
    units_available INT NOT NULL
);

-- 4. PREDICTIVE SCORING & EXPLAINABILITY LOG (Audit Trail for NITDA AI Governance)
CREATE TABLE ml_eligibility_predictions (
    prediction_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    citizen_token VARCHAR(64) REFERENCES citizen_profiles(citizen_token),
    domain VARCHAR(20) NOT NULL,            -- 'WELFARE' or 'REAL_ESTATE'
    target_entity_id UUID NOT NULL,         -- program_id or property_id
    match_probability NUMERIC(5, 4),        -- Model output (0.0000 - 1.0000)
    shap_top_reasons JSONB,                 -- e.g., {"income_ratio": "+0.32", "nhf_status": "+0.21"}
    model_version VARCHAR(30) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. IMMUTABLE HUMAN-IN-THE-LOOP (HITL) ACTION LEDGER
CREATE TABLE citizen_action_audit (
    action_id VARCHAR(32) PRIMARY KEY,
    citizen_token VARCHAR(64) REFERENCES citizen_profiles(citizen_token),
    channel VARCHAR(20) NOT NULL,           -- 'whatsapp', 'ussd', 'voice', 'smart_tv'
    telco_provider VARCHAR(20),             -- 'mtn', 'airtel', 'glo', 'meta'
    action_type VARCHAR(40) NOT NULL,       -- 'WELFARE_SUBMIT', 'MORTGAGE_PREQUAL', 'NRC_BOOK'
    otp_verified_at TIMESTAMPTZ NOT NULL,
    execution_status VARCHAR(20) NOT NULL,
    agency_receipt_ref VARCHAR(80)
);

CREATE INDEX idx_citizen_state_lga ON citizen_profiles(state_code, lga_code);
CREATE INDEX idx_housing_geo ON housing_listings USING GIST(coordinates);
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
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS citizen_profiles (
    citizen_token VARCHAR(64) PRIMARY KEY,
    state_code VARCHAR(3) NOT NULL,
    lga_code VARCHAR(10) NOT NULL,
    geo_location GEOGRAPHY(Point, 4326),
    household_size INT DEFAULT 1,
    dependents_count INT DEFAULT 0,
    estimated_monthly_income_ngn NUMERIC(12, 2),
    nhf_months_contributed INT DEFAULT 0,
    is_smallholder_farmer INT DEFAULT 0,
    is_msme_artisan INT DEFAULT 0,
    lga_climate_shock_index NUMERIC(4, 3) DEFAULT 0.150,
    regional_cpi_multiplier NUMERIC(4, 3) DEFAULT 1.050,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS housing_listings (
    property_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    estate_name VARCHAR(160) NOT NULL,
    registry_title_ref VARCHAR(80) UNIQUE NOT NULL,
    title_verified BOOLEAN DEFAULT TRUE,
    state_code VARCHAR(3) NOT NULL,
    coordinates GEOGRAPHY(Point, 4326),
    unit_price_ngn NUMERIC(14, 2) NOT NULL,
    units_available INT NOT NULL
);

CREATE TABLE IF NOT EXISTS ml_eligibility_predictions (
    prediction_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    citizen_token VARCHAR(64) NOT NULL,
    domain VARCHAR(20) NOT NULL,
    match_probability NUMERIC(5, 4) NOT NULL,
    explainability_reasons JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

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

CREATE INDEX IF NOT EXISTS idx_housing_geo ON housing_listings USING GIST(coordinates);
CREATE INDEX IF NOT EXISTS idx_audit_citizen ON citizen_action_audit(citizen_token);

-- Seed sample verified Federal Housing Authority (FHA) listings
INSERT INTO housing_listings (estate_name, registry_title_ref, title_verified, state_code, coordinates, unit_price_ngn, units_available)
VALUES
    ('FHA Renewed Hope Estate, Karsana (Abuja)', 'AGIS-COFO-99281', TRUE, 'FCT', ST_GeogFromText('SRID=4326;POINT(7.3586 9.1245)'), 12500000, 120),
    ('FMBN Cooperative Housing Scheme, Epe (Lagos)', 'LASG-COFO-44102', TRUE, 'LOS', ST_GeogFromText('SRID=4326;POINT(3.9833 6.5833)'), 9800000, 85)
ON CONFLICT (registry_title_ref) DO NOTHING;
CREATE TABLE IF NOT EXISTS telco_mtls_audit_log (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    verified_carrier VARCHAR(20),            -- 'mtn', 'airtel', 'glo', or NULL if rejected
    client_dn TEXT,                          -- Raw X-Telco-Client-DN header
    cert_serial VARCHAR(64),                 -- X.509 certificate serial number
    peer_ip VARCHAR(45) NOT NULL,            -- Proxy or direct ingress IP
    request_path VARCHAR(200) NOT NULL,
    http_status INT NOT NULL,                -- 200 (Allowed), 401 (Missing), 403 (Unauthorized)
    rejection_reason VARCHAR(60),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mtls_carrier_time ON telco_mtls_audit_log(verified_carrier, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_mtls_rejected ON telco_mtls_audit_log(http_status) WHERE http_status >= 400;
