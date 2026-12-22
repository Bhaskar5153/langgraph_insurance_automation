from decimal import Decimal

from app.database.connection import engine
from app.repositories.claim_repository import ClaimRepository
from app.services.claim_verification_service import (
    ClaimVerificationService
)
from app.services.pricing_service import (
    PricingService,
    PricingError,
    money
)


ZERO = Decimal("0.00")


def calculate_financials(
    billed_amount,
    allowed_amount,
    annual_deductible,
    deductible_used,
    copay,
    member_coinsurance,
    out_of_pocket_max=None,
    out_of_pocket_used=ZERO
):
    billed = money(billed_amount)
    allowed = money(allowed_amount)
    annual_deductible = money(annual_deductible)
    deductible_used = money(deductible_used)
    copay = money(copay)
    out_of_pocket_used = money(out_of_pocket_used)

    coinsurance_rate = Decimal(str(member_coinsurance)) / 100

    amounts = [
        billed,
        allowed,
        annual_deductible,
        deductible_used,
        copay,
        out_of_pocket_used
    ]

    if any(amount < ZERO for amount in amounts):
        raise ValueError("Financial amounts cannot be negative")

    if allowed > billed:
        raise ValueError("Allowed amount cannot exceed billed amount")

    if not ZERO <= coinsurance_rate <= Decimal("1"):
        raise ValueError("Invalid coinsurance percentage")

    if out_of_pocket_max is not None:
        out_of_pocket_max = money(out_of_pocket_max)

        if out_of_pocket_max < ZERO:
            raise ValueError("Invalid out-of-pocket maximum")

    # 1. Remaining deductible
    remaining_deductible = max(
        ZERO,
        annual_deductible - deductible_used
    )

    # 2. Initial deductible calculation
    applied_deductible = min(
        allowed,
        remaining_deductible
    )

    # 3. Apply copay
    remaining_after_deductible = (
        allowed - applied_deductible
    )

    applied_copay = min(
        copay,
        remaining_after_deductible
    )

    # 4. Coinsurance calculation
    coinsurance_base = (
        remaining_after_deductible - applied_copay
    )

    applied_coinsurance = money(
        coinsurance_base * coinsurance_rate
    )

    # 5. Apply out-of-pocket cap
    if out_of_pocket_max is not None:
        remaining_oop = max(
            ZERO,
            out_of_pocket_max - out_of_pocket_used
        )

        applied_deductible = min(
            applied_deductible,
            remaining_oop
        )
        remaining_oop -= applied_deductible

        applied_copay = min(
            applied_copay,
            remaining_oop
        )
        remaining_oop -= applied_copay

        applied_coinsurance = min(
            applied_coinsurance,
            remaining_oop
        )

    # 6. Calculate member cost sharing
    member_cost_sharing = money(
        applied_deductible
        + applied_copay
        + applied_coinsurance
    )

    # 7. Calculate insurer reimbursement
    reimbursement = money(
        allowed - member_cost_sharing
    )

    # 8. Non-allowed charges
    non_allowed_amount = money(
        billed - allowed
    )

    # 9. Member's net expense
    member_responsibility = money(
        billed - reimbursement
    )

    return {
        "billed_amount": billed,
        "allowed_amount": allowed,
        "non_allowed_amount": non_allowed_amount,
        "remaining_deductible_before": remaining_deductible,
        "deductible_amount": money(applied_deductible),
        "copay_amount": money(applied_copay),
        "coinsurance_amount": money(applied_coinsurance),
        "member_cost_sharing": member_cost_sharing,
        "member_responsibility": member_responsibility,
        "calculated_reimbursement": reimbursement,
        "deductible_before": deductible_used,
        "deductible_after": money(
            deductible_used + applied_deductible
        ),
        "out_of_pocket_before": out_of_pocket_used,
        "out_of_pocket_after": money(
            out_of_pocket_used + member_cost_sharing
        )
    }







class AdjudicationService:

    def preview(self, claim_id):
        result = {
            "claim_id": claim_id,
            "status": "PROCESSING",
            "verification": None,
            "pricing": None,
            "financials": None,
            "review_reason": None
        }

        with engine.connect().execution_options(
            isolation_level="REPEATABLE READ"
        ) as connection:

            with connection.begin():
                repository = ClaimRepository(connection)

                # 1. Execute existing verification services
                verification = ClaimVerificationService().verify(
                    claim_id,
                    connection=connection
                )

                result["verification"] = verification

                if verification["status"] != "PRECHECK_PASSED":
                    result["status"] = verification["status"]
                    result["review_reason"] = verification["review_reason"]
                    return result

                # 2. Retrieve claim and verified benefits
                claim = repository.get_claim(claim_id)

                checks = verification["verification_results"]

                coverage = checks["coverage"]
                provider = checks["provider"]
                authorization = checks["authorization"]

                network_type = provider["network_type"]

                # 3. Review unsupported financial scenarios
                if money(claim["amount_paid_by_patient"]) != money(
                    claim["claimed_amount"]
                ):
                    return self.require_review(
                        result,
                        "PARTIAL_OR_UNVERIFIED_PATIENT_PAYMENT"
                    )

                if (
                    claim["service_start_date"].year
                    != claim["service_end_date"].year
                ):
                    return self.require_review(
                        result,
                        "MULTIPLE_BENEFIT_YEARS"
                    )

                if coverage["annual_benefit_limit"] is not None:
                    return self.require_review(
                        result,
                        "ANNUAL_BENEFIT_LIMIT_REQUIRES_REVIEW"
                    )

                if authorization["authorization_id"]:
                    auth_record = repository.get_authorization_by_id(
                        authorization["authorization_id"]
                    )

                    if auth_record["authorized_amount"] is not None:
                        return self.require_review(
                            result,
                            "AUTHORIZATION_FINANCIAL_LIMIT_REVIEW"
                        )

                # 4. Calculate medical service pricing
                try:
                    pricing = PricingService(repository).calculate(
                        claim,
                        network_type
                    )
                except PricingError as exc:
                    return self.require_review(result, str(exc))

                result["pricing"] = pricing

                # 5. Determine accumulator network
                accumulator_network = network_type

                # Our synthetic emergency benefit uses
                # the in-network cost-sharing configuration.
                if claim["claim_type"] == "EMERGENCY":
                    accumulator_network = "IN_NETWORK"

                # 6. Retrieve existing deductible usage
                benefit_year = claim["service_start_date"].year

                accumulator = repository.get_benefit_accumulator(
                    coverage_id=claim["coverage_id"],
                    benefit_year=benefit_year,
                    network_type=accumulator_network
                )

                if not accumulator:
                    return self.require_review(
                        result,
                        "BENEFIT_ACCUMULATOR_NOT_FOUND"
                    )

                # 7. Execute the financial calculation
                financials = calculate_financials(
                    billed_amount=pricing["total_billed_amount"],
                    allowed_amount=pricing["total_allowed_amount"],
                    annual_deductible=coverage["annual_deductible"],
                    deductible_used=accumulator["deductible_used"],
                    copay=coverage["copay"],
                    member_coinsurance=coverage["member_coinsurance"],
                    out_of_pocket_max=coverage["out_of_pocket_max"],
                    out_of_pocket_used=accumulator["out_of_pocket_used"]
                )

                result["financials"] = financials
                result["accumulator_id"] = accumulator["accumulator_id"]
                result["accumulator_network"] = accumulator_network
                result["benefit_year"] = benefit_year

                # Preview only, not a claim approval
                result["status"] = "CALCULATION_COMPLETED"

                return result

    @staticmethod
    def require_review(result, reason):
        result["status"] = "REVIEW_REQUIRED"
        result["review_reason"] = reason
        return result