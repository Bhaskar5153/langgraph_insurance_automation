class EligibilityService:

    def __init__(self, repository):
        self.repository = repository

    def verify(self, claim):
        start_date = claim["service_start_date"]
        end_date = claim["service_end_date"]

        result = {
            "claim_id": claim["claim_id"],
            "member_id": claim["member_id"],
            "patient_id": claim["patient_id"],
            "coverage_id": claim["coverage_id"],
            "plan_id": claim["plan_id"],
            "coverage_status": claim["coverage_status"],
            "eligible": False,
            "reason": None
        }

        if start_date > end_date:
            result["reason"] = "INVALID_SERVICE_DATES"
            return result

        if start_date < claim["patient_dob"]:
            result["reason"] = "TREATMENT_BEFORE_PATIENT_BIRTH"
            return result

        coverage_valid = (
            claim["coverage_start_date"] <= start_date
            and end_date <= claim["coverage_end_date"]
        )

        if not coverage_valid:
            coverages = self.repository.get_patient_coverages(
                claim["patient_id"]
            )

            alternatives = [
                row["coverage_id"]
                for row in coverages
                if row["coverage_id"] != claim["coverage_id"]
                and row["coverage_start_date"] <= start_date
                and row["coverage_end_date"] >= end_date
            ]

            result["reason"] = (
                "ALTERNATIVE_COVERAGE_FOUND"
                if alternatives else "OUTSIDE_COVERAGE_PERIOD"
            )
            result["alternative_coverage_ids"] = alternatives

            return result

        if claim["coverage_status"] not in {
            "ACTIVE", "EXPIRED", "TERMINATED"
        }:
            result["reason"] = "COVERAGE_STATUS_REQUIRES_REVIEW"
            return result

        plan_valid = (
            claim["plan_effective_from"] <= start_date
            and end_date <= claim["plan_effective_to"]
        )

        if not plan_valid:
            result["reason"] = "PLAN_NOT_EFFECTIVE_ON_SERVICE_DATE"
            return result

        result["eligible"] = True
        result["reason"] = "ELIGIBILITY_VERIFIED"

        return result