from contextlib import nullcontext

from app.database.connection import engine
from app.repositories.claim_repository import ClaimRepository
from app.services.eligibility_service import EligibilityService
from app.services.provider_service import ProviderService
from app.services.coverage_service import CoverageService
from app.services.authorization_service import AuthorizationService


class ClaimVerificationService:

    def verify(self, claim_id, connection=None):
        result = {
            "claim_id": claim_id,
            "status": "PROCESSING",
            "verification_results": {},
            "review_reason": None
        }

        connection_context = (
            engine.connect()
            if connection is None
            else nullcontext(connection)
        )

        with connection_context as connection:
            repository = ClaimRepository(connection)

            # Retrieve claim information
            claim = repository.get_claim(claim_id)

            if not claim:
                result["status"] = "NOT_FOUND"
                result["review_reason"] = "CLAIM_NOT_FOUND"
                return result

            # 1. Member eligibility verification
            eligibility = EligibilityService(repository).verify(claim)

            result["verification_results"]["eligibility"] = eligibility

            if not eligibility["eligible"]:
                return self.require_review(
                    result,
                    eligibility["reason"]
                )

            # 2. Provider and network verification
            provider = ProviderService(repository).verify(claim)

            result["verification_results"]["provider"] = provider

            if not provider["provider_verified"]:
                return self.require_review(
                    result,
                    provider["reason"]
                )

            # 3. Insurance coverage verification
            coverage = CoverageService(repository).verify(
                claim,
                provider["network_type"]
            )

            result["verification_results"]["coverage"] = coverage

            if not coverage["covered"]:
                return self.require_review(
                    result,
                    coverage["reason"]
                )

            # 4. Prior authorization verification
            authorization = AuthorizationService(repository).verify(
                claim,
                coverage
            )

            result["verification_results"]["authorization"] = authorization

            if not authorization["authorization_verified"]:
                return self.require_review(
                    result,
                    authorization["reason"]
                )

            result["status"] = "PRECHECK_PASSED"

            return result

    @staticmethod
    def require_review(result, reason):
        result["status"] = "REVIEW_REQUIRED"
        result["review_reason"] = reason
        return result