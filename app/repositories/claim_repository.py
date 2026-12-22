from sqlalchemy import text


class ClaimRepository:

    def __init__(self, connection):
        self.connection = connection

    def fetch_one(self, query, params):
        result = self.connection.execute(text(query), params)
        row = result.mappings().one_or_none()
        return dict(row) if row else None

    def fetch_all(self, query, params):
        result = self.connection.execute(text(query), params)
        return [dict(row) for row in result.mappings().all()]

    def get_claim(self, claim_id):
        query = """
            SELECT
                c.*,
                mc.patient_id,
                mc.plan_id,
                mc.policy_number,
                mc.coverage_status,
                mc.coverage_start_date,
                mc.coverage_end_date,
                p.member_id,
                p.first_name AS patient_first_name,
                p.last_name AS patient_last_name,
                p.date_of_birth AS patient_dob,
                p.relationship,
                m.status AS member_status,
                hp.plan_name,
                hp.plan_type,
                hp.plan_version,
                hp.effective_from AS plan_effective_from,
                hp.effective_to AS plan_effective_to
            FROM claims c
            JOIN member_coverage mc
                ON c.coverage_id = mc.coverage_id
            JOIN patients p
                ON mc.patient_id = p.patient_id
            JOIN members m
                ON p.member_id = m.member_id
            JOIN health_plans hp
                ON mc.plan_id = hp.plan_id
            WHERE c.claim_id = :claim_id
        """
        return self.fetch_one(query, {"claim_id": claim_id})

    def get_patient_coverages(self, patient_id):
        query = """
            SELECT *
            FROM member_coverage
            WHERE patient_id = :patient_id
            ORDER BY coverage_start_date
        """
        return self.fetch_all(query, {"patient_id": patient_id})

    def get_provider(self, provider_id):
        query = """
            SELECT *
            FROM providers
            WHERE provider_id = :provider_id
        """
        return self.fetch_one(query, {"provider_id": provider_id})

    def get_provider_network(
        self, provider_id, plan_id, start_date, end_date
    ):
        query = """
            SELECT *
            FROM provider_networks
            WHERE provider_id = :provider_id
              AND plan_id = :plan_id
              AND effective_from <= :start_date
              AND effective_to >= :end_date
        """
        return self.fetch_all(query, {
            "provider_id": provider_id,
            "plan_id": plan_id,
            "start_date": start_date,
            "end_date": end_date
        })

    def get_plan_benefit(
        self, plan_id, service_category, network_type
    ):
        query = """
            SELECT *
            FROM plan_benefits
            WHERE plan_id = :plan_id
              AND service_category = :service_category
              AND network_type = :network_type
        """
        return self.fetch_one(query, {
            "plan_id": plan_id,
            "service_category": service_category,
            "network_type": network_type
        })

    def get_claim_service_items(self, claim_id):
        query = """
            SELECT *
            FROM claim_service_items
            WHERE claim_id = :claim_id
            ORDER BY line_number
        """
        return self.fetch_all(query, {"claim_id": claim_id})

    def get_prior_authorizations(
        self, coverage_id, provider_id,
        service_category, start_date, end_date
    ):
        query = """
            SELECT *
            FROM prior_authorizations
            WHERE coverage_id = :coverage_id
              AND provider_id = :provider_id
              AND service_category = :service_category
              AND authorized_from <= :start_date
              AND authorized_to >= :end_date
        """
        return self.fetch_all(query, {
            "coverage_id": coverage_id,
            "provider_id": provider_id,
            "service_category": service_category,
            "start_date": start_date,
            "end_date": end_date
        })

    def get_allowed_price(
        self, plan_id, service_category,
        service_description, procedure_code,
        network_type, service_date
    ):
        query = """
            SELECT *
            FROM allowed_price_schedules
            WHERE plan_id = :plan_id
              AND service_category = :service_category
              AND service_description = :service_description
              AND procedure_code IS NOT DISTINCT FROM :procedure_code
              AND network_type = :network_type
              AND effective_from <= :service_date
              AND effective_to >= :service_date
        """
        return self.fetch_all(query, {
            "plan_id": plan_id,
            "service_category": service_category,
            "service_description": service_description,
            "procedure_code": procedure_code,
            "network_type": network_type,
            "service_date": service_date
        })

    def get_benefit_accumulator(
        self, coverage_id, benefit_year, network_type
    ):
        query = """
            SELECT *
            FROM benefit_accumulators
            WHERE coverage_id = :coverage_id
              AND benefit_year = :benefit_year
              AND network_type = :network_type
        """
        return self.fetch_one(query, {
            "coverage_id": coverage_id,
            "benefit_year": benefit_year,
            "network_type": network_type
        })

    def get_authorization_by_id(self, authorization_id):
        query = """
            SELECT *
            FROM prior_authorizations
            WHERE authorization_id = :authorization_id
        """
        return self.fetch_one(query, {
            "authorization_id": authorization_id
        })