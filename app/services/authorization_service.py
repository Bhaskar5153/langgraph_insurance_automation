class AuthorizationService:

    def __init__(self, repository):
        self.repository = repository

    def verify(self, claim, coverage_result):
        required = coverage_result[
            "prior_authorization_required"
        ]

        result = {
            "claim_id": claim["claim_id"],
            "authorization_required": required,
            "authorization_verified": False,
            "authorization_id": None,
            "authorization_status": None,
            "reason": None
        }

        if not required:
            result.update({
                "authorization_verified": True,
                "authorization_status": "NOT_REQUIRED",
                "reason": "PRIOR_AUTHORIZATION_NOT_REQUIRED"
            })
            return result

        authorizations = self.repository.get_prior_authorizations(
            coverage_id=claim["coverage_id"],
            provider_id=claim["provider_id"],
            service_category=claim["claim_type"],
            start_date=claim["service_start_date"],
            end_date=claim["service_end_date"]
        )

        service_items = self.repository.get_claim_service_items(
            claim["claim_id"]
        )

        diagnosis_codes = {
            item["diagnosis_code"]
            for item in service_items
            if item["diagnosis_code"]
        }

        procedure_codes = {
            item["procedure_code"]
            for item in service_items
            if item["procedure_code"]
        }

        matches = [
            auth for auth in authorizations
            if (
                not auth["diagnosis_code"]
                or auth["diagnosis_code"] in diagnosis_codes
            )
            and (
                not auth["procedure_code"]
                or auth["procedure_code"] in procedure_codes
            )
        ]

        if not matches:
            result["authorization_status"] = "MISSING"
            result["reason"] = "MATCHING_AUTHORIZATION_NOT_FOUND"
            return result

        if len(matches) > 1:
            result["authorization_status"] = "REVIEW_REQUIRED"
            result["reason"] = "MULTIPLE_MATCHING_AUTHORIZATIONS"
            return result

        authorization = matches[0]

        result["authorization_id"] = authorization["authorization_id"]

        auth_status = authorization["authorization_status"]
        result["authorization_status"] = auth_status

        if auth_status == "APPROVED":
            decided_at = authorization["decided_at"]

            if (
                decided_at is None
                or decided_at.date() > claim["service_start_date"]
            ):
                result["authorization_status"] = "REVIEW_REQUIRED"
                result["reason"] = "AUTHORIZATION_DECISION_DATE_REVIEW"
                return result

            result["authorization_verified"] = True
            result["reason"] = "PRIOR_AUTHORIZATION_VERIFIED"

        else:
            result["reason"] = f"AUTHORIZATION_{auth_status}"

        return result