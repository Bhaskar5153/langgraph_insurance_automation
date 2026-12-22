from decimal import Decimal, ROUND_HALF_UP


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


class PricingError(Exception):
    pass


class PricingService:

    def __init__(self, repository):
        self.repository = repository

    def calculate(self, claim, network_type):
        claim_id = claim["claim_id"]

        service_items = self.repository.get_claim_service_items(
            claim_id
        )

        if not service_items:
            raise PricingError("CLAIM_SERVICE_ITEMS_NOT_FOUND")

        priced_items = []
        total_billed = Decimal("0.00")
        total_allowed = Decimal("0.00")

        for item in service_items:
            service_date = item["service_date"]

            if (
                service_date is None
                or service_date < claim["service_start_date"]
                or service_date > claim["service_end_date"]
            ):
                raise PricingError("INVALID_SERVICE_ITEM_DATE")

            if item["service_category"] != claim["claim_type"]:
                raise PricingError("MIXED_SERVICE_CATEGORIES_REQUIRE_REVIEW")

            prices = self.repository.get_allowed_price(
                plan_id=claim["plan_id"],
                service_category=item["service_category"],
                service_description=item["service_description"],
                procedure_code=item["procedure_code"],
                network_type=network_type,
                service_date=service_date
            )

            if not prices:
                raise PricingError(
                    f"ALLOWED_PRICE_NOT_FOUND: "
                    f"{item['service_description']}"
                )

            if len(prices) > 1:
                raise PricingError(
                    f"AMBIGUOUS_PRICE_SCHEDULE: "
                    f"{item['service_description']}"
                )

            price = prices[0]

            billed_amount = money(item["billed_amount"])
            unit_price = money(price["allowed_unit_price"])
            quantity = Decimal(str(item["quantity"]))

            if quantity <= 0 or billed_amount < 0 or unit_price < 0:
                raise PricingError("INVALID_BILLING_VALUES")

            scheduled_amount = money(unit_price * quantity)

            allowed_amount = min(
                billed_amount,
                scheduled_amount
            )

            non_allowed_amount = money(
                billed_amount - allowed_amount
            )

            priced_items.append({
                "service_item_id": item["service_item_id"],
                "service_description": item["service_description"],
                "procedure_code": item["procedure_code"],
                "quantity": quantity,
                "price_id": price["price_id"],
                "billed_amount": billed_amount,
                "allowed_unit_price": unit_price,
                "scheduled_amount": scheduled_amount,
                "allowed_amount": allowed_amount,
                "non_allowed_amount": non_allowed_amount
            })

            total_billed += billed_amount
            total_allowed += allowed_amount

        if total_billed != money(claim["claimed_amount"]):
            raise PricingError("CLAIM_TOTAL_MISMATCH")

        return {
            "claim_id": claim_id,
            "network_type": network_type,
            "total_service_items": len(priced_items),
            "total_billed_amount": money(total_billed),
            "total_allowed_amount": money(total_allowed),
            "total_non_allowed_amount": money(
                total_billed - total_allowed
            ),
            "service_items": priced_items
        }