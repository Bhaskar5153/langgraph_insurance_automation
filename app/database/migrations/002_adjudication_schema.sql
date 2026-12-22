CREATE TABLE IF NOT EXISTS prior_authorizations (

    authorization_id VARCHAR(40) PRIMARY KEY,

    coverage_id VARCHAR(30) NOT NULL
        REFERENCES member_coverage(coverage_id),

    provider_id VARCHAR(30) NOT NULL
        REFERENCES providers(provider_id),

    service_category VARCHAR(50) NOT NULL,

    diagnosis_code VARCHAR(20),

    procedure_code VARCHAR(20),

    authorization_status VARCHAR(20) NOT NULL
        CHECK (
            authorization_status IN (
                'REQUESTED',
                'APPROVED',
                'DENIED',
                'CANCELLED',
                'EXPIRED'
            )
        ),

    authorized_from DATE NOT NULL,

    authorized_to DATE NOT NULL,

    authorized_amount NUMERIC(12,2)
        CHECK (authorized_amount >= 0),

    requested_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    decided_at TIMESTAMPTZ,

    decision_reason TEXT,

    CHECK (authorized_to >= authorized_from)

);




CREATE TABLE IF NOT EXISTS allowed_price_schedules (

    price_id VARCHAR(40) PRIMARY KEY,

    plan_id VARCHAR(30) NOT NULL
        REFERENCES health_plans(plan_id),

    service_category VARCHAR(50) NOT NULL,

    service_description TEXT NOT NULL,

    procedure_code VARCHAR(20),

    network_type VARCHAR(20) NOT NULL
        CHECK (
            network_type IN (
                'IN_NETWORK',
                'OUT_OF_NETWORK'
            )
        ),

    allowed_unit_price NUMERIC(12,2) NOT NULL
        CHECK (allowed_unit_price >= 0),

    effective_from DATE NOT NULL,

    effective_to DATE NOT NULL,

    CHECK (effective_to >= effective_from),

    UNIQUE (
        plan_id,
        service_category,
        service_description,
        network_type,
        effective_from
    )

);





CREATE TABLE IF NOT EXISTS claim_adjudications (

    adjudication_id VARCHAR(40) PRIMARY KEY,

    claim_id VARCHAR(40) NOT NULL
        REFERENCES claims(claim_id),

    adjudication_version INTEGER NOT NULL
        DEFAULT 1
        CHECK (adjudication_version > 0),

    billed_amount NUMERIC(12,2) NOT NULL
        CHECK (billed_amount >= 0),

    allowed_amount NUMERIC(12,2) NOT NULL
        CHECK (allowed_amount >= 0),

    non_allowed_amount NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (non_allowed_amount >= 0),

    deductible_amount NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (deductible_amount >= 0),

    copay_amount NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (copay_amount >= 0),

    coinsurance_amount NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (coinsurance_amount >= 0),

    member_responsibility NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (member_responsibility >= 0),

    approved_amount NUMERIC(12,2) NOT NULL
        DEFAULT 0
        CHECK (approved_amount >= 0),

    decision VARCHAR(30) NOT NULL
        CHECK (
            decision IN (
                'APPROVED',
                'PARTIALLY_APPROVED',
                'DENIED',
                'MANUAL_REVIEW'
            )
        ),

    decision_reason TEXT,

    calculation_details JSONB,

    adjudicated_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (claim_id, adjudication_version),

    CHECK (allowed_amount <= billed_amount),

    CHECK (approved_amount <= allowed_amount),

    CHECK (
        billed_amount =
        allowed_amount + non_allowed_amount
    ),

    CHECK (
        deductible_amount
        + copay_amount
        + coinsurance_amount
        <= allowed_amount
    )

);




CREATE TABLE IF NOT EXISTS claim_payments (

    payment_id VARCHAR(40) PRIMARY KEY,

    adjudication_id VARCHAR(40) NOT NULL
        REFERENCES claim_adjudications(adjudication_id),

    payment_amount NUMERIC(12,2) NOT NULL
        CHECK (payment_amount > 0),

    currency CHAR(3) NOT NULL DEFAULT 'USD'
        CHECK (currency = 'USD'),

    payment_method VARCHAR(20) NOT NULL
        CHECK (
            payment_method IN (
                'ACH',
                'CHECK',
                'SIMULATED'
            )
        ),

    payment_status VARCHAR(20) NOT NULL
        DEFAULT 'PENDING'
        CHECK (
            payment_status IN (
                'PENDING',
                'PROCESSING',
                'SETTLED',
                'FAILED',
                'REVERSED'
            )
        ),

    idempotency_key VARCHAR(100)
        UNIQUE NOT NULL,

    transaction_reference VARCHAR(100),

    initiated_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    settled_at TIMESTAMPTZ,

    failure_reason TEXT,

    UNIQUE (adjudication_id),

    CHECK (
        payment_status <> 'SETTLED'
        OR settled_at IS NOT NULL
    )

);




CREATE TABLE IF NOT EXISTS claim_reviews (

    review_id VARCHAR(40) PRIMARY KEY,

    claim_id VARCHAR(40) NOT NULL
        REFERENCES claims(claim_id),

    review_type VARCHAR(30) NOT NULL
        CHECK (
            review_type IN (
                'DOCUMENT',
                'ELIGIBILITY',
                'COVERAGE',
                'MEDICAL',
                'FRAUD',
                'PRIOR_AUTHORIZATION',
                'FINANCIAL',
                'PAYMENT'
            )
        ),

    review_reason TEXT NOT NULL,

    priority VARCHAR(20) NOT NULL
        DEFAULT 'MEDIUM'
        CHECK (
            priority IN (
                'LOW',
                'MEDIUM',
                'HIGH',
                'CRITICAL'
            )
        ),

    review_status VARCHAR(20) NOT NULL
        DEFAULT 'PENDING'
        CHECK (
            review_status IN (
                'PENDING',
                'ASSIGNED',
                'IN_PROGRESS',
                'COMPLETED',
                'CANCELLED'
            )
        ),

    reviewer_id VARCHAR(40),

    reviewer_decision VARCHAR(30)
        CHECK (
            reviewer_decision IN (
                'APPROVE',
                'DENY',
                'REQUEST_INFORMATION',
                'ESCALATE',
                'CONTINUE_PROCESSING'
            )
        ),

    reviewer_comments TEXT,

    created_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    completed_at TIMESTAMPTZ

);




CREATE TABLE IF NOT EXISTS claim_status_history (

    history_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    claim_id VARCHAR(40) NOT NULL
        REFERENCES claims(claim_id),

    previous_status VARCHAR(40),

    new_status VARCHAR(40) NOT NULL,

    changed_by VARCHAR(100) NOT NULL,

    actor_type VARCHAR(20) NOT NULL
        CHECK (
            actor_type IN (
                'CUSTOMER',
                'AGENT',
                'SYSTEM',
                'REVIEWER'
            )
        ),

    workflow_node VARCHAR(100),

    reason TEXT,

    event_id VARCHAR(100) UNIQUE,

    changed_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP

);




CREATE TABLE IF NOT EXISTS accumulator_transactions (

    transaction_id VARCHAR(40) PRIMARY KEY,

    accumulator_id VARCHAR(30) NOT NULL
        REFERENCES benefit_accumulators(accumulator_id),

    adjudication_id VARCHAR(40) NOT NULL
        REFERENCES claim_adjudications(adjudication_id),

    transaction_type VARCHAR(20) NOT NULL
        CHECK (
            transaction_type IN (
                'APPLY',
                'REVERSAL',
                'ADJUSTMENT'
            )
        ),

    deductible_before NUMERIC(12,2) NOT NULL
        CHECK (deductible_before >= 0),

    deductible_change NUMERIC(12,2) NOT NULL,

    deductible_after NUMERIC(12,2) NOT NULL
        CHECK (deductible_after >= 0),

    out_of_pocket_before NUMERIC(12,2) NOT NULL
        CHECK (out_of_pocket_before >= 0),

    out_of_pocket_change NUMERIC(12,2) NOT NULL,

    out_of_pocket_after NUMERIC(12,2) NOT NULL
        CHECK (out_of_pocket_after >= 0),

    idempotency_key VARCHAR(100)
        UNIQUE NOT NULL,

    created_at TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        deductible_after =
        deductible_before + deductible_change
    ),

    CHECK (
        out_of_pocket_after =
        out_of_pocket_before + out_of_pocket_change
    )

);




CREATE INDEX IF NOT EXISTS idx_auth_coverage
ON prior_authorizations(coverage_id);


CREATE INDEX IF NOT EXISTS idx_auth_provider
ON prior_authorizations(provider_id);


CREATE INDEX IF NOT EXISTS idx_allowed_price_lookup
ON allowed_price_schedules(
    plan_id,
    service_category,
    network_type
);


CREATE INDEX IF NOT EXISTS idx_adjudications_claim
ON claim_adjudications(claim_id);


CREATE INDEX IF NOT EXISTS idx_payments_status
ON claim_payments(payment_status);


CREATE INDEX IF NOT EXISTS idx_reviews_claim
ON claim_reviews(claim_id);


CREATE INDEX IF NOT EXISTS idx_reviews_status
ON claim_reviews(review_status);


CREATE INDEX IF NOT EXISTS idx_claim_history
ON claim_status_history(
    claim_id,
    changed_at
);


CREATE INDEX IF NOT EXISTS idx_accumulator_transactions
ON accumulator_transactions(accumulator_id);