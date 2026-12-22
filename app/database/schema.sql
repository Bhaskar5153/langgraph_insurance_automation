CREATE TABLE IF NOT EXISTS members (

    member_id VARCHAR(30) PRIMARY KEY,

    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE NOT NULL,

    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(30),

    address_line VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),

    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP

);




-- patients table


CREATE TABLE IF NOT EXISTS patients (

    patient_id VARCHAR(30) PRIMARY KEY,

    member_id VARCHAR(30) NOT NULL
        REFERENCES members(member_id),

    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,

    date_of_birth DATE NOT NULL,

    relationship VARCHAR(20) NOT NULL
        CHECK (
            relationship IN (
                'SELF',
                'SPOUSE',
                'CHILD',
                'OTHER'
            )
        ),

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP

);


CREATE UNIQUE INDEX IF NOT EXISTS idx_self_patient
ON patients(member_id)
WHERE relationship = 'SELF';



-- health plans table

CREATE TABLE IF NOT EXISTS health_plans (

    plan_id VARCHAR(30) PRIMARY KEY,

    plan_name VARCHAR(100) NOT NULL,

    plan_type VARCHAR(10) NOT NULL
        CHECK (plan_type IN ('PPO', 'HMO', 'EPO', 'POS')),

    plan_version VARCHAR(20) NOT NULL,

    effective_from DATE NOT NULL,
    effective_to DATE NOT NULL,

    status VARCHAR(20) DEFAULT 'ACTIVE',

    CHECK (effective_to >= effective_from)

);



-- member coverage table


CREATE TABLE IF NOT EXISTS member_coverage (

    coverage_id VARCHAR(30) PRIMARY KEY,

    policy_number VARCHAR(50) NOT NULL,

    patient_id VARCHAR(30) NOT NULL
        REFERENCES patients(patient_id),

    plan_id VARCHAR(30) NOT NULL
        REFERENCES health_plans(plan_id),

    group_number VARCHAR(30),

    coverage_start_date DATE NOT NULL,
    coverage_end_date DATE NOT NULL,

    coverage_status VARCHAR(20) NOT NULL
        CHECK (
            coverage_status IN (
                'ACTIVE',
                'EXPIRED',
                'TERMINATED',
                'SUSPENDED'
            )
        ),

    CHECK (
        coverage_end_date >= coverage_start_date
    )

);


-- Provider table

CREATE TABLE IF NOT EXISTS providers (

    provider_id VARCHAR(30) PRIMARY KEY,

    npi VARCHAR(10) UNIQUE
        CHECK (npi ~ '^[0-9]{10}$'),

    provider_name VARCHAR(255) NOT NULL,
    provider_type VARCHAR(50) NOT NULL,

    specialty VARCHAR(100),

    address_line VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),

    phone VARCHAR(30),

    status VARCHAR(20) DEFAULT 'ACTIVE',

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP

);


-- provider network table

CREATE TABLE IF NOT EXISTS provider_networks (

    network_id VARCHAR(30) PRIMARY KEY,

    provider_id VARCHAR(30) NOT NULL
        REFERENCES providers(provider_id),

    plan_id VARCHAR(30) NOT NULL
        REFERENCES health_plans(plan_id),

    network_type VARCHAR(20) NOT NULL
        CHECK (
            network_type IN (
                'IN_NETWORK',
                'OUT_OF_NETWORK'
            )
        ),

    effective_from DATE NOT NULL,
    effective_to DATE NOT NULL,

    CHECK (effective_to >= effective_from),

    UNIQUE (
        provider_id,
        plan_id,
        effective_from
    )

);


-- Plan benefits table

CREATE TABLE IF NOT EXISTS plan_benefits (

    benefit_id VARCHAR(30) PRIMARY KEY,

    plan_id VARCHAR(30) NOT NULL
        REFERENCES health_plans(plan_id),

    service_category VARCHAR(50) NOT NULL,

    network_type VARCHAR(20) NOT NULL
        CHECK (
            network_type IN (
                'IN_NETWORK',
                'OUT_OF_NETWORK'
            )
        ),

    is_covered BOOLEAN NOT NULL,

    annual_deductible NUMERIC(12,2)
        NOT NULL DEFAULT 0
        CHECK (annual_deductible >= 0),

    copay NUMERIC(12,2)
        NOT NULL DEFAULT 0
        CHECK (copay >= 0),

    member_coinsurance NUMERIC(5,2)
        NOT NULL DEFAULT 0
        CHECK (
            member_coinsurance BETWEEN 0 AND 100
        ),

    out_of_pocket_max NUMERIC(12,2)
        CHECK (out_of_pocket_max >= 0),

    prior_authorization_required BOOLEAN
        NOT NULL DEFAULT FALSE,

    annual_benefit_limit NUMERIC(12,2)
        CHECK (annual_benefit_limit >= 0),

    UNIQUE (
        plan_id,
        service_category,
        network_type
    )

);


-- Benefits accumulators table

CREATE TABLE IF NOT EXISTS benefit_accumulators (

    accumulator_id VARCHAR(30) PRIMARY KEY,

    coverage_id VARCHAR(30) NOT NULL
        REFERENCES member_coverage(coverage_id),

    benefit_year INTEGER NOT NULL,

    network_type VARCHAR(20) NOT NULL
        CHECK (
            network_type IN (
                'IN_NETWORK',
                'OUT_OF_NETWORK'
            )
        ),

    deductible_used NUMERIC(12,2)
        NOT NULL DEFAULT 0
        CHECK (deductible_used >= 0),

    out_of_pocket_used NUMERIC(12,2)
        NOT NULL DEFAULT 0
        CHECK (out_of_pocket_used >= 0),

    updated_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (
        coverage_id,
        benefit_year,
        network_type
    )

);



-- Documents requirements table.

CREATE TABLE IF NOT EXISTS document_requirements (

    requirement_id VARCHAR(30) PRIMARY KEY,

    plan_id VARCHAR(30) NOT NULL
        REFERENCES health_plans(plan_id),

    claim_type VARCHAR(50) NOT NULL,

    document_type VARCHAR(50) NOT NULL,

    is_required BOOLEAN NOT NULL DEFAULT TRUE,

    condition_description TEXT,

    UNIQUE (
        plan_id,
        claim_type,
        document_type
    )

);



-- Claims table


CREATE TABLE IF NOT EXISTS claims (

    claim_id VARCHAR(40) PRIMARY KEY,

    coverage_id VARCHAR(30) NOT NULL
        REFERENCES member_coverage(coverage_id),

    provider_id VARCHAR(30)
        REFERENCES providers(provider_id),

    reported_provider_name VARCHAR(255),

    claim_type VARCHAR(50) NOT NULL
        CHECK (
            claim_type IN (
                'INPATIENT',
                'OUTPATIENT',
                'EMERGENCY',
                'DIAGNOSTIC',
                'PHYSICIAN_VISIT',
                'SURGERY',
                'PHARMACY',
                'PHYSICAL_THERAPY'
            )
        ),

    treatment_description TEXT,

    service_start_date DATE NOT NULL,
    service_end_date DATE NOT NULL,

    claimed_amount NUMERIC(12,2) NOT NULL
        CHECK (claimed_amount >= 0),

    amount_paid_by_patient NUMERIC(12,2)
        NOT NULL DEFAULT 0
        CHECK (amount_paid_by_patient >= 0),

    currency CHAR(3) NOT NULL DEFAULT 'USD'
        CHECK (currency = 'USD'),

    network_type VARCHAR(20) DEFAULT 'UNKNOWN'
        CHECK (
            network_type IN (
                'IN_NETWORK',
                'OUT_OF_NETWORK',
                'UNKNOWN'
            )
        ),

    claim_status VARCHAR(40) NOT NULL DEFAULT 'DRAFT'
        CHECK (
            claim_status IN (
                'DRAFT',
                'SUBMITTED',
                'PROCESSING',
                'PENDING_DOCUMENTS',
                'UNDER_REVIEW',
                'UNDER_INVESTIGATION',
                'UNDER_ADJUDICATION',
                'APPROVED',
                'DENIED',
                'PAYMENT_PENDING',
                'PAYMENT_FAILED',
                'SETTLED',
                'CANCELLED'
            )
        ),

    submission_idempotency_key VARCHAR(100) UNIQUE,

    submitted_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        service_end_date >= service_start_date
    )

);


-- Claims documents table

CREATE TABLE IF NOT EXISTS claim_documents (

    document_id VARCHAR(40) PRIMARY KEY,

    claim_id VARCHAR(40) NOT NULL
        REFERENCES claims(claim_id),

    file_name VARCHAR(255) NOT NULL,

    document_type VARCHAR(50)
        DEFAULT 'UNCLASSIFIED',

    storage_uri TEXT NOT NULL,

    mime_type VARCHAR(100),

    file_size_bytes BIGINT
        CHECK (file_size_bytes >= 0),

    file_hash VARCHAR(64),

    classification_score NUMERIC(5,4)
        CHECK (
            classification_score BETWEEN 0 AND 1
        ),

    extracted_data JSONB,

    validation_status VARCHAR(30)
        NOT NULL DEFAULT 'PENDING'
        CHECK (
            validation_status IN (
                'PENDING',
                'VALID',
                'INVALID',
                'REVIEW_REQUIRED'
            )
        ),

    uploaded_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    processed_at TIMESTAMPTZ,

    UNIQUE (claim_id, document_id)

);


-- claim service items table

CREATE TABLE IF NOT EXISTS claim_service_items (

    service_item_id VARCHAR(40) PRIMARY KEY,

    claim_id VARCHAR(40) NOT NULL
        REFERENCES claims(claim_id),

    line_number INTEGER NOT NULL
        CHECK (line_number > 0),

    service_date DATE,

    service_description TEXT NOT NULL,

    service_category VARCHAR(50),

    diagnosis_code VARCHAR(20),

    procedure_code VARCHAR(20),

    procedure_code_system VARCHAR(20),

    revenue_code VARCHAR(10),

    quantity NUMERIC(10,2)
        NOT NULL DEFAULT 1
        CHECK (quantity > 0),

    billed_amount NUMERIC(12,2) NOT NULL
        CHECK (billed_amount >= 0),

    allowed_amount NUMERIC(12,2)
        CHECK (allowed_amount >= 0),

    source_document_id VARCHAR(40),

    source_page INTEGER
        CHECK (source_page > 0),

    UNIQUE (claim_id, line_number),

    FOREIGN KEY (
        claim_id,
        source_document_id
    )
    REFERENCES claim_documents (
        claim_id,
        document_id
    )

);




-- Create database indexes

CREATE INDEX IF NOT EXISTS idx_patients_member
ON patients(member_id);


CREATE INDEX IF NOT EXISTS idx_coverage_patient
ON member_coverage(patient_id);


CREATE INDEX IF NOT EXISTS idx_coverage_plan
ON member_coverage(plan_id);


CREATE INDEX IF NOT EXISTS idx_provider_network
ON provider_networks(provider_id, plan_id);


CREATE INDEX IF NOT EXISTS idx_claims_coverage
ON claims(coverage_id);


CREATE INDEX IF NOT EXISTS idx_claims_status
ON claims(claim_status);


CREATE INDEX IF NOT EXISTS idx_claims_service_date
ON claims(service_start_date);


CREATE INDEX IF NOT EXISTS idx_documents_hash
ON claim_documents(file_hash);


