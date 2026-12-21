CREATE TABLE IF NOT EXISTS system_users (
    id UUID PRIMARY KEY DEFAULT md5(random()::text || clock_timestamp()::text)::uuid,
    agent_code VARCHAR(50) UNIQUE NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    role VARCHAR(30) NOT NULL,
    assigned_region VARCHAR(100) NOT NULL,
    password_hash TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tariff_zones (
    id SERIAL PRIMARY KEY,
    region VARCHAR(100) NOT NULL,
    zone_name VARCHAR(100) NOT NULL,
    sign_type VARCHAR(50) NOT NULL,
    rate_per_sqm_tzs NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO tariff_zones (region, zone_name, sign_type, rate_per_sqm_tzs) VALUES
('Arusha', 'CBD / City Center', 'NILL', 7000.00),
('Arusha', 'CBD / City Center', 'ILL', 10000.00),
('Arusha', 'Peri-Urban', 'NILL', 7000.00),
('Arusha', 'Peri-Urban', 'ILL', 10000.00);

CREATE TABLE IF NOT EXISTS taxpayers (
    id UUID PRIMARY KEY DEFAULT md5(random()::text || clock_timestamp()::text)::uuid,
    company_or_owner_name VARCHAR(200) NOT NULL,
    contact_person VARCHAR(150),
    phone_number VARCHAR(20) NOT NULL,
    nida_number VARCHAR(30) NOT NULL,
    tin_number VARCHAR(30) NOT NULL,
    postal_address VARCHAR(150) DEFAULT 'ARUSHA',
    outstanding_arrears_tzs NUMERIC(14, 2) DEFAULT 0.00,
    arrears_period VARCHAR(50) DEFAULT '2025-2026',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS consolidated_notices (
    id UUID PRIMARY KEY DEFAULT md5(random()::text || clock_timestamp()::text)::uuid,
    reference_number VARCHAR(60) UNIQUE NOT NULL,
    taxpayer_id UUID REFERENCES taxpayers(id) ON DELETE CASCADE,
    agent_id VARCHAR(50) NOT NULL,
    region VARCHAR(100) DEFAULT 'Arusha',
    financial_year VARCHAR(20) DEFAULT '2026/2027',
    current_bill_tzs NUMERIC(14, 2) NOT NULL,
    outstanding_tzs NUMERIC(14, 2) DEFAULT 0.00,
    total_payable_tzs NUMERIC(14, 2) NOT NULL,
    tausi_control_number VARCHAR(50),
    status VARCHAR(30) DEFAULT 'PENDING_7_DAYS',
    pdf_path TEXT,
    issued_at TIMESTAMP DEFAULT NOW(),
    due_date TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS notice_signage_items (
    id UUID PRIMARY KEY DEFAULT md5(random()::text || clock_timestamp()::text)::uuid,
    notice_id UUID REFERENCES consolidated_notices(id) ON DELETE CASCADE,
    agent_id VARCHAR(50) NOT NULL,
    asset_category VARCHAR(20) DEFAULT 'BUILDING_SIGN',
    plate_number VARCHAR(30),
    location_name VARCHAR(150) NOT NULL,
    ward_street VARCHAR(150),
    latitude DOUBLE PRECISION NOT NULL DEFAULT -3.3685,
    longitude DOUBLE PRECISION NOT NULL DEFAULT 36.6945,
    sign_type VARCHAR(10) NOT NULL,
    quantity INT DEFAULT 1,
    sides INT DEFAULT 1,
    length_ft NUMERIC(10, 2) NOT NULL,
    width_ft NUMERIC(10, 2) NOT NULL,
    area_sqft NUMERIC(12, 2),
    rate_per_sqft_tzs NUMERIC(10, 2) NOT NULL,
    amount_tzs NUMERIC(14, 2) NOT NULL,
    measurement_method VARCHAR(40) DEFAULT 'GUIDED_GYRO_AUTO',
    measurement_hash VARCHAR(128) NOT NULL,
    raw_image_path TEXT NOT NULL,
    annotated_image_path TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_notices_agent ON consolidated_notices (agent_id);
