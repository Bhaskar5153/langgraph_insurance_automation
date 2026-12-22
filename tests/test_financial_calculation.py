from decimal import Decimal

from app.services.adjudication_service import calculate_financials


def test_standard_claim():
    result = calculate_financials(
        billed_amount=12500,
        allowed_amount=10000,
        annual_deductible=2000,
        deductible_used=1000,
        copay=0,
        member_coinsurance=30
    )

    assert result["deductible_amount"] == Decimal("1000.00")
    assert result["coinsurance_amount"] == Decimal("2700.00")
    assert result["calculated_reimbursement"] == Decimal("6300.00")
    assert result["member_responsibility"] == Decimal("6200.00")


def test_claim_below_deductible():
    result = calculate_financials(
        billed_amount=500,
        allowed_amount=400,
        annual_deductible=1000,
        deductible_used=0,
        copay=0,
        member_coinsurance=20
    )

    assert result["deductible_amount"] == Decimal("400.00")
    assert result["calculated_reimbursement"] == Decimal("0.00")
    assert result["deductible_after"] == Decimal("400.00")


def test_deductible_already_satisfied():
    result = calculate_financials(
        billed_amount=1200,
        allowed_amount=1000,
        annual_deductible=1000,
        deductible_used=1000,
        copay=0,
        member_coinsurance=20
    )

    assert result["deductible_amount"] == Decimal("0.00")
    assert result["calculated_reimbursement"] == Decimal("800.00")


def test_copay_and_coinsurance():
    result = calculate_financials(
        billed_amount=1000,
        allowed_amount=800,
        annual_deductible=500,
        deductible_used=500,
        copay=30,
        member_coinsurance=20
    )

    assert result["copay_amount"] == Decimal("30.00")
    assert result["coinsurance_amount"] == Decimal("154.00")
    assert result["calculated_reimbursement"] == Decimal("616.00")


def test_out_of_pocket_limit():
    result = calculate_financials(
        billed_amount=1000,
        allowed_amount=1000,
        annual_deductible=1000,
        deductible_used=1000,
        copay=50,
        member_coinsurance=30,
        out_of_pocket_max=5000,
        out_of_pocket_used=4800
    )

    assert result["member_cost_sharing"] == Decimal("200.00")
    assert result["calculated_reimbursement"] == Decimal("800.00")
    assert result["out_of_pocket_after"] == Decimal("5000.00")


def test_out_of_pocket_already_satisfied():
    result = calculate_financials(
        billed_amount=1000,
        allowed_amount=800,
        annual_deductible=500,
        deductible_used=500,
        copay=50,
        member_coinsurance=30,
        out_of_pocket_max=5000,
        out_of_pocket_used=5000
    )

    assert result["member_cost_sharing"] == Decimal("0.00")
    assert result["calculated_reimbursement"] == Decimal("800.00")


def test_financial_balance():
    result = calculate_financials(
        billed_amount=8500,
        allowed_amount=6000,
        annual_deductible=2000,
        deductible_used=500,
        copay=50,
        member_coinsurance=30
    )

    assert (
        result["calculated_reimbursement"]
        + result["member_responsibility"]
        == result["billed_amount"]
    )

    assert (
        result["allowed_amount"]
        + result["non_allowed_amount"]
        == result["billed_amount"]
    )