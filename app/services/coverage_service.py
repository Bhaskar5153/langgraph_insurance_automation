class CoverageService:

    def __init__(self, repository):
        self.repository = repository

    def verify(self, claim, network_type):
        result = {
            "claim_id": claim["claim_id"],
            "plan_id": claim["plan_id"],
            "plan_name": claim["plan_name"],
            "service_category": claim["claim_type"],
            "network_type": network_type,
            "covered": False,
            "reason": None
        }

        benefit = self.repository.get_plan_benefit(
            plan_id=claim["plan_id"],
            service_category=claim["claim_type"],
            network_type=network_type
        )

        if not benefit:
            result["reason"] = "BENEFIT_CONFIGURATION_NOT_FOUND"
            return result

        result["benefit_id"] = benefit["benefit_id"]

        if not benefit["is_covered"]:
            result["reason"] = "SERVICE_NOT_COVERED"
            return result

        result.update({
            "covered": True,
            "annual_deductible": benefit["annual_deductible"],
            "copay": benefit["copay"],
            "member_coinsurance": benefit["member_coinsurance"],
            "out_of_pocket_max": benefit["out_of_pocket_max"],
            "annual_benefit_limit": benefit["annual_benefit_limit"],
            "prior_authorization_required": (
                benefit["prior_authorization_required"]
            ),
            "reason": "COVERAGE_VERIFIED"
        })

        return result